import Foundation

/// Reads the VS Code grammar, so that both tools colour the same way.
/// Knows the part of the TextMate format that the QSpec grammar uses: match, name, captures, patterns, include.
final class Grammar {
    struct Span { let range: NSRange; let scope: String }

    private struct Rule {
        let regex: NSRegularExpression
        let name: String?
        let captures: [(group: Int, name: String?, patterns: [[String: Any]])]
    }

    private let top: [[String: Any]]
    private let repository: [String: [String: Any]]
    private var compiled: [String: Rule] = [:]

    init(json: Data) throws {
        guard let root = try JSONSerialization.jsonObject(with: json) as? [String: Any],
              let patterns = root["patterns"] as? [[String: Any]] else { throw CocoaError(.fileReadCorruptFile) }
        top = patterns
        repository = root["repository"] as? [String: [String: Any]] ?? [:]
    }

    /// Scopes for a whole text. Where spans overlap, the later one is the more specific.
    func spans(in text: NSString) -> [Span] {
        var result: [Span] = []
        let rules = flatten(top)
        text.enumerateSubstrings(in: NSRange(location: 0, length: text.length), options: .byLines) { line, range, _, _ in
            guard let line = line else { return }
            for span in self.scan(line as NSString, from: 0, rules: rules) {
                result.append(Span(range: NSRange(location: span.range.location + range.location, length: span.range.length), scope: span.scope))
            }
        }
        return result
    }

    /// At each position the earliest match wins; at the same place, the first rule.
    private func scan(_ line: NSString, from start: Int, rules: [Rule]) -> [Span] {
        var spans: [Span] = []
        var position = start
        while position < line.length {
            let rest = NSRange(location: position, length: line.length - position)
            var best: (match: NSTextCheckingResult, rule: Rule)?
            for rule in rules {
                // ^ and lookbehind see the whole line, not just the rest of it.
                guard let match = rule.regex.firstMatch(in: line as String, options: [.withoutAnchoringBounds, .withTransparentBounds], range: rest)
                else { continue }
                if best == nil || match.range.location < best!.match.range.location { best = (match, rule) }
            }
            guard let (match, rule) = best, match.range.length > 0 else { break }
            if let name = rule.name { spans.append(Span(range: match.range, scope: name)) }
            for capture in rule.captures where capture.group < match.numberOfRanges {
                let range = match.range(at: capture.group)
                guard range.location != NSNotFound, range.length > 0 else { continue }
                if let name = capture.name { spans.append(Span(range: range, scope: name)) }
                if !capture.patterns.isEmpty {
                    spans += scan(line.substring(to: NSMaxRange(range)) as NSString, from: range.location, rules: flatten(capture.patterns))
                }
            }
            position = NSMaxRange(match.range)
        }
        return spans
    }

    private func flatten(_ patterns: [[String: Any]]) -> [Rule] {
        patterns.flatMap { pattern -> [Rule] in
            if let include = pattern["include"] as? String {
                return repository[String(include.dropFirst())].map { flatten([$0]) } ?? []
            }
            if let nested = pattern["patterns"] as? [[String: Any]] { return flatten(nested) }
            return rule(pattern).map { [$0] } ?? []
        }
    }

    private func rule(_ pattern: [String: Any]) -> Rule? {
        guard let source = pattern["match"] as? String else { return nil }
        let name = pattern["name"] as? String
        let key = source + "\u{0}" + (name ?? "")
        if let known = compiled[key] { return known }
        guard let regex = try? NSRegularExpression(pattern: source) else { return nil }
        let captures = (pattern["captures"] as? [String: [String: Any]] ?? [:])
            .compactMap { group, value in Int(group).map { (group: $0, name: value["name"] as? String, patterns: value["patterns"] as? [[String: Any]] ?? []) } }
            .sorted { $0.group < $1.group }
        let rule = Rule(regex: regex, name: name, captures: captures)
        compiled[key] = rule
        return rule
    }
}

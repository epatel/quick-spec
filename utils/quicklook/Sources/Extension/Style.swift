import Cocoa

/// Turns QSpec text into coloured text, for light and dark appearance.
enum Style {
    private static let size: CGFloat = 12.5
    private static let font = NSFont.monospacedSystemFont(ofSize: size, weight: .regular)
    private static let bold = NSFont.monospacedSystemFont(ofSize: size, weight: .semibold)
    private static let italic = NSFontManager.shared.convert(font, toHaveTrait: .italicFontMask)

    private static func color(_ light: Int, _ dark: Int) -> NSColor {
        NSColor(name: nil) { appearance in
            let hex = appearance.bestMatch(from: [.aqua, .darkAqua]) == .darkAqua ? dark : light
            return NSColor(srgbRed: CGFloat(hex >> 16 & 255) / 255, green: CGFloat(hex >> 8 & 255) / 255, blue: CGFloat(hex & 255) / 255, alpha: 1)
        }
    }

    /// The longest scope that starts a name decides.
    private static let colors: [String: NSColor] = [
        "comment": color(0x6E7781, 0x8B949E),
        "keyword": color(0xCF222E, 0xFF7B72),
        "storage": color(0xCF222E, 0xFF7B72),
        "entity.name.type": color(0x953800, 0xFFA657),
        "entity.other.inherited-class": color(0x953800, 0xFFA657),
        "entity.name.function": color(0x8250DF, 0xD2A8FF),
        "support.function": color(0x8250DF, 0xD2A8FF),
        "support.type": color(0x0550AE, 0x79C0FF),
        "constant": color(0x0550AE, 0x79C0FF),
        "string": color(0x0A3069, 0xA5D6FF),
        "variable.parameter": color(0x116329, 0x7EE787),
        "markup.italic": color(0x57606A, 0xB1BAC4),
        "markup.bold": color(0xBC4C00, 0xF0883E),
    ]

    private static func color(for scope: String) -> NSColor? {
        var parts = scope.split(separator: ".")
        while !parts.isEmpty {
            if let color = colors[parts.joined(separator: ".")] { return color }
            parts.removeLast()
        }
        return nil
    }

    static func attributed(_ text: String, grammar: Grammar?) -> NSAttributedString {
        let result = NSMutableAttributedString(string: text, attributes: [.font: font, .foregroundColor: NSColor.textColor])
        let string = text as NSString
        indentWrappedLines(result)
        // A very large file is shown without colours, to stay quick.
        guard let grammar = grammar, string.length < 500_000 else { return result }
        for span in grammar.spans(in: string) {
            if let color = color(for: span.scope) { result.addAttribute(.foregroundColor, value: color, range: span.range) }
            if span.scope.hasPrefix("markup.italic") { result.addAttribute(.font, value: italic, range: span.range) }
            if span.scope.hasPrefix("markup.bold") || span.scope.hasPrefix("storage.type") { result.addAttribute(.font, value: bold, range: span.range) }
        }
        return result
    }

    /// A long line continues under its own text, so the indentation stays readable.
    private static func indentWrappedLines(_ text: NSMutableAttributedString) {
        let advance = ("0" as NSString).size(withAttributes: [.font: font]).width
        let string = text.string as NSString
        string.enumerateSubstrings(in: NSRange(location: 0, length: string.length), options: .byLines) { line, _, range, _ in
            let indent = line?.prefix { $0 == " " }.count ?? 0
            let style = NSMutableParagraphStyle()
            style.headIndent = CGFloat(indent + 4) * advance
            style.lineSpacing = 2.5
            text.addAttribute(.paragraphStyle, value: style, range: range)
        }
    }
}

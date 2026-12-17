// Development tool, not part of the plugin. Uses the same code as the preview.
//   dump tokens <grammar.json> <file>...        the scope of every character, as JSON
//   dump png <grammar.json> <file> <out.png> [dark]
import Cocoa

let arguments = CommandLine.arguments
guard arguments.count >= 4 else { fatalError("usage: dump tokens|png <grammar.json> <file>...") }
let grammar = try Grammar(json: Data(contentsOf: URL(fileURLWithPath: arguments[2])))

if arguments[1] == "tokens" {
    var all: [String: [String]] = [:]
    for path in arguments[3...] {
        let text = try NSString(contentsOfFile: path, encoding: String.Encoding.utf8.rawValue)
        var scopes = [String](repeating: "", count: text.length)
        for span in grammar.spans(in: text) {
            for index in span.range.location..<NSMaxRange(span.range) { scopes[index] = span.scope }
        }
        all[path] = scopes
    }
    FileHandle.standardOutput.write(try JSONSerialization.data(withJSONObject: all))
} else {
    _ = NSApplication.shared
    let appearance = NSAppearance(named: arguments.count > 5 ? .darkAqua : .aqua)!
    NSApp.appearance = appearance
    let controller = PreviewViewController()
    controller.show(try String(contentsOfFile: arguments[3], encoding: .utf8), grammar: grammar)
    let window = NSWindow(contentRect: controller.view.frame, styleMask: .borderless, backing: .buffered, defer: false)
    window.appearance = appearance
    window.contentView = controller.view
    controller.view.layoutSubtreeIfNeeded()
    let image = controller.view.bitmapImageRepForCachingDisplay(in: controller.view.bounds)!
    appearance.performAsCurrentDrawingAppearance { controller.view.cacheDisplay(in: controller.view.bounds, to: image) }
    try image.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: arguments[4]))
}

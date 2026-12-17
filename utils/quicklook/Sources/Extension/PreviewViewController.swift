import Cocoa
import QuickLookUI

/// Quick Look entry point: shows a .qspec file as coloured text.
@objc(PreviewViewController)
class PreviewViewController: NSViewController, QLPreviewingController {
    private let scrollView = NSTextView.scrollableTextView()

    private static let grammar: Grammar? = Bundle(for: PreviewViewController.self)
        .url(forResource: "qspec.tmLanguage", withExtension: "json")
        .flatMap { try? Data(contentsOf: $0) }
        .flatMap { try? Grammar(json: $0) }

    override func loadView() {
        scrollView.frame = NSRect(x: 0, y: 0, width: 860, height: 900)
        scrollView.drawsBackground = true
        if let textView = scrollView.documentView as? NSTextView {
            textView.isEditable = false
            textView.isSelectable = true
            textView.backgroundColor = .textBackgroundColor
            textView.textContainerInset = NSSize(width: 18, height: 18)
        }
        view = scrollView
        preferredContentSize = scrollView.frame.size
    }

    func preparePreviewOfFile(at url: URL, completionHandler handler: @escaping (Error?) -> Void) {
        do {
            let data = try Data(contentsOf: url)
            let text = String(data: data, encoding: .utf8) ?? String(decoding: data, as: UTF8.self)
            show(text, grammar: Self.grammar)
            handler(nil)
        } catch {
            handler(error)
        }
    }

    func show(_ text: String, grammar: Grammar?) {
        _ = view
        (scrollView.documentView as? NSTextView)?.textStorage?.setAttributedString(Style.attributed(text, grammar: grammar))
    }
}

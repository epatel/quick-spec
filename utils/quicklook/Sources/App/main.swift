import Cocoa

/// Minimal host app. Its only job is to carry the Quick Look extension;
/// launching it once registers the extension with the system.
final class AppDelegate: NSObject, NSApplicationDelegate {
    var window: NSWindow!

    func applicationDidFinishLaunching(_ notification: Notification) {
        window = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 440, height: 170),
                          styleMask: [.titled, .closable], backing: .buffered, defer: false)
        window.title = "QLSpec"

        let title = NSTextField(labelWithString: "QSpec Quick Look is installed")
        title.font = .boldSystemFont(ofSize: 15)
        let info = NSTextField(wrappingLabelWithString:
            "Select a .qspec file in Finder and press Space to preview it. " +
            "If it doesn't show up, enable “QLSpec” under System Settings › General › Login Items & Extensions › Quick Look.")
        let quit = NSButton(title: "Quit", target: NSApp, action: #selector(NSApplication.terminate(_:)))
        quit.keyEquivalent = "\r"

        let stack = NSStackView(views: [title, info, quit])
        stack.orientation = .vertical
        stack.alignment = .leading
        stack.spacing = 12
        stack.edgeInsets = NSEdgeInsets(top: 20, left: 20, bottom: 20, right: 20)
        stack.translatesAutoresizingMaskIntoConstraints = false
        window.contentView = stack
        info.widthAnchor.constraint(equalToConstant: 400).isActive = true

        window.center()
        window.makeKeyAndOrderFront(nil)
        NSApp.activate(ignoringOtherApps: true)
    }

    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool { true }
}

let app = NSApplication.shared
let delegate = AppDelegate()
app.delegate = delegate
app.setActivationPolicy(.regular)
app.run()

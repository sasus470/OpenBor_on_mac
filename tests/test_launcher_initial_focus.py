"""Exercise the launcher's production initial responder using an AppKit window."""
from pathlib import Path
import subprocess

source = (Path(__file__).resolve().parents[1] / "OpenBORFrontend/ContentView.swift").read_text()
start = source.index("private struct LauncherInitialFocus:")
helper = source[start:source.index("private struct GameRow:", start)]
program = "import SwiftUI\n" + helper + r'''
let app = NSApplication.shared
app.setActivationPolicy(.prohibited)
let window = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 400, height: 200),
                      styleMask: [.titled], backing: .buffered, defer: false)
let search = NSTextField(string: "")
window.contentView!.addSubview(search)
window.makeFirstResponder(search)
private let neutral = LauncherInitialFocus.InitialFocusView()
window.contentView!.addSubview(neutral)
assert(window.initialFirstResponder === neutral)
assert(window.firstResponder === neutral)
window.makeKeyAndOrderFront(nil)
RunLoop.current.run(until: Date().addingTimeInterval(0.2))
assert(window.firstResponder === neutral, "Opening the window must not activate search")
window.makeFirstResponder(search)
assert(window.firstResponder !== neutral, "Search must remain manually focusable")
window.makeFirstResponder(neutral)
private let replacement = LauncherInitialFocus.InitialFocusView()
window.contentView!.addSubview(replacement)
assert(window.firstResponder === replacement, "Layout changes must retain neutral initial focus")
window.orderOut(nil)
print("PASS: search is not automatically focused; explicit text editing still works.")
'''
subprocess.run(["swift", "-"], input=program, text=True, check=True, timeout=60)

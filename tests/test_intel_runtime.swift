import AppKit
import SwiftUI

@main
struct IntelRuntimeTest {
    @MainActor
    static func main() {
        NSApplication.shared.setActivationPolicy(.regular)
        Timer.scheduledTimer(withTimeInterval: 0.1, repeats: false) { _ in
            MainActor.assumeIsolated {
                runChecks()
                NSApp.terminate(nil)
            }
        }
        NSApp.run()
    }

    @MainActor
    static func runChecks() {
        precondition(ProcessInfo.processInfo.environment["OPENBOR_V2_SUPPORT_ROOT"]?.hasPrefix("/tmp/") == true)
        let pak = URL(fileURLWithPath: ProcessInfo.processInfo.environment["TEST_PAK_PATH"]!)
        for useMetal in [true, false] {
            let coordinator = HostWindowCoordinator()
            coordinator.runtimeMode = .process
            coordinator.launchFullscreen = ProcessInfo.processInfo.environment["TEST_FULLSCREEN"] == "1"
            coordinator.selectedPakURL = pak
            coordinator.configureLaunch = { configuration in
                var result = configuration
                result.useMetalRenderer = useMetal
                return result
            }
            try? FileManager.default.removeItem(at: V2LaunchConfigurationFactory.hostRenderLogURL())
            coordinator.showHostWindow()
            wait("rendering") {
                coordinator.runtimeState == .running &&
                ((try? String(contentsOf: V2LaunchConfigurationFactory.hostRenderLogURL()))?.contains("frame source=") == true)
            }
            precondition(coordinator.runtimeDiagnostics.executableURL!.path.hasPrefix(Bundle.main.resourceURL!.path), "Must test the bundled Intel engine, not a fallback")
            precondition(coordinator.runtimeDiagnostics.rendererName.contains(useMetal ? "Metal" : "OpenGL"))
            let window = NSApp.windows.first { $0.isVisible && $0.identifier == HostWindowController.windowIdentifier }!
            wait("visible and focused host") {
                window.isOnActiveSpace && window.isKeyWindow && NSApp.isActive &&
                (!coordinator.launchFullscreen || window.styleMask.contains(.fullScreen))
            }
            if coordinator.launchFullscreen {
                // AppKit sets the style mask before completing its Space animation.
                RunLoop.main.run(until: Date().addingTimeInterval(1.5))
            }
            let cursor = cursorView(in: window.contentView!)!
            coordinator.hideCursorInFullscreen = true
            precondition(cursor.hidesPointer == coordinator.launchFullscreen,
                         "Cursor preference must apply only in fullscreen gameplay")
            if coordinator.launchFullscreen {
                precondition(cursor.shouldHidePointer(at: NSPoint(x: cursor.bounds.midX, y: cursor.bounds.midY)))
                precondition(!cursor.shouldHidePointer(at: NSPoint(x: cursor.bounds.midX, y: cursor.bounds.maxY - 1)),
                             "Native window controls must remain accessible")
            }
            coordinator.hideCursorInFullscreen = false
            precondition(!cursor.hidesPointer, "Disabling the setting must show the pointer")
            coordinator.hideCursorInFullscreen = true
            let shortcut = QuickMenuPreferences.shared.keyboard
            for type in [NSEvent.EventType.keyDown, .keyUp] {
                let event = NSEvent.keyEvent(with: type, location: .zero,
                    modifierFlags: shortcut == .commandShiftM ? [.command, .shift] : [],
                    timestamp: ProcessInfo.processInfo.systemUptime, windowNumber: window.windowNumber,
                    context: nil, characters: "", charactersIgnoringModifiers: "", isARepeat: false, keyCode: shortcut.keyCode)!
                NSApp.sendEvent(event)
            }
            wait("quick menu input") {
                window.contentView?.subviews.contains { ($0 as? NSHostingView<QuickMenuView>)?.rootView.model.isPresented == true } == true
            }
            precondition(!cursor.hidesPointer, "Quick menu must show the pointer")
            coordinator.suspendLiveSession()
            // Availability is published before the fullscreen exit animation finishes.
            wait("suspend") { coordinator.resumeSessionAvailable && !window.isVisible }
            coordinator.sessionLaunchMode = .resumeSession
            coordinator.showHostWindow()
            wait("resume") { window.isVisible && !coordinator.resumeSessionAvailable }
            RunLoop.main.run(until: Date().addingTimeInterval(coordinator.launchFullscreen ? 2.0 : 0.5))
            if window.styleMask.contains(.fullScreen) {
                window.toggleFullScreen(nil)
                wait("exit fullscreen") { !window.styleMask.contains(.fullScreen) }
                RunLoop.main.run(until: Date().addingTimeInterval(0.5))
            }
            let started = Date()
            coordinator.shutdown()
            precondition(Date().timeIntervalSince(started) < 1.25, "Shutdown must not stall")
            window.close()
            print("PASS: Intel \(useMetal ? "Metal" : "OpenGL") rendering, fullscreen cursor preference, keyboard quick menu, suspend/resume and shutdown")
        }
    }

    @MainActor
    static func cursorView(in view: NSView) -> FullscreenGameCursorView? {
        if let cursor = view as? FullscreenGameCursorView { return cursor }
        for child in view.subviews {
            if let cursor = cursorView(in: child) { return cursor }
        }
        return nil
    }

    @MainActor
    static func wait(_ title: String, _ predicate: () -> Bool) {
        let deadline = Date().addingTimeInterval(20)
        while !predicate() && Date() < deadline {
            RunLoop.main.run(until: Date().addingTimeInterval(0.05))
        }
        if !predicate() {
            print("App active=\(NSApp.isActive) hidden=\(NSApp.isHidden)")
            for window in NSApp.windows {
                print("Window \(window.title): visible=\(window.isVisible) key=\(window.isKeyWindow) activeSpace=\(window.isOnActiveSpace) fullscreen=\(window.styleMask.contains(.fullScreen))")
            }
            fflush(stdout)
            fatalError(title)
        }
    }
}

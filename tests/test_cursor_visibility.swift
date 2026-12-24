import AppKit

@main
struct CursorVisibilityTests {
    static func main() {
        var balance = 0
        var calls = 0
        var policy: FullscreenCursorVisibility? = FullscreenCursorVisibility(
            hide: { balance += 1; calls += 1 }, unhide: { balance -= 1; calls += 1 })
        func update(enabled: Bool = true, fullscreen: Bool = true, key: Bool = true,
                    active: Bool = true, playing: Bool = true, menu: Bool = false) {
            policy!.update(enabled: enabled, fullscreen: fullscreen, keyWindow: key,
                           appActive: active, playing: playing, menuVisible: menu)
        }
        update()
        assert(balance == 1 && calls == 1)
        update()
        assert(balance == 1 && calls == 1)
        update(menu: true)
        assert(balance == 0)
        update(); update(fullscreen: false)
        assert(balance == 0)
        update(); update(key: false)
        assert(balance == 0)
        update(); update(active: false)
        assert(balance == 0)
        update(); update(playing: false)
        assert(balance == 0)
        update(); update(enabled: false)
        assert(balance == 0)
        update()
        policy = nil
        assert(balance == 0)
        let surface = FullscreenGameCursorView(frame: NSRect(x: 0, y: 0, width: 1280, height: 720))
        surface.hidesPointer = true
        assert(surface.shouldHidePointer(at: NSPoint(x: 640, y: 360)))
        assert(!surface.shouldHidePointer(at: NSPoint(x: 20, y: 710)), "Traffic lights must keep a visible pointer")
        assert(!surface.shouldHidePointer(at: NSPoint(x: 640, y: 719)), "Menu bar reveal must keep a visible pointer")
        assert(!surface.shouldHidePointer(at: NSPoint(x: 640, y: 2)), "Dock reveal must keep a visible pointer")
        assert(!surface.shouldHidePointer(at: NSPoint(x: 2, y: 360)))
        assert(!surface.shouldHidePointer(at: NSPoint(x: 1278, y: 360)))
        assert(!surface.shouldHidePointer(at: NSPoint(x: -1, y: 360)))
        surface.hidesPointer = false
        assert(!surface.shouldHidePointer(at: NSPoint(x: 640, y: 360)), "Menus/settings must release the game cursor")
        surface.hidesPointer = true
        assert(surface.shouldHidePointer(at: NSPoint(x: 640, y: 360)), "Returning from a menu must restore the game policy")
        let flipped = FullscreenGameCursorView.gameCursorRect(in: surface.bounds, flipped: true)
        assert(!flipped.contains(NSPoint(x: 20, y: 10)))
        assert(flipped.contains(NSPoint(x: 640, y: 360)))
        let tiny = FullscreenGameCursorView.gameCursorRect(in: NSRect(x: 0, y: 0, width: 5, height: 5), flipped: false)
        assert(tiny.isEmpty)
        assert(surface.hitTest(.zero) == nil, "Cursor view must not consume game/menu clicks")
        print("PASS: view-local fullscreen cursor excludes window controls and screen edges, restores after menus, and preserves input.")
    }
}

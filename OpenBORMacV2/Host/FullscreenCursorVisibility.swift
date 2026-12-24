import AppKit

final class FullscreenCursorVisibility {
    private(set) var isHidden = false
    private let hide: () -> Void
    private let unhide: () -> Void

    init(hide: @escaping () -> Void, unhide: @escaping () -> Void) {
        self.hide = hide
        self.unhide = unhide
    }

    func update(enabled: Bool, fullscreen: Bool, keyWindow: Bool,
                appActive: Bool, playing: Bool, menuVisible: Bool) {
        setHidden(enabled && fullscreen && keyWindow && appActive && playing && !menuVisible)
    }

    func setHidden(_ hidden: Bool) {
        guard hidden != isHidden else { return }
        // This switches a view-local cursor policy, never AppKit's global hide count.
        isHidden = hidden
        if hidden { hide() } else { unhide() }
    }

    deinit {
        if isHidden { unhide() }
    }
}

final class FullscreenGameCursorView: NSView {
    var hidesPointer = false {
        didSet {
            window?.invalidateCursorRects(for: self)
            refreshCursor()
        }
    }
    private var pointerTrackingArea: NSTrackingArea?
    private lazy var transparentCursor: NSCursor = {
        let bitmap = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: 16, pixelsHigh: 16,
                                      bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true,
                                      isPlanar: false, colorSpaceName: .deviceRGB,
                                      bytesPerRow: 64, bitsPerPixel: 32)!
        bitmap.bitmapData?.initialize(repeating: 0, count: bitmap.bytesPerRow * bitmap.pixelsHigh)
        let image = NSImage(size: NSSize(width: 16, height: 16))
        image.addRepresentation(bitmap)
        return NSCursor(image: image, hotSpot: .zero)
    }()

    static func gameCursorRect(in bounds: NSRect, flipped: Bool) -> NSRect {
        // Keep native fullscreen toolbar/traffic lights and Dock reveal edges usable.
        let top: CGFloat = 48
        let bottom: CGFloat = 12
        return NSRect(x: bounds.minX + 8, y: bounds.minY + (flipped ? top : bottom),
                      width: max(0, bounds.width - 16), height: max(0, bounds.height - top - bottom))
    }

    func shouldHidePointer(at point: NSPoint) -> Bool {
        hidesPointer && Self.gameCursorRect(in: bounds, flipped: isFlipped).contains(point)
    }

    override func hitTest(_ point: NSPoint) -> NSView? { nil }

    override func resetCursorRects() {
        super.resetCursorRects()
        if hidesPointer {
            addCursorRect(Self.gameCursorRect(in: bounds, flipped: isFlipped), cursor: transparentCursor)
        }
    }

    override func updateTrackingAreas() {
        super.updateTrackingAreas()
        if let pointerTrackingArea { removeTrackingArea(pointerTrackingArea) }
        let area = NSTrackingArea(rect: .zero,
                                  options: [.inVisibleRect, .activeInKeyWindow, .cursorUpdate,
                                            .mouseEnteredAndExited, .mouseMoved, .enabledDuringMouseDrag],
                                  owner: self, userInfo: nil)
        addTrackingArea(area)
        pointerTrackingArea = area
    }

    override func cursorUpdate(with event: NSEvent) { refreshCursor() }
    override func mouseEntered(with event: NSEvent) { refreshCursor() }
    override func mouseExited(with event: NSEvent) { refreshCursor() }
    override func mouseMoved(with event: NSEvent) { refreshCursor() }

    func refreshCursor() {
        guard let window, window.isKeyWindow, NSApp.isActive else { return }
        let point = convert(window.convertPoint(fromScreen: NSEvent.mouseLocation), from: nil)
        if shouldHidePointer(at: point) { transparentCursor.set() }
        else { NSCursor.arrow.set() }
    }
}

import AppKit

let path = CommandLine.arguments[1]
let image = NSBitmapImageRep(data: try Data(contentsOf: URL(fileURLWithPath: path)))!
precondition(image.hasAlpha, "The launcher mascot must have transparency")
precondition(abs(Double(image.pixelsWide) / Double(image.pixelsHigh) - 550.0 / 600.0) < 0.01)
var visiblePixels = 0
var orangePixels = 0
for y in 0..<image.pixelsHigh {
    for x in 0..<image.pixelsWide {
        let color = image.colorAt(x: x, y: y)!.usingColorSpace(.deviceRGB)!
        if x == 0 || y == 0 || x == image.pixelsWide - 1 || y == image.pixelsHigh - 1 {
            precondition(color.alphaComponent == 0, "No background or clipped foreground at canvas edges")
        }
        if color.alphaComponent > 0.5 {
            visiblePixels += 1
            if color.redComponent > 0.8 && color.greenComponent > 0.3 && color.blueComponent < 0.6 {
                orangePixels += 1
            }
        }
    }
}
precondition(visiblePixels > image.pixelsWide * image.pixelsHigh / 3)
precondition(orangePixels > image.pixelsWide * image.pixelsHigh / 10)
precondition(image.colorAt(x: image.pixelsWide / 20, y: image.pixelsHigh / 2)!.alphaComponent == 0)
print("PASS: tightly framed orange mascot/controller with transparent canvas and no background")

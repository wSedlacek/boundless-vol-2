import CoreGraphics
import Foundation

func getMelonWindow() -> (Int, CGRect)? {
    guard let list = CGWindowListCopyWindowInfo([.optionOnScreenOnly], kCGNullWindowID) as? [[String: Any]] else { return nil }
    for w in list {
        let owner = (w["kCGWindowOwnerName"] as? String) ?? ""
        let layer = (w["kCGWindowLayer"] as? Int) ?? -1
        let num = (w["kCGWindowNumber"] as? Int) ?? 0
        if owner.lowercased().contains("melon") && layer == 0 && num > 0 {
            let b = w["kCGWindowBounds"] as! [String: Any]
            let r = CGRect(x: b["X"] as! Double, y: b["Y"] as! Double, width: b["Width"] as! Double, height: b["Height"] as! Double)
            return (num, r)
        }
    }
    return nil
}

// Keycodes on macOS: a=0, s=1, d=2, q=12, e=14, x=7, z=6, Return=36, Left=123, Right=124, Down=125, Up=126
let keyMap: [String: CGKeyCode] = [
    "A": 0, "B": 1, "R": 12, "L": 14, "X": 7, "Y": 6,
    "START": 36, "LEFT": 123, "RIGHT": 124, "DOWN": 125, "UP": 126
]

func postKey(_ code: CGKeyCode, down: Bool) {
    let ev = CGEvent(keyboardEventSource: nil, virtualKey: code, keyDown: down)!
    ev.post(tap: .cghidEventTap)
}

func clickRel(_ rect: CGRect, _ rx: Double, _ ry: Double) {
    // DS screens sit below titlebar (~28px). Titlebar is ~28px, then top screen (192) + bottom screen (192) = 384px!
    // rect.height ~ 412 = 28 + 384. Bottom screen starts at y = rect.minY + 28 + 192 = rect.minY + 220!
    // rx in [0..1] across width, ry in [0..1] across bottom screen (0=top of bottom screen, 1=bottom)
    let x = rect.minX + rect.width * rx
    let topH = rect.height - 384.0
    let y = rect.minY + topH + 192.0 + 192.0 * ry
    let pt = CGPoint(x: x, y: y)
    CGEvent(mouseEventSource: nil, mouseType: .leftMouseDown, mouseCursorPosition: pt, mouseButton: .left)!.post(tap: .cghidEventTap)
    usleep(80000)
    CGEvent(mouseEventSource: nil, mouseType: .leftMouseUp, mouseCursorPosition: pt, mouseButton: .left)!.post(tap: .cghidEventTap)
}

guard let (wid, rect) = getMelonWindow() else {
    fputs("melonDS window not found\n", stderr)
    exit(1)
}

let args = Array(CommandLine.arguments.dropFirst())
var i = 0
while i < args.count {
    let cmd = args[i]
    switch cmd {
    case "wid":
        print(wid)
    case "tap":
        let k = keyMap[args[i+1]]!
        let n = Int(args[i+2])!
        for _ in 0..<n {
            postKey(k, down: true); usleep(55000)
            postKey(k, down: false); usleep(65000)
        }
        i += 2
    case "hold":
        let k = keyMap[args[i+1]]!
        let ms = UInt32(args[i+2])!
        postKey(k, down: true); usleep(ms * 1000)
        postKey(k, down: false); usleep(50000)
        i += 2
    case "down":
        postKey(keyMap[args[i+1]]!, down: true)
        i += 1
    case "up":
        postKey(keyMap[args[i+1]]!, down: false)
        i += 1
    case "click":
        let rx = Double(args[i+1])!
        let ry = Double(args[i+2])!
        clickRel(rect, rx, ry)
        i += 2
    case "wait":
        usleep(UInt32(args[i+1])! * 1000)
        i += 1
    case "shot":
        let path = args[i+1]
        let proc = Process()
        proc.executableURL = URL(fileURLWithPath: "/usr/sbin/screencapture")
        proc.arguments = ["-x", "-l", String(wid), path]
        try! proc.run(); proc.waitUntilExit()
        i += 1
    default:
        break
    }
    i += 1
}

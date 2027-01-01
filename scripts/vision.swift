// swiftc -O vision.swift -o vision
// Apple Vision foreground mask, all instances, at the photo's own size, 8-bit. usage: vision <outdir> files...
import Vision
import CoreImage
import Foundation
let ctx = CIContext(options: [.workingColorSpace: NSNull()])
let args = Array(CommandLine.arguments.dropFirst()); let out = args[0]
for a in args.dropFirst() {
  autoreleasepool {
    let u = URL(fileURLWithPath: a); let n = u.deletingPathExtension().lastPathComponent
    let dst = URL(fileURLWithPath: "\(out)/\(n).png")
    if FileManager.default.fileExists(atPath: dst.path) { return }
    let t = Date(); let h = VNImageRequestHandler(url: u); let r = VNGenerateForegroundInstanceMaskRequest()
    do { try h.perform([r])
      guard let o = r.results?.first else { print("\(n)\tnone\t0"); return }
      let b = try o.generateScaledMaskForImage(forInstances: o.allInstances, from: h)
      try ctx.writePNGRepresentation(of: CIImage(cvPixelBuffer: b), to: dst, format: .L8, colorSpace: CGColorSpace(name: CGColorSpace.linearGray)!)
      print("\(n)\t\(o.allInstances.count)\t\(String(format: "%.3f", Date().timeIntervalSince(t)))")
    } catch { print("\(n)\terror\t\(error)") }
  }
}

// make_ascii.swift — macOS-only helper (run once when the photo changes).
// Removes the background with Apple Vision (subject lift), then renders an
// ASCII grid of the subject's brightness. System frameworks only.
//
//   swift tools/make_ascii.swift assets/photo.jpg assets/ascii.txt
import Foundation
import Vision
import CoreImage

let args = CommandLine.arguments
guard args.count == 3 else {
    fputs("usage: make_ascii.swift <photo> <out-ascii.txt>\n", stderr)
    exit(1)
}
let photoURL = URL(fileURLWithPath: args[1])
let outPath = args[2]

// --- 1. subject-lifted image (background removed, cropped to subject) ---
let handler = VNImageRequestHandler(url: photoURL, options: [:])
let request = VNGenerateForegroundInstanceMaskRequest()
try handler.perform([request])
guard let obs = request.results?.first else {
    fputs("error: no subject found\n", stderr); exit(2)
}
let buf = try obs.generateMaskedImage(
    ofInstances: obs.allInstances, from: handler, croppedToInstancesExtent: true)
let W = CVPixelBufferGetWidth(buf)
let H = CVPixelBufferGetHeight(buf)
CVPixelBufferLockBaseAddress(buf, .readOnly)
defer { CVPixelBufferUnlockBaseAddress(buf, .readOnly) }
let stride = CVPixelBufferGetBytesPerRow(buf)
let px = CVPixelBufferGetBaseAddress(buf)!.assumingMemoryBound(to: UInt8.self)

// --- 2. subject bounding box (alpha > 64) ---
var minX = W, minY = H, maxX = 0, maxY = 0
for y in 0..<H {
    for x in 0..<W {
        if px[y * stride + x * 4 + 3] > 64 {
            minX = min(minX, x); maxX = max(maxX, x)
            minY = min(minY, y); maxY = max(maxY, y)
        }
    }
}
let boxW = maxX - minX, boxH = maxY - minY

// --- 3. ASCII grid (brightness → density ramp, contrast-normalized) ---
let cols = 64
let rows = 46
var ramp: [Character] = [" ", ".", ":", "-", "=", "+", "*", "#", "%", "@"]

// pass 1: collect normalized cell luminance
var cells: [Double] = []
var cellsMeta: [(x0: Int, x1: Int, y0: Int, y1: Int)] = []
for gy in 0..<rows {
    for gx in 0..<cols {
        let x0 = minX + gx * boxW / cols
        let x1 = minX + (gx + 1) * boxW / cols
        let y0 = minY + gy * boxH / rows
        let y1 = minY + (gy + 1) * boxH / rows
        var lumSum = 0.0, weight = 0.0
        for y in y0..<y1 {
            for x in x0..<x1 {
                let o = y * stride + x * 4
                let a = Double(px[o + 3])
                if a > 64 {
                    let r = Double(px[o + 2]), g = Double(px[o + 1]), b = Double(px[o])
                    lumSum += (0.299 * r + 0.587 * g + 0.114 * b) * (a / 255.0)
                    weight += a / 255.0
                }
            }
        }
        let v = weight < 8 ? -1.0 : min(1.0, lumSum / weight / 255.0)
        cells.append(v)
        cellsMeta.append((x0, x1, y0, y1))
    }
}

// contrast stretch between 5th and 95th percentile of lit cells
let lit = cells.filter { $0 >= 0 }.sorted()
let lo = lit[Int(Double(lit.count) * 0.05)]
let hi = lit[Int(Double(lit.count) * 0.95)]
let span = max(0.15, hi - lo)

// pass 2: render
var lines: [String] = []
for gy in 0..<rows {
    var line = ""
    for gx in 0..<cols {
        var v = cells[gy * cols + gx]
        if v < 0 {
            line.append(" ")
        } else {
            v = min(1.0, max(0.0, (v - lo) / span))
            // indices 1..9 only: ' ' is reserved for "no subject" cells
            let idx = 1 + min(ramp.count - 2, Int(v * Double(ramp.count - 2) + 0.5))
            line.append(ramp[idx])
        }
    }
    lines.append(line)
}

try lines.joined(separator: "\n").write(toFile: outPath, atomically: true, encoding: .utf8)
print("wrote \(outPath): \(cols)x\(rows) grid, subject \(boxW)x\(boxH)")

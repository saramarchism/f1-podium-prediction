// Extract visual rows from scanned FIA timing sheets with macOS Vision.
import Foundation
import Vision
import ImageIO

struct Word {
    let line: String
    let x: Double
    let y: Double
    let height: Double
}

func recognize(_ path: String) throws -> [String] {
    let request = VNRecognizeTextRequest()
    request.recognitionLevel = .accurate
    request.usesCPUOnly = true
    request.usesLanguageCorrection = false
    request.recognitionLanguages = ["en-US"]
    try VNImageRequestHandler(url: URL(fileURLWithPath: path)).perform([request])
    let words: [Word] = (request.results ?? []).compactMap { item in
        guard let best = item.topCandidates(1).first else { return nil }
        return Word(line: best.string, x: item.boundingBox.minX, y: item.boundingBox.midY,
                    height: item.boundingBox.height)
    }.sorted { $0.y > $1.y }

    var bands: [[Word]] = []
    for word in words {
        if let latest = bands.last, let first = latest.first,
           abs(first.y - word.y) < min(0.005, max(word.height, first.height) * 0.6) {
            bands[bands.count - 1].append(word)
        } else {
            bands.append([word])
        }
    }
    return bands.map { $0.sorted { $0.x < $1.x }.map(\.line).joined(separator: "  ") }
}

let encoder = JSONEncoder()
for path in CommandLine.arguments.dropFirst() {
    do {
        let lines = try recognize(path)
        let result = ["path": path, "text": lines.joined(separator: "\n")]
        print(String(decoding: try encoder.encode(result), as: UTF8.self))
    } catch {
        let result = ["path": path, "error": String(describing: error)]
        print(String(decoding: try encoder.encode(result), as: UTF8.self))
    }
}

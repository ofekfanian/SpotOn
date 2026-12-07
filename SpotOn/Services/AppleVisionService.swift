import UIKit
import Vision

/// On-device text recognition with Apple's Vision framework: powers Scan Text
/// (reading words from a photo of a page, a sign or a menu). Works offline and free.
final class AppleVisionService {
    static let shared = AppleVisionService()
    private init() {}

    // MARK: - Text recognition (Scan Text)

    /// Short, common words that are not worth adding to a vocabulary list.
    private let stopWords: Set<String> = [
        "the", "and", "for", "are", "but", "not", "you", "all", "any", "can", "had", "her", "was",
        "one", "our", "out", "his", "has", "him", "how", "its", "may", "new", "now", "old", "see",
        "two", "who", "did", "get", "got", "let", "say", "she", "too", "use", "way", "yes", "yet",
        "this", "that", "with", "have", "from", "they", "will", "would", "there", "their", "what",
        "about", "which", "when", "your", "them", "then", "than", "been", "were", "into", "more",
        "some", "these", "those", "such", "only", "also", "just", "very", "over", "here", "where",
        "while", "after", "before", "because", "could", "should", "each", "other", "many", "much",
        "most", "both", "does", "doing", "done", "being", "upon", "said", "like", "make", "made",
        "come", "came", "went", "well", "even", "back", "still", "every", "between", "through",
        "under", "again", "once", "same", "own", "off", "why", "himself", "herself", "itself",
        "myself", "yourself", "ours", "yours", "theirs", "whom", "whose", "onto", "via", "per"
    ]

    /// Reads the English text in the photo and returns the distinct words worth
    /// learning, in the order they appear.
    func recognizeWords(in image: UIImage) async -> [String] {
        await Task.detached(priority: .userInitiated) {
            guard let cgImage = image.cgImage else { return [] }
            let request = VNRecognizeTextRequest()
            request.recognitionLevel = .accurate
            request.recognitionLanguages = ["en-US"]
            request.usesLanguageCorrection = true
            let handler = VNImageRequestHandler(cgImage: cgImage, orientation: image.cgOrientation)
            do { try handler.perform([request]) } catch { return [] }

            let text = (request.results ?? [])
                .compactMap { $0.topCandidates(1).first?.string }
                .joined(separator: " ")
            return self.vocabularyWords(from: text)
        }.value
    }

    /// Splits text into distinct lowercase words: letters only, at least 3 long,
    /// common filler words removed.
    func vocabularyWords(from text: String, limit: Int = 60) -> [String] {
        var seen = Set<String>()
        var words: [String] = []
        let tokens = text.lowercased().components(separatedBy: CharacterSet.letters.inverted)
        for token in tokens where token.count >= 3 && token.allSatisfy({ $0.isASCII }) {
            guard !stopWords.contains(token), seen.insert(token).inserted else { continue }
            words.append(token)
            if words.count == limit { break }
        }
        return words
    }
}

private extension UIImage {
    /// Vision needs the photo's orientation, or text from the camera reads sideways.
    var cgOrientation: CGImagePropertyOrientation {
        switch imageOrientation {
        case .up: return .up
        case .down: return .down
        case .left: return .left
        case .right: return .right
        case .upMirrored: return .upMirrored
        case .downMirrored: return .downMirrored
        case .leftMirrored: return .leftMirrored
        case .rightMirrored: return .rightMirrored
        @unknown default: return .up
        }
    }
}

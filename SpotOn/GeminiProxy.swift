import Foundation

/// Resolves the Gemini API key from Info.plist (`GeminiAPIKey`), which is
/// populated at build time by `Config/APIKeys.xcconfig` via $(GEMINI_API_KEY).
/// The xcconfig is gitignored — copy `APIKeys.example.xcconfig` and paste
/// your own key. Never hardcode keys in source.
enum Secrets {
    static var geminiAPIKey: String {
        if let key = Bundle.main.infoDictionary?["GeminiAPIKey"] as? String,
           !key.isEmpty, key != "PASTE_YOUR_KEY_HERE" {
            return key
        }
        print("⚠️ [Secrets] Gemini API key missing — set GEMINI_API_KEY in SpotOn/Config/APIKeys.xcconfig. AI features will fail.")
        return ""
    }

    /// Sends the key in a header, not in the URL, so it never shows up in logged
    /// URLs. The bundle ID header lets the key be restricted to this iOS app in
    /// the Google Cloud console (API key restrictions → iOS apps).
    static func authorizeGemini(_ request: inout URLRequest) {
        request.setValue(geminiAPIKey, forHTTPHeaderField: "x-goog-api-key")
        if let bundleID = Bundle.main.bundleIdentifier {
            request.setValue(bundleID, forHTTPHeaderField: "X-Ios-Bundle-Identifier")
        }
    }
}

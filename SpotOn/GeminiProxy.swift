import Foundation
import FirebaseAuth

/// Gemini is reached through SpotOn's own proxy (`server/gemini-proxy`, a
/// Cloudflare Worker). The app holds no API key: it sends the signed-in user's
/// Firebase ID token, the proxy checks it and adds the key on the server.
enum GeminiProxy {
    static let baseURL = "https://spoton-gemini.spoton-vocab.workers.dev"

    /// generateContent endpoint for `model` on the proxy.
    static func url(model: String) -> URL? {
        URL(string: "\(baseURL)/v1beta/models/\(model):generateContent")
    }

    /// Adds the signed-in user's Firebase ID token. Firebase refreshes the token
    /// on its own when it is close to expiring.
    static func authorize(_ request: inout URLRequest) async throws {
        guard let user = Auth.auth().currentUser else { throw URLError(.userAuthenticationRequired) }
        let token = try await user.getIDToken()
        request.setValue("Bearer \(token)", forHTTPHeaderField: "Authorization")
    }
}

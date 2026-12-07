// SpotOn Gemini proxy (Cloudflare Worker).
//
// The app never holds the Gemini API key. It sends its Gemini request here with
// the signed-in user's Firebase ID token; the worker checks the token, adds the
// key (a Worker secret) and forwards the request to Google.

import { DurableObject } from "cloudflare:workers";

const FIREBASE_PROJECT_ID = "spoton-cae4c";
const ISSUER = `https://securetoken.google.com/${FIREBASE_PROJECT_ID}`;
const JWKS_URL =
  "https://www.googleapis.com/service_accounts/v1/jwk/securetoken@system.gserviceaccount.com";
const GEMINI_BASE = "https://generativelanguage.googleapis.com";

// Only these models, and only generateContent, can be reached through the proxy.
const ALLOWED_MODELS = new Set(["gemini-2.5-flash"]);
const PATH_PATTERN = /^\/v1beta\/models\/([a-z0-9.\-]+):generateContent$/;
const MAX_BODY_BYTES = 8 * 1024 * 1024; // room for one photo (Snap & Learn)

// Each user may make this many Gemini calls a day, so one account cannot use
// up the whole project's free quota. The day turns over at midnight Pacific
// time, when Google's own daily quota resets (10:00 in Israel).
const DAILY_LIMIT_PER_USER = 100;

let cachedKeys = null; // { keys: Map<kid, CryptoKey>, expires: ms }

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const match = url.pathname.match(PATH_PATTERN);
    if (request.method !== "POST" || !match) return error(404, "Not found");
    if (!ALLOWED_MODELS.has(match[1])) return error(403, "Model not allowed");
    if (!env.GEMINI_API_KEY) return error(500, "Server is not configured");

    const auth = request.headers.get("Authorization") || "";
    const token = auth.startsWith("Bearer ") ? auth.slice(7) : "";
    let claims;
    try {
      claims = await verifyFirebaseToken(token);
    } catch {
      return error(401, "Sign in required");
    }

    const length = Number(request.headers.get("Content-Length") || 0);
    if (length > MAX_BODY_BYTES) return error(413, "Request too large");
    const body = await request.arrayBuffer();
    if (body.byteLength > MAX_BODY_BYTES) return error(413, "Request too large");

    const counter = env.USAGE.get(env.USAGE.idFromName(claims.sub));
    const allowed = await counter.take(pacificDay(), DAILY_LIMIT_PER_USER);
    if (!allowed) return error(429, "Daily AI limit reached");

    const upstream = await fetch(GEMINI_BASE + url.pathname, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "x-goog-api-key": env.GEMINI_API_KEY,
      },
      body,
    });
    return new Response(upstream.body, {
      status: upstream.status,
      headers: { "Content-Type": upstream.headers.get("Content-Type") || "application/json" },
    });
  },
};

// MARK: - Per-user daily counter

// One instance per user (named by Firebase uid). A Durable Object handles one
// call at a time, so two requests at once cannot both slip past the limit.
export class UsageCounter extends DurableObject {
  async take(day, limit) {
    const saved = (await this.ctx.storage.get("usage")) || { day: "", count: 0 };
    const count = saved.day === day ? saved.count : 0;
    if (count >= limit) return false;
    await this.ctx.storage.put("usage", { day, count: count + 1 });
    return true;
  }
}

function pacificDay() {
  return new Intl.DateTimeFormat("en-CA", { timeZone: "America/Los_Angeles" }).format(new Date());
}

// MARK: - Firebase ID token check (RS256 JWT signed by Google)

async function verifyFirebaseToken(token) {
  const parts = token.split(".");
  if (parts.length !== 3) throw new Error("malformed");
  const header = JSON.parse(decodeText(parts[0]));
  const claims = JSON.parse(decodeText(parts[1]));
  if (header.alg !== "RS256" || !header.kid) throw new Error("bad header");

  const key = (await publicKeys()).get(header.kid);
  if (!key) throw new Error("unknown key");
  const signed = new TextEncoder().encode(`${parts[0]}.${parts[1]}`);
  const valid = await crypto.subtle.verify("RSASSA-PKCS1-v1_5", key, decodeBytes(parts[2]), signed);
  if (!valid) throw new Error("bad signature");

  const now = Math.floor(Date.now() / 1000);
  const skew = 60;
  if (claims.aud !== FIREBASE_PROJECT_ID || claims.iss !== ISSUER) throw new Error("wrong project");
  if (typeof claims.sub !== "string" || claims.sub.length === 0) throw new Error("no user");
  if (!(claims.exp > now - skew) || !(claims.iat <= now + skew)) throw new Error("expired");
  if (claims.auth_time && claims.auth_time > now + skew) throw new Error("bad auth time");
  return claims;
}

async function publicKeys() {
  if (cachedKeys && cachedKeys.expires > Date.now()) return cachedKeys.keys;
  const res = await fetch(JWKS_URL);
  if (!res.ok) throw new Error("keys unavailable");
  const { keys } = await res.json();
  const map = new Map();
  for (const jwk of keys) {
    const key = await crypto.subtle.importKey(
      "jwk",
      { kty: jwk.kty, n: jwk.n, e: jwk.e, alg: "RS256", ext: true },
      { name: "RSASSA-PKCS1-v1_5", hash: "SHA-256" },
      false,
      ["verify"],
    );
    map.set(jwk.kid, key);
  }
  const maxAge = Number((res.headers.get("Cache-Control") || "").match(/max-age=(\d+)/)?.[1] || 3600);
  cachedKeys = { keys: map, expires: Date.now() + maxAge * 1000 };
  return map;
}

function decodeBytes(base64url) {
  const base64 = base64url.replace(/-/g, "+").replace(/_/g, "/");
  const padded = base64 + "=".repeat((4 - (base64.length % 4)) % 4);
  return Uint8Array.from(atob(padded), (c) => c.charCodeAt(0));
}

function decodeText(base64url) {
  return new TextDecoder().decode(decodeBytes(base64url));
}

function error(status, message) {
  return new Response(JSON.stringify({ error: { code: status, message } }), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

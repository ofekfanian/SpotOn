"""Generate narration lines with Gemini TTS (used for the Hebrew version).

Usage: python3 tts_gemini.py narration-he.json vo-he
Reads GEMINI_API_KEY from the environment, or from SpotOn/Config/APIKeys.xcconfig
(gitignored). The key is never printed. Each line becomes <out_dir>/<id>.wav
(24 kHz mono, 16-bit), the format Gemini returns.
"""
import base64
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = "gemini-2.5-flash-preview-tts"
URL = "https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent" % MODEL


def api_key():
    """Prefer the project's key (the one the app uses); fall back to the environment."""
    cfg = os.path.join(HERE, "..", "..", "SpotOn", "Config", "APIKeys.xcconfig")
    if os.path.exists(cfg):
        m = re.search(r"^\s*GEMINI_API_KEY\s*=\s*(\S+)", open(cfg).read(), re.M)
        if m and m.group(1) != "PASTE_YOUR_KEY_HERE":
            return m.group(1)
    key = os.environ.get("GEMINI_API_KEY", "")
    if not key:
        sys.exit("No Gemini API key found in APIKeys.xcconfig or GEMINI_API_KEY")
    return key


def synth(key, voice, style, text):
    body = {
        "contents": [{"parts": [{"text": "%s\n\n%s" % (style, text)}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}},
        },
    }
    req = urllib.request.Request(
        URL,
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json", "x-goog-api-key": key},
    )
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                data = json.load(r)
            try:
                part = data["candidates"][0]["content"]["parts"][0]["inlineData"]
            except (KeyError, IndexError):
                time.sleep(2)  # occasional empty candidate: just ask again
                continue
            return base64.b64decode(part["data"])
        except urllib.error.HTTPError as e:
            msg = e.read().decode(errors="ignore")[:200]
            if e.code in (429, 500, 503) and attempt < 4:
                time.sleep(35 * (attempt + 1) if e.code == 429 else 5)
                continue
            sys.exit("Gemini TTS failed (%s): %s" % (e.code, msg))
    sys.exit("Gemini TTS failed after retries")


def main():
    spec_path, out_dir = sys.argv[1], sys.argv[2]
    spec = json.load(open(os.path.join(HERE, spec_path)))
    out_dir = os.path.join(HERE, out_dir)
    os.makedirs(out_dir, exist_ok=True)
    key = api_key()
    only = set(sys.argv[3:])
    for line in spec["lines"]:
        if only and line["id"] not in only:
            continue
        if not only and os.path.exists(os.path.join(out_dir, line["id"] + ".wav")):
            continue  # already generated; pass ids explicitly to redo a line
        pcm = synth(key, spec["voice"], spec["style"], line["text"])
        path = os.path.join(out_dir, line["id"] + ".wav")
        with wave.open(path, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(24000)
            w.writeframes(pcm)
        print("%-12s %.2fs" % (line["id"], len(pcm) / 2 / 24000), flush=True)
        time.sleep(21)  # free tier allows about 3 requests per minute


main()

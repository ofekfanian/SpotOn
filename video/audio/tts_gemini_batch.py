"""Generate several narration lines in ONE Gemini TTS request and split them on pauses.

Saves free-tier quota (one request instead of one per line).
Usage: python3 tts_gemini_batch.py narration-he.json vo-he <model> id1 id2 ...
"""
import json
import os
import sys
import urllib.error
import urllib.request
import wave
import base64

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, "tts_gemini.py")).read().replace("\nmain()\n", "\n")
ns = {"__file__": os.path.join(HERE, "tts_gemini.py"), "__name__": "tts_gemini"}
exec(compile(src, "tts_gemini.py", "exec"), ns)

spec_path, out_dir, model = sys.argv[1], sys.argv[2], sys.argv[3]
ids = sys.argv[4:]
spec = json.load(open(os.path.join(HERE, spec_path)))
lines = [l for l in spec["lines"] if l["id"] in ids]

script = "\n\n".join("%d. %s" % (i + 1, l["text"]) for i, l in enumerate(lines))
prompt = (spec["style"] + " Read each numbered line below as a separate sentence. Do NOT say the numbers. "
          "Leave a clear two-second silence between lines.\n\n" + script)
body = {
    "contents": [{"parts": [{"text": prompt}]}],
    "generationConfig": {
        "responseModalities": ["AUDIO"],
        "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": spec["voice"]}}},
    },
}
url = "https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent" % model
req = urllib.request.Request(url, data=json.dumps(body).encode(),
                             headers={"Content-Type": "application/json", "x-goog-api-key": ns["api_key"]()})
try:
    with urllib.request.urlopen(req, timeout=180) as r:
        data = json.load(r)
except urllib.error.HTTPError as e:
    sys.exit("failed %s: %s" % (e.code, e.read().decode(errors="ignore")[:160]))
pcm = np.frombuffer(base64.b64decode(data["candidates"][0]["content"]["parts"][0]["inlineData"]["data"]), dtype=np.int16)

# Split on silences of at least 0.7 s.
sr = 24000
x = pcm.astype(np.float32) / 32768
win = int(0.02 * sr)
env = np.sqrt(np.convolve(x ** 2, np.ones(win) / win, mode="same"))
voiced = env > 10 ** (-40 / 20)
segments, start, gap = [], None, 0
for i, v in enumerate(voiced):
    if v:
        if start is None:
            start = i
        gap = 0
    elif start is not None:
        gap += 1
        if gap > int(0.7 * sr):
            segments.append((start, i - gap))
            start, gap = None, 0
if start is not None:
    segments.append((start, len(x)))
segments = [s for s in segments if (s[1] - s[0]) > 0.25 * sr]
print("found %d segments for %d lines" % (len(segments), len(lines)))
if len(segments) != len(lines):
    sys.exit("segment count mismatch; not writing")
os.makedirs(os.path.join(HERE, out_dir), exist_ok=True)
for (s, e), l in zip(segments, lines):
    s = max(0, s - int(0.05 * sr))
    e = min(len(pcm), e + int(0.15 * sr))
    with wave.open(os.path.join(HERE, out_dir, l["id"] + ".wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm[s:e].tobytes())
    print("%-12s %.2fs" % (l["id"], (e - s) / sr))

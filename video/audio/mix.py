"""Mix music bed, sound effects and narration into ../assets/audio/mix.wav.

Narration clips are read from vo/<id>.wav (made by `hyperframes tts`), trimmed of
leading/trailing silence, level-matched, and placed at the times in narration.json.
The music ducks about 10 dB under the voice with smooth ramps.
Final loudness is normalized with ffmpeg loudnorm (-16 LUFS, -1.5 dBTP).
"""
import json
import os
import subprocess
import numpy as np
import scipy.signal as sg
from scipy.io import wavfile

SR = 48000
DUR = 59.0
N = int(SR * DUR)
HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(HERE, "..", "assets", "audio")


def load(path):
    sr, x = wavfile.read(path)
    if x.dtype == np.int16:
        x = x.astype(np.float32) / 32768
    elif x.dtype == np.int32:
        x = x.astype(np.float32) / 2147483648
    x = x.astype(np.float64)
    if x.ndim == 2:
        x = x.mean(axis=1) if x.shape[1] != 2 else x
    if sr != SR:
        g = np.gcd(sr, SR)
        x = sg.resample_poly(x, SR // g, sr // g, axis=0)
    return x


def fit(x):
    out = np.zeros((N, 2))
    x = x if x.ndim == 2 else np.stack([x, x], axis=1)
    n = min(N, len(x))
    out[:n] = x[:n]
    return out


def trim(x, thresh_db=-42):
    level = np.abs(x)
    win = int(0.01 * SR)
    smooth = np.convolve(level, np.ones(win) / win, mode="same")
    idx = np.where(smooth > 10 ** (thresh_db / 20))[0]
    if len(idx) == 0:
        return x
    s = max(0, idx[0] - int(0.02 * SR))
    e = min(len(x), idx[-1] + int(0.08 * SR))
    return x[s:e]


music = fit(load(os.path.join(HERE, "music.wav")))
sfx = fit(load(os.path.join(HERE, "sfx.wav")))

# Usage: python3 mix.py [narration.json vo mix.m4a]
#        python3 mix.py narration-he.json vo-he mix-he.m4a
import sys
SPEC, VO_DIR, OUT_NAME = (sys.argv[1:4] if len(sys.argv) >= 4 else ("narration.json", "vo", "mix.m4a"))
spec = json.load(open(os.path.join(HERE, SPEC)))
vo = np.zeros((N, 2))
active = np.zeros(N)
report = []
for line in spec["lines"]:
    x = load(os.path.join(HERE, VO_DIR, line["id"] + ".wav"))
    if x.ndim == 2:
        x = x.mean(axis=1)
    x = trim(x)
    rms = np.sqrt(np.mean(x ** 2))
    x = x * (0.12 / rms)  # level-match every line
    s = int(line["at"] * SR)
    e = min(N, s + len(x))
    vo[s:e, 0] += x[: e - s]
    vo[s:e, 1] += x[: e - s]
    active[max(0, s - int(0.12 * SR)):min(N, e + int(0.25 * SR))] = 1
    report.append((line["id"], line["at"], round(len(x) / SR, 2)))

# Warm the voice slightly and keep it clean of rumble.
b, a = sg.butter(2, 90 / (SR / 2), "high")
vo = sg.lfilter(b, a, vo, axis=0)

# Ducking envelope: 1.0 -> 0.32 (about -10 dB), smoothed so it breathes.
duck = 1 - 0.68 * active
k = int(0.12 * SR)
duck = np.convolve(duck, np.hanning(2 * k) / np.hanning(2 * k).sum(), mode="same")

mix = music * 0.55 * duck[:, None] + sfx * 0.5 * (0.6 + 0.4 * duck[:, None]) + vo * 1.0
mix = np.tanh(mix * 1.1) / 1.1  # gentle safety saturation

os.makedirs(OUT_DIR, exist_ok=True)
tmp = os.path.join(HERE, "mix-raw.wav")
wavfile.write(tmp, SR, mix.astype(np.float32))
out = os.path.join(OUT_DIR, OUT_NAME)
subprocess.run(
    ["ffmpeg", "-y", "-loglevel", "error", "-i", tmp,
     "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", str(SR), "-c:a", "aac", "-b:a", "192k", out],
    check=True,
)
os.remove(tmp)
for r in report:
    print("%-12s at %5.2fs  len %.2fs  ends %5.2fs" % (r[0], r[1], r[2], r[1] + r[2]))
print("wrote", os.path.relpath(out, HERE))

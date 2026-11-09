"""Synthesize the SpotOn promo music bed and sound effects.

Writes music.wav and sfx.wav (48 kHz, stereo, float32) next to this script.
Everything is deterministic (fixed RNG seed), so re-running gives the same files.

Musical grid: 100 BPM (beat 0.6 s, bar 2.4 s), key of D major.
The first downbeat of the groove lands on "Spot it." at 6.8 s.
"""
import os
import numpy as np
import scipy.signal as sg
from scipy.io import wavfile

SR = 48000
DUR = 59.0
N = int(SR * DUR)
HERE = os.path.dirname(os.path.abspath(__file__))
rng = np.random.default_rng(20261109)

BEAT = 0.6
BAR = 4 * BEAT
DROP = 6.8


def mtof(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def tvec(dur):
    return np.arange(int(dur * SR)) / SR


def place(buf, sig, t, gain=1.0, pan=0.0):
    """Mix a mono or stereo signal into a stereo buffer at time t."""
    if sig.ndim == 1:
        a = (pan + 1) * np.pi / 4
        sig = np.stack([sig * np.cos(a), sig * np.sin(a)], axis=1) * np.sqrt(2)
    s = int(round(t * SR))
    if s >= len(buf):
        return
    e = min(len(buf), s + len(sig))
    if s < 0:
        sig = sig[-s:]
        s = 0
    buf[s:e] += sig[: e - s] * gain


def lp(x, fc, order=2):
    b, a = sg.butter(order, fc / (SR / 2), "low")
    return sg.lfilter(b, a, x, axis=0)


def hp(x, fc, order=2):
    b, a = sg.butter(order, fc / (SR / 2), "high")
    return sg.lfilter(b, a, x, axis=0)


def bp(x, f1, f2, order=2):
    b, a = sg.butter(order, [f1 / (SR / 2), f2 / (SR / 2)], "band")
    return sg.lfilter(b, a, x, axis=0)


def fade(sig, a=0.005, r=0.02):
    n = len(sig)
    env = np.ones(n)
    na, nr = min(n, int(a * SR)), min(n, int(r * SR))
    if na:
        env[:na] = np.linspace(0, 1, na)
    if nr:
        env[n - nr:] *= np.linspace(1, 0, nr)
    return sig * env if sig.ndim == 1 else sig * env[:, None]


def reverb(x, seconds=2.2, decay=0.55, wet=0.3):
    n = int(seconds * SR)
    t = np.arange(n) / SR
    irs = []
    for _ in range(2):
        ir = rng.standard_normal(n) * np.exp(-t / decay)
        ir = lp(ir, 6000)
        ir[: int(0.012 * SR)] = 0
        irs.append(ir / np.sqrt(np.sum(ir ** 2)))
    out = np.zeros_like(x)
    for c in range(2):
        out[:, c] = sg.fftconvolve(x[:, c], irs[c])[: len(x)]
    return x * (1 - wet) + out * wet * 1.6


def stereo_delay(x, time=0.45, fb=0.35, mix=0.3):
    d = int(time * SR)
    out = x.copy()
    tap = x.copy()
    for i in range(1, 5):
        tap = np.roll(tap, d, axis=0)
        tap[:d] = 0
        tap = tap[:, ::-1]  # ping-pong between channels
        out += tap * mix * fb ** (i - 1)
    return out


# ---------------------------------------------------------------- instruments

def saw(f, t, harmonics=18):
    out = np.zeros_like(t)
    for k in range(1, harmonics + 1):
        if f * k > 16000:
            break
        out += np.sin(2 * np.pi * f * k * t) / k
    return out


def pad_note(m, dur, attack=0.35, release=0.6):
    t = tvec(dur + release)
    f = mtof(m)
    s = sum(saw(f * 2 ** (c / 1200), t + i * 0.013) for i, c in enumerate((-7, 0, 7))) / 3
    env = np.minimum(1, t / attack)
    rel_start = dur
    env = np.where(t > rel_start, env * np.exp(-(t - rel_start) / (release / 4)), env)
    return s * env


def pluck(m, dur=0.5, bright=1.0):
    t = tvec(dur)
    f = mtof(m)
    s = np.sin(2 * np.pi * f * t) + 0.45 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t * 18 * bright) \
        + 0.25 * np.sin(2 * np.pi * 3 * f * t) * np.exp(-t * 30)
    return fade(s * np.exp(-t * 7.5), 0.002, 0.05)


def kick():
    t = tvec(0.42)
    f = 46 + 90 * np.exp(-t * 28)
    ph = 2 * np.pi * np.cumsum(f) / SR
    body = np.sin(ph) * np.exp(-t * 7.5)
    click = rng.standard_normal(len(t)) * np.exp(-t * 400) * 0.25
    return fade(body + click, 0.0005, 0.03)


def clap():
    t = tvec(0.35)
    n = bp(rng.standard_normal(len(t)), 900, 5200)
    env = np.exp(-t * 16)
    for off in (0.0, 0.011, 0.023):
        env += 0.6 * np.exp(-np.maximum(0, t - off) * 160) * (t >= off)
    return fade(n * env * 0.6, 0.001, 0.05)


def hat(open_=False):
    t = tvec(0.18 if open_ else 0.05)
    n = hp(rng.standard_normal(len(t)), 7500)
    return fade(n * np.exp(-t * (22 if open_ else 90)) * 0.5, 0.0005, 0.01)


def bass_note(m, dur):
    t = tvec(dur)
    f = mtof(m)
    s = np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * 2 * f * t) + 0.12 * np.sin(2 * np.pi * 3 * f * t)
    env = np.minimum(1, t / 0.01) * np.exp(-t * 1.6)
    return fade(s * env, 0.004, 0.04)


# ---------------------------------------------------------------- arrangement

CHORDS = {  # pad voicing, bass root, arp tones
    "D": ([50, 62, 66, 69, 76], 38, [74, 78, 81, 85]),
    "A": ([45, 61, 64, 69, 73], 33, [73, 76, 81, 85]),
    "Bm": ([47, 62, 66, 71, 74], 35, [74, 78, 83, 86]),
    "G": ([43, 59, 62, 67, 74], 31, [71, 74, 79, 83]),
}
PROG = ["D", "A", "Bm", "G"]

pads = np.zeros((N, 2))
plucks = np.zeros((N, 2))
drums = np.zeros((N, 2))
bass = np.zeros((N, 2))
side = np.ones(N)  # sidechain gain for pads and bass

# Intro: a Dmaj9 swell, then A leading into the drop.
for t0, name, d in ((0.0, "D", 4.4), (4.4, "A", 2.4)):
    voicing = CHORDS[name][0]
    for i, m in enumerate(voicing):
        place(pads, lp(pad_note(m, d, attack=1.6 if t0 == 0 else 0.6), 1100), t0, 0.16, pan=(i - 2) * 0.25)
# Intro shimmer arp, very soft, rising in level toward the drop.
for i in range(16):
    t0 = 2.0 + i * 0.3
    tones = CHORDS["D" if t0 < 4.4 else "A"][2]
    place(plucks, pluck(tones[i % 4] + 12, 0.5, 1.4), t0, 0.04 + 0.05 * i / 16, pan=0.5 if i % 2 else -0.5)


def section(t):
    if t < DROP:
        return "intro"
    if t < 35.6:
        return "groove"
    if t < 42.8:
        return "breakdown"
    if t < 50.0:
        return "build"
    if t < 53.9:
        return "drop"
    return "end"


bar_i = 0
bar_t = DROP
while bar_t < 54.0 - 1e-6:
    name = PROG[bar_i % 4]
    voicing, root, arp = CHORDS[name]
    sec = section(bar_t + 1e-3)  # bar times carry float error; bias into the bar
    bar_len = min(BAR, 54.0 - bar_t)
    full = sec in ("groove", "build", "drop")

    # pads
    padgain = 0.11 if sec != "breakdown" else 0.15
    for i, m in enumerate(voicing):
        place(pads, lp(pad_note(m, bar_len, attack=0.25), 3200 if full else 1800), bar_t, padgain, pan=(i - 2) * 0.28)

    # plucked arpeggio in 8ths
    pattern = [0, 1, 2, 3, 2, 1, 2, 3]
    for s in range(8):
        tt = bar_t + s * BEAT / 2
        if tt >= 54.0:
            break
        g = 0.13 if full else 0.09
        place(plucks, pluck(arp[pattern[s]], 0.45), tt, g * (1.0 if s % 2 == 0 else 0.75), pan=-0.35 if s % 2 else 0.35)

    # bass: root on 8ths with a little movement
    if sec != "breakdown":
        for s in range(8):
            tt = bar_t + s * BEAT / 2
            if tt >= 54.0:
                break
            m = root + (12 if s in (3, 7) else 0)
            place(bass, bass_note(m, BEAT / 2 * 0.95), tt, 0.32)
    else:
        place(bass, lp(pad_note(root, bar_len, attack=0.4), 300), bar_t, 0.28)

    # drums
    for b in range(4):
        tt = bar_t + b * BEAT
        if tt >= 54.0:
            break
        if full:
            place(drums, kick(), tt, 0.9)
            s0 = int(tt * SR)
            n = int(0.28 * SR)
            if s0 < N:
                curve = 1 - 0.5 * np.exp(-np.arange(min(n, N - s0)) / SR / 0.07)
                side[s0:s0 + len(curve)] = np.minimum(side[s0:s0 + len(curve)], curve)
            if b in (1, 3):
                place(drums, clap(), tt, 0.5)
        hat_gain = 0.0 if sec == "breakdown" else 0.22
        if hat_gain:
            place(drums, hat(), tt + BEAT / 2, hat_gain, pan=0.3)
            place(drums, hat(), tt + BEAT / 4, hat_gain * 0.35, pan=-0.3)
            place(drums, hat(), tt + 3 * BEAT / 4, hat_gain * 0.35, pan=-0.3)
    bar_i += 1
    bar_t = round(DROP + bar_i * BAR, 6)

# Snare roll into the dark-mode drop (48.8 -> 50.0), accelerating and rising.
roll_t = np.concatenate([48.8 + np.arange(4) * 0.15, 49.4 + np.arange(8) * 0.075])
for i, tt in enumerate(roll_t):
    place(drums, clap(), tt, 0.12 + 0.35 * i / len(roll_t), pan=0.0)

# Final chord at 54.0 rings out to the end.
for i, m in enumerate(CHORDS["D"][0] + [81]):
    place(pads, pad_note(m, 3.4, attack=0.02, release=1.8), 54.0, 0.13, pan=(i - 2.5) * 0.25)
for i, m in enumerate([74, 78, 81, 86, 90]):
    place(plucks, pluck(m, 1.6, 0.6), 54.0 + i * 0.09, 0.09, pan=(i - 2) * 0.3)

pads *= side[:, None]
bass *= side[:, None]
plucks = stereo_delay(plucks, time=0.45, fb=0.35, mix=0.35)

music = pads + plucks + drums * 0.85 + bass
music = reverb(music, seconds=2.4, decay=0.6, wet=0.18)
music = hp(music, 30)

# Master fades: gentle intro swell already in pads; fade out at the very end.
t_all = np.arange(N) / SR
music *= np.clip((DUR - t_all) / 1.2, 0, 1)[:, None]


# ---------------------------------------------------------------- sound effects

def noise(dur):
    return rng.standard_normal(int(dur * SR))


def bell_env(n, peak=0.7, sharp=2.0):
    x = np.linspace(0, 1, n)
    up = (x / peak) ** sharp
    down = ((1 - x) / (1 - peak)) ** sharp
    return np.where(x < peak, up, down)


def whoosh(dur=0.7, lo=(200, 900), hi=(1500, 6000), peak=0.6, deep=False):
    n = int(dur * SR)
    x = noise(dur)
    a = bp(x, *lo)
    b = bp(x, *hi)
    mixc = np.linspace(0, 1, n) ** 1.2
    s = a * (1 - mixc) + b * mixc
    if deep:
        t = tvec(dur)
        s = s * 0.7 + np.sin(2 * np.pi * np.cumsum(110 * np.exp(-t * 2.5) + 40) / SR) * 0.9
    s = s * bell_env(n, peak, 2.0)
    pan = np.linspace(-0.6, 0.6, n)
    a2 = (pan + 1) * np.pi / 4
    return np.stack([s * np.cos(a2), s * np.sin(a2)], axis=1) * np.sqrt(2)


def riser(dur=1.0):
    n = int(dur * SR)
    t = tvec(dur)
    x = noise(dur)
    s = bp(x, 300, 1500) * (1 - t / dur) + bp(x, 2500, 9000) * (t / dur)
    f = 180 * 2 ** (t / dur * 2.6)
    tone = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.25
    return fade((s * 0.8 + tone) * (t / dur) ** 2.2, 0.01, 0.02)


def shimmer(dur=1.8):
    t = tvec(dur)
    s = sum(np.sin(2 * np.pi * mtof(m) * t + i) * np.exp(-t * (2.2 + i * 0.35)) for i, m in enumerate([86, 90, 93, 98, 100, 105]))
    return fade(s / 4, 0.003, 0.05)


def tick(f=2400, dur=0.03):
    t = tvec(dur)
    return fade(np.sin(2 * np.pi * f * t) * np.exp(-t * 160), 0.0005, 0.005)


def thock():
    t = tvec(0.4)
    f = 60 + 70 * np.exp(-t * 30)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9)
    snap = bp(noise(0.4), 1500, 6000) * np.exp(-t * 70) * 0.5
    tone = np.sin(2 * np.pi * 220 * t) * np.exp(-t * 18) * 0.3
    return fade(body + snap + tone, 0.0005, 0.03)


def pop(f0=420, f1=900):
    t = tvec(0.12)
    f = f0 + (f1 - f0) * np.minimum(1, t / 0.04)
    return fade(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 35), 0.001, 0.01)


def sparkle(count=7, base=88):
    out = np.zeros(int(1.2 * SR))
    for i in range(count):
        t = tvec(0.5)
        m = base + [0, 4, 7, 12, 16, 19, 24, 28][i % 8]
        s = np.sin(2 * np.pi * mtof(m) * t) * np.exp(-t * 12) * (0.8 - i * 0.05)
        s0 = int(i * 0.045 * SR)
        out[s0:s0 + len(s)] += s[: len(out) - s0]
    return fade(out * 0.5, 0.001, 0.05)


def ding(f=1318.5):
    t = tvec(1.4)
    s = np.sin(2 * np.pi * f * t) * np.exp(-t * 3.2) + 0.35 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t * 7) \
        + 0.15 * np.sin(2 * np.pi * f * 5.4 * t) * np.exp(-t * 12)
    return fade(s * 0.6, 0.001, 0.05)


def whoop():
    t = tvec(0.25)
    f = 380 + 900 * np.minimum(1, t / 0.13) ** 0.7
    return fade(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 14) * 0.7, 0.002, 0.02)


def key_click():
    t = tvec(0.025)
    return fade(bp(noise(0.025), 2000, 7000) * np.exp(-t * 300) * 0.6, 0.0005, 0.005)


def marker(dur=0.7):
    t = tvec(dur)
    x = bp(noise(dur), 2500, 7500)
    am = 0.6 + 0.4 * np.sin(2 * np.pi * 26 * t)
    return fade(x * am * bell_env(len(t), 0.4, 1.3) * 0.5, 0.01, 0.05)


def coin():
    out = np.zeros(int(0.8 * SR))
    for i, f in enumerate((987.8, 1318.5)):
        t = tvec(0.7)
        s = (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * 3 * f * t)) * np.exp(-t * 6)
        s0 = int(i * 0.075 * SR)
        out[s0:s0 + len(s)] += s[: len(out) - s0]
    return fade(out * 0.45, 0.001, 0.05)


def impact():
    t = tvec(2.5)
    f = 38 + 80 * np.exp(-t * 9)
    sub = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 1.6)
    crack = lp(noise(2.5), 3500) * np.exp(-t * 9) * 0.6
    return fade(sub + crack, 0.0005, 0.2)


sfx = np.zeros((N, 2))
# 1. intro
place(sfx, riser(1.0), 0.0, 0.35)
place(sfx, shimmer(), 1.0, 0.35)
place(sfx, thock() * 0.6, 1.0, 0.6)
for i in range(6):
    place(sfx, tick(2000 + i * 180), 1.75 + i * 0.06, 0.25, pan=-0.5 + i * 0.2)
# 2. hook
place(sfx, whoosh(0.6), 4.7, 0.3)
place(sfx, riser(1.4), 5.4, 0.25)
for i, tt in enumerate((6.8, 7.4, 8.0)):
    place(sfx, thock(), tt, 0.75 + i * 0.1)
place(sfx, sparkle(), 8.6, 0.35)
# 3. dashboard
place(sfx, whoosh(0.8, peak=0.55), 9.45, 0.4)
for i, tt in enumerate((10.9, 11.35)):
    place(sfx, pop(), tt, 0.45, pan=-0.3 if i == 0 else 0.4)
# 4. AI enrichment
place(sfx, whoosh(0.8, peak=0.55), 15.15, 0.4)
place(sfx, whoosh(0.6, peak=0.5), 16.6, 0.35)
place(sfx, sparkle(8, 91), 17.4, 0.45)
place(sfx, shimmer(1.4), 17.45, 0.18)
# 5. practice carousel
place(sfx, whoosh(0.9, peak=0.5), 23.15, 0.4)
for k in range(1, 5):
    place(sfx, whoosh(0.7, peak=0.5), 23.9 + k * 2.25 - 0.6, 0.3)
# 6. tutor
place(sfx, whoosh(0.8, peak=0.55), 34.55, 0.35)
place(sfx, whoop(), 36.0, 0.5, pan=0.3)
for i in range(7):
    place(sfx, key_click(), 37.1 + i * 0.13, 0.35, pan=-0.2)
place(sfx, ding(), 38.15, 0.4, pan=-0.2)
place(sfx, marker(), 39.0, 0.35)
# 7. progress
place(sfx, whoosh(0.8, peak=0.55), 43.15, 0.35)
last = 0
for v in range(20, 396, 20):
    p = 1 - (1 - v / 395) ** (1 / 3)
    tt = 44.0 + 2.0 * p
    if tt - last > 0.045:
        place(sfx, tick(2600 + v * 2, 0.025), tt, 0.22)
        last = tt
place(sfx, coin(), 46.2, 0.55, pan=0.2)
# 8. dark mode
place(sfx, whoosh(0.8, peak=0.55), 48.65, 0.35)
place(sfx, riser(1.2), 48.8, 0.3)
place(sfx, whoosh(1.6, lo=(60, 400), hi=(400, 2500), peak=0.35, deep=True), 49.9, 0.55)
# 9. outro
place(sfx, impact(), 54.0, 0.7)
place(sfx, shimmer(2.4), 54.05, 0.3)

sfx = reverb(sfx, seconds=1.8, decay=0.45, wet=0.2)


def write(name, x):
    peak = np.max(np.abs(x))
    x = x / peak * 0.89 if peak > 0.89 else x
    wavfile.write(os.path.join(HERE, name), SR, x.astype(np.float32))
    print(name, "peak", round(float(peak), 3))


write("music.wav", music)
write("sfx.wav", sfx)

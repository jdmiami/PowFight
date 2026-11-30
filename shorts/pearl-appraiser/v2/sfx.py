"""Synthesizes the 6.000 s soundtrack for The Pearl Appraiser v2 (48 kHz stereo WAV).

Every cue is timed to the v2 picture cut; the loudest hit lands at 4.12 s as his
jaw drops. Usage: python3 sfx.py out.wav
"""
import sys
import wave

import numpy as np

SR = 48000
DUR = 6.0
N = int(SR * DUR)
rng = np.random.default_rng(7)
t_all = np.arange(N) / SR


def band(x, lo, hi):
    """Zero-phase band-pass via FFT with soft edges."""
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    m = np.ones_like(f)
    if lo:
        m *= 1 / (1 + (lo / np.maximum(f, 1)) ** 4)
    if hi:
        m *= 1 / (1 + (f / hi) ** 4)
    return np.fft.irfft(X * m, len(x))


def env(n, a, d, curve=4.0):
    """Attack (s) then exponential-ish decay over d (s)."""
    t = np.arange(n) / SR
    att = np.clip(t / max(a, 1e-4), 0, 1)
    dec = np.exp(-curve * np.clip(t - a, 0, None) / max(d, 1e-4))
    return att * dec


def place(buf, sig, at, gain=1.0, pan=0.0):
    i = int(at * SR)
    if i >= N:
        return
    sig = sig[: N - i] * gain
    l, r = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
    buf[0, i:i + len(sig)] += sig * l * 1.414
    buf[1, i:i + len(sig)] += sig * r * 1.414


def tone(freqs, dur, amps=None, kind='sine'):
    t = np.arange(int(dur * SR)) / SR
    out = np.zeros_like(t)
    amps = amps or [1.0] * len(freqs)
    for f, a in zip(freqs, amps):
        ph = 2 * np.pi * f * t
        if kind == 'saw':
            out += a * (2 * ((f * t) % 1.0) - 1)
        else:
            out += a * np.sin(ph)
    return out


def sweep(f0, f1, dur, shape=1.0):
    t = np.arange(int(dur * SR)) / SR
    p = (t / dur) ** shape
    f = f0 * (f1 / f0) ** p
    return np.sin(2 * np.pi * np.cumsum(f) / SR)


def noise(dur):
    return rng.standard_normal(int(dur * SR))


mix = np.zeros((2, N))

# --- room tone (whole piece) ---
room = band(noise(DUR), 80, 900) * 0.012
room *= np.clip(t_all / 0.15, 0, 1) * np.clip((DUR - t_all) / 0.25, 0, 1)
mix += room

# --- SETUP / EXPECTATION: contented celesta arpeggio ---
def celesta(f, dur=1.2):
    s = tone([f, 2 * f, 3.01 * f, 4.2 * f], dur, [1, 0.35, 0.12, 0.06])
    return s * env(len(s), 0.004, dur * 0.8, 5)

for at, f, pan in [(0.05, 523.25, -0.3), (0.30, 659.25, -0.1), (0.55, 783.99, 0.1), (0.80, 1046.5, 0.3)]:
    place(mix, celesta(f), at, 0.10, pan)

# --- glint "ting" at 1.15 ---
ting = tone([2637, 3951, 5274, 7040], 1.0, [1, 0.6, 0.35, 0.2])
ting *= env(len(ting), 0.002, 0.8, 5)
ting *= 1 + 0.15 * np.sin(2 * np.pi * 7 * np.arange(len(ting)) / SR)
place(mix, ting, 1.10, 0.13, -0.15)

# --- push-in whoosh 0.98 → 2.03 (lands on the cut to the close-up) ---
dur = 1.05
wn = noise(dur)
chunks = []
hop = 2400
for k in range(0, len(wn), hop):
    seg = wn[k:k + hop]
    p = k / len(wn)
    lo = 200 + 2500 * p ** 2
    chunks.append(band(seg, lo, lo * 2.2))
wh = np.concatenate(chunks)[: len(wn)]
tw = np.arange(len(wh)) / len(wh)
wh *= tw ** 2.5 * np.clip((1 - tw) / 0.04, 0, 1)
place(mix, wh, 0.98, 0.55)

# --- tension drone 2.00 → 4.00 ---
dd = 2.00
dr = tone([55, 82.4, 110.3], dd, [1, 0.5, 0.25]) + 0.12 * tone([880, 932.3], dd)
td = np.arange(len(dr)) / SR
dr *= (0.25 + 0.75 * (td / dd)) * (1 + 0.25 * np.sin(2 * np.pi * 5.5 * td))
dr *= np.clip(td / 0.15, 0, 1) * np.clip((dd - td) / 0.01, 0, 1)
place(mix, dr, 2.00, 0.11)

# --- seam creak 2.42 → 2.85 (accelerating grain clicks) ---
creak = np.zeros(int(0.45 * SR))
tt = 0.0
k = 0
while tt < 0.42:
    i = int(tt * SR)
    g = band(noise(0.012), 300, 1400) * env(int(0.012 * SR), 0.0005, 0.01, 6)
    creak[i:i + len(g)] += g[: len(creak) - i]
    tt += 0.028 * (1 - 0.5 * tt / 0.42)
    k += 1
creak = band(creak, 150, 2000)
place(mix, creak, 2.42, 0.55, 0.05)

# --- wet eye-opening squelch 2.62 → 2.92 ---
sq = band(noise(0.3), 200, 1500) * 0.6 + 0.6 * sweep(160, 420, 0.3, 0.6)
sq *= env(len(sq), 0.03, 0.27, 3)
place(mix, sq, 2.62, 0.30)

# --- eye dart "zip" at 3.76 (eye swings up to him after the blink) ---
zp = sweep(900, 2600, 0.09) * env(int(0.09 * SR), 0.003, 0.085, 4)
place(mix, zp, 3.76, 0.12, 0.2)

# --- blink plips ---
for at in (3.50, 3.68):
    pl = sweep(1300, 520, 0.05) * env(int(0.05 * SR), 0.001, 0.05, 6)
    place(mix, pl, at, 0.16)

# --- pull-back reverse whoosh 3.94 → 4.10 ---
rw = band(noise(0.16), 400, 5000)
rw *= np.linspace(0, 1, len(rw)) ** 3
place(mix, rw, 3.94, 0.6)

# --- THE HIT at 4.12: thump + brass stab + crash + monocle pop ---
HIT = 4.12
kick = sweep(160, 42, 0.45, 0.35) * env(int(0.45 * SR), 0.002, 0.45, 4)
place(mix, kick, HIT, 1.0)
stab_notes = [116.5, 233.1, 293.7, 349.2, 415.3, 466.2]
stab = tone(stab_notes, 0.9, [0.8, 1, 0.8, 0.7, 0.6, 0.5], kind='saw')
stab = band(stab, 90, 2600)
stab *= env(len(stab), 0.008, 0.85, 3.2)
place(mix, stab, HIT, 0.32, -0.1)
place(mix, stab, HIT + 0.012, 0.28, 0.1)
crash = band(noise(1.6), 3500, 14000) * env(int(1.6 * SR), 0.002, 1.6, 4.5)
place(mix, crash, HIT, 0.32)
pop = sweep(1500, 700, 0.04) * env(int(0.04 * SR), 0.0005, 0.04, 6)
place(mix, pop, 4.33, 0.5, 0.35)  # monocle pops off his eye

# --- monocle bounces: glassy/metal tinks, then a spinning settle ---
def tink(level):
    s = tone([2210, 3420, 5390, 7610], 0.5, [1, 0.6, 0.45, 0.25])
    s *= env(len(s), 0.0008, 0.35, 6)
    click = band(noise(0.006), 3000, 12000) * 0.5
    s[: len(click)] += click
    return s * level

for at, lvl in zip((4.60, 4.80, 4.93, 5.02), (1.0, 0.6, 0.4, 0.25)):
    place(mix, tink(lvl), at, 0.33, 0.35)

rattle_len = 0.26
rt = np.zeros(int(rattle_len * SR))
tt, gap = 0.0, 0.045
while tt < rattle_len - 0.01:
    i = int(tt * SR)
    s = tone([2600, 4100], 0.02, [1, 0.5]) * env(int(0.02 * SR), 0.0005, 0.02, 6)
    rt[i:i + len(s)] += s[: len(rt) - i] * (1 - tt / rattle_len)
    tt += gap
    gap = max(0.008, gap * 0.8)
place(mix, rt, 5.05, 0.16, 0.35)

# --- hands slap onto his cheeks at 4.74 ---
slap = band(noise(0.08), 250, 3500) * env(int(0.08 * SR), 0.001, 0.07, 6)
place(mix, slap, 4.74, 0.35, -0.2)
place(mix, slap, 4.745, 0.35, 0.2)

# --- master ---
peak = np.max(np.abs(mix))
mix = mix / peak * 0.89
mix[:, -int(0.03 * SR):] *= np.linspace(1, 0, int(0.03 * SR))
pcm = (np.clip(mix, -1, 1) * 32767).astype(np.int16).T.copy()

out = sys.argv[1] if len(sys.argv) > 1 else 'sfx.wav'
with wave.open(out, 'wb') as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(pcm.tobytes())
print(f'wrote {out}: {N} samples, {N / SR:.3f} s')

"""Synthesise the original Halqavar score and sound effects (numpy + stdlib only).

Usage:  python scripts/make_score.py            -> SourceArt/Audio/S_*.wav (48 kHz, 16-bit, stereo)

Everything is rendered into circular buffers: note tails, filters, echoes and
reverb all wrap round the loop point, so every loop is seamless by construction.

The theme ("the widening gate"): eight bars of 10/8 (3+2+3+2) in D Mixolydian flat-6,
opening with intervals that widen in alternate directions, F#-G-E-A-D-Bb. Day states it
on D, Night re-harmonises it around G minor (same notes), Flight lifts it to E, then G.
"""
import os
import time
import wave

import numpy as np

SR = 48000
SEED = 71093
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "SourceArt", "Audio")
TAU = 2 * np.pi
SCALE = (0, 2, 4, 5, 7, 8, 10)          # Mixolydian flat-6
NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "Bb", "B")
# ---------------------------------------------------------------- composition
def tune(text):
    """'degree:eighths' cells, bars split by '|'; degree 0 = D4, '-' = rest."""
    return [[(None if d == "-" else int(d), int(n)) for d, n in (c.split(":") for c in bar.split())]
            for bar in text.split("|")]
THEME = tune("2:3 3:2 1:3 4:2 | 0:3 5:4 4:1 3:2 | 1:3 6:2 5:1 4:2 3:2 | 4:3 2:5 -:2 |"
             "7:3 6:2 4:3 5:2 | 3:3 8:4 7:1 6:2 | 5:3 3:2 4:1 2:2 1:2 | 0:8 -:2")
COUNTER = tune("0:5 -1:5 | -2:5 0:5 | -1:5 1:5 | 0:3 -3:5 -1:2 | -2:5 -4:5 | -1:5 3:5 | 1:5 0:5 | -5:5 -3:3 -1:2")
# Development: the gate motif in sequence, inverted, then broken into short cells.
DEVELOP = tune("4:3 5:2 3:3 6:2 | 7:3 6:2 8:3 5:2 | 8:3 7:2 10:3 6:2 | 10:5 7:3 -:2 |"
               "8:1 7:1 6:1 8:2 7:1 6:1 4:1 6:2 | 9:1 8:1 7:1 9:2 8:1 7:1 5:1 7:2 | 8:5 6:3 8:2 | 4:3 5:2 3:3 1:2")
DEV_COUNTER = tune("-3:5 -1:5 | 0:5 -2:5 | 1:5 -1:5 | 3:3 0:5 -2:2 | 1:5 -1:5 | 2:5 0:5 | 3:5 1:5 | -1:5 -3:5")
# Night middle section: bowed line written for H_NIGHT2 under the half-speed chimes.
NIGHT_LINE = tune("-3:5 -1:5 | -1:5 -4:5 | 0:5 -2:5 | 1:5 0:5 | 0:5 2:5 | 1:5 -1:5 | -3:5 -1:5 | 0:5 -3:5")
# chord name -> (bass degree, upper voices)
CHORDS = {
    "D": (-14, (-3, 0, 2)), "D7": (-14, (-3, -1, 2)), "D/F#": (-12, (-3, 0, 2)),
    "Gm": (-11, (-4, -2, 0)), "Gm6": (-11, (-4, -2, 1)), "Gm/D": (-14, (-4, -2, 0)),
    "C": (-15, (-4, -1, 1)), "C/E": (-13, (-4, -1, 1)), "Am": (-10, (-3, -1, 1)),
    "Am6": (-10, (-3, -1, 2)), "Bb+": (-9, (-5, -2, 0)), "Eo7": (-13, (-4, -2, 0)),
}
H_THEME = ["D", "Gm", "C", "D", "Gm", "C", "Gm6", "D"]
H_DEV = ["Am", "Bb+", "C", "Gm", "Am", "Bb+", "C/E", "Am"]
H_NIGHT = ["D/F#", "Gm", "C", "Am6", "Bb+", "C/E", "Eo7", "Gm"]
H_NIGHT2 = ["D7", "C/E", "Gm", "Gm6", "Bb+", "C/E", "Am6", "D7"]

def midi(deg, tr=0):
    return 62 + tr + 12 * (deg // 7) + SCALE[deg % 7]
def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)
def note_name(m):
    return f"{NAMES[m % 12]}{m // 12 - 1}"

def flatten(bars, first_bar, tr=0, octave=0, vel=0.8, stretch=1):
    """Bars -> [(start eighth, length, midi, velocity)], accents on the 3+2+3+2 groups."""
    out, pos = [], first_bar * 10
    n, i = sum(len(b) for b in bars), 0
    for bar in bars:
        inside = 0
        for deg, dur in bar:
            if deg is not None:
                accent = 1.0 if inside in (0, 5) else 0.88
                arch = 0.82 + 0.18 * np.sin(np.pi * (i + 0.5) / n)
                out.append((pos, dur * stretch, midi(deg, tr) + 12 * octave, vel * accent * arch))
            pos, inside, i = pos + dur * stretch, inside + dur, i + 1
        assert inside == 10, bar
    return out
# ------------------------------------------------------------------------ dsp
def freq_filter(x, curve):
    """Circular filtering of a (…, n) signal by a real or complex curve of frequency."""
    n = x.shape[-1]
    return np.fft.irfft(np.fft.rfft(x) * curve(np.fft.rfftfreq(n, 1 / SR)), n)
def bump(f, centre, octaves, db):
    return 10 ** (db / 20 * np.exp(-0.5 * (np.log2(np.maximum(f, 1) / centre) / octaves) ** 2))
def lowpass(f, fc, order=2):
    return 1 / np.sqrt(1 + (f / fc) ** (2 * order))
def highpass(f, fc, order=2):
    r = (f / fc) ** order
    return r / np.sqrt(1 + r * r)

def smooth(x, seconds):
    """Zero-lag moving average (two passes)."""
    k = int(seconds * SR) | 1
    for _ in range(2):
        c = np.cumsum(np.concatenate([np.full(k // 2 + 1, x[0]), x, np.full(k // 2, x[-1])]))
        x = (c[k:] - c[:-k]) / k
    return x

def wavetable(partials, size=4096):
    ph = np.arange(size + 1) / size * TAU
    return sum(a * np.sin((k + 1) * ph + 0.7 * k) for k, a in enumerate(partials))

def read_table(tab, cycles):
    pos = (cycles % 1.0) * (len(tab) - 1)
    i = pos.astype(np.int32)
    return tab[i] + (tab[i + 1] - tab[i]) * (pos - i)

def reverb_ir(rng, t60, seconds, damp):
    n = int(seconds * SR)
    t = np.arange(n) / SR
    out = np.zeros((2, n))
    f = np.fft.rfftfreq(n, 1 / SR)
    for lo, hi, mul in ((90, 400, 1.1), (400, 1600, 1.0), (1600, 5000, 0.72), (5000, 13000, 0.4)):
        band = highpass(f, lo, 3) * lowpass(f, hi, 3) * (damp if lo >= 1600 else 1)
        noise = np.fft.irfft(np.fft.rfft(rng.standard_normal((2, n))) * band, n)
        out += noise * 10 ** (-3 * t / (t60 * mul))
    out *= np.clip((t - 0.017) / 0.03, 0, 1)
    for ch in range(2):
        for tap, g in zip(rng.uniform(0.009, 0.07, 9), np.linspace(9, 3, 9)):
            out[ch, int(tap * SR)] += g * rng.choice((-1, 1))
    out *= np.clip((seconds - t) / 0.2, 0, 1)
    return out / np.sqrt((out ** 2).sum(axis=1, keepdims=True))
# ---------------------------------------------------------------- instruments
class Pluck:
    """Karplus-Strong double course, with the string loop solved in the frequency domain.
    y[n] = x[n] + g((1-s) y[n-N] + s y[n-N-1]) is evaluated as X / (1 - loop), which
    gives exact fractional tuning and needs no per-sample Python loop.
    """
    def __init__(self, rng, sustain=3.1, damping=0.3, bright=5200, course=3.0):
        self.rng, self.sustain, self.damping = rng, sustain, damping
        self.bright, self.course, self.cache = bright, course, {}
    def note(self, m, vel):
        level = int(np.clip(round(vel * 5), 1, 6))
        key = (m, level, int(self.rng.integers(3)))
        if key not in self.cache:
            self.cache[key] = self._render(m, level / 5)
        return self.cache[key] * vel
    def _render(self, m, vel):
        f0 = hz(m)
        t60 = float(np.clip(self.sustain * (220 / f0) ** 0.3, 0.7, 5.0))
        n = 1 << 17 if t60 < 2.4 else 1 << 18
        w = TAU * np.fft.rfftfreq(n, 1 / SR) / SR
        f = w * SR / TAU
        period = SR / f0
        burst, k = np.zeros(n), int(period)
        burst[:k] = 0.32 * self.rng.uniform(-1, 1, k)
        burst[: k // 3] += np.hanning(k // 3 + 2)[1:-1] * 0.8
        spec = np.fft.rfft(burst) * lowpass(f, self.bright * (0.35 + 0.75 * vel), 1)
        spec *= 1 - np.exp(-1j * w * period * self.rng.uniform(0.17, 0.23))    # pluck point
        total, s = 0, self.damping * min(1.0, 220 / f0) ** 0.6
        for cents in (-self.course / 2, self.course / 2):
            p = SR / (f0 * 2 ** (cents / 1200))
            g = 10 ** (-3 * p / SR / t60)
            loop = g * ((1 - s) + s * np.exp(-1j * w)) * np.exp(-1j * w * (p - s))
            total = total + spec / (1 - loop)
        y, t = np.fft.irfft(total, n), np.arange(n) / SR
        y *= np.clip(t / 0.0015, 0, 1) * np.clip((n / SR - t) / 0.4, 0, 1) ** 2
        return y / np.sqrt(np.mean(y[: SR // 2] ** 2)) * 0.2

def flute_line(rng, notes, eighth, total):
    """One breath-driven legato voice: gliding pitch, late vibrato, pitched air noise."""
    n = int(total * SR)
    t = np.arange(n) / SR
    pitch, amp, vib = np.zeros(n), np.zeros(n), np.zeros(n)
    prev = 0
    for i, (st, du, m, v) in enumerate(notes):
        a = int(st * eighth * SR)
        b = min(n, int((st + du) * eighth * SR))
        joined = i + 1 < len(notes) and abs(notes[i + 1][0] - st - du) < 1e-6
        pitch[prev:] = m
        prev = a + int(0.5 * (b - a))
        pitch[a:] = m
        x = np.linspace(0, 1, b - a, endpoint=False)
        swell = 0.78 + 0.3 * np.sin(np.pi * x ** 0.8)
        amp[a:b] = v * swell * (1 if joined else np.clip((1 - x) / 0.25, 0, 1))
        dip = min(int(0.022 * SR), b - a)
        amp[a:a + dip] *= 0.5
        vib[a:b] = np.clip(((b - a) * x / SR - 0.28) / 0.5, 0, 1)
    pitch, amp, vib = smooth(pitch, 0.028), smooth(amp, 0.036), smooth(vib, 0.08)
    drift = smooth(rng.standard_normal(n), 0.35)
    drift /= drift.std()
    rate = 4.9 + 0.25 * drift
    m = pitch + 0.17 * vib * np.sin(TAU * np.cumsum(rate) / SR) + 0.03 * drift
    ph = np.cumsum(hz(m)) / SR
    soft = read_table(wavetable([1, 0.16, 0.07, 0.015]), ph)
    full = read_table(wavetable([1, 0.42, 0.24, 0.09, 0.05, 0.02]), ph)
    blend = np.clip(amp, 0, 1)
    tone = soft * (1 - blend) + full * blend
    air = rng.standard_normal(n)
    near = freq_filter(air, lambda f: lowpass(f, 170, 1)) * 9
    hiss = freq_filter(air, lambda f: highpass(f, 1800) * lowpass(f, 6500))
    chiff = 1 + 1.6 * np.clip(np.gradient(amp) * SR / 14, 0, 1)
    breath = near * (np.sin(TAU * ph) + 0.6 * np.sin(2 * TAU * ph)) * 0.10 + hiss * 0.075
    return amp * (tone * (1 + 0.1 * vib * np.sin(TAU * np.cumsum(rate) / SR)) + breath * chiff)

SAW = wavetable([1 / (k + 1) ** 1.15 for k in range(16)])

def bowed(rng, m, dur, vel, attack=0.5, release=0.7, players=4):
    """A small bowed section on one note -> stereo, long enough for its release."""
    n = int((dur + release) * SR)
    t = np.arange(n) / SR
    env = np.clip(t / attack, 0, 1) ** 1.3 * np.clip((dur + release - t) / release, 0, 1) ** 1.5
    env *= 0.85 + 0.15 * np.sin(np.pi * np.clip(t / dur, 0, 1))
    out = np.zeros((2, n))
    for p in range(players):
        cents = rng.normal(0, 4.5)
        rate, ph0 = rng.uniform(4.4, 5.7), rng.uniform(0, TAU)
        depth = 0.0042 * np.clip((t - 0.3) / 0.7, 0, 1)
        f = hz(m) * 2 ** (cents / 1200) * (1 + depth * np.sin(TAU * rate * t + ph0))
        y = read_table(SAW, np.cumsum(f) / SR + rng.uniform())
        pan = (p + 0.5) / players * 0.7 + 0.15
        out += y * np.array([[np.cos(pan * np.pi / 2)], [np.sin(pan * np.pi / 2)]])
    return out * env * vel / np.sqrt(players)

def chime(rng, m, vel):
    """Water-tuned bowl: inharmonic partials whose pitch and level sway as the water moves."""
    t = np.arange(int(4.5 * SR)) / SR
    sway = np.exp(-t / 1.6) * np.sin(TAU * rng.uniform(1.7, 2.6) * t + rng.uniform(0, TAU))
    y = 0
    for ratio, a, t60 in ((1, 1, 4.2), (1.004, 0.5, 3.8), (2.71, 0.42, 2.1), (5.12, 0.16, 1.0), (8.2, 0.06, 0.45)):
        if hz(m) * ratio < 15000:
            ph = TAU * hz(m) * ratio * np.cumsum(1 + 0.0028 * sway) / SR
            y += a * np.sin(ph + rng.uniform(0, TAU)) * 10 ** (-3 * t / t60) * (1 + 0.22 * sway)
    return y * np.clip(t / 0.004, 0, 1) * np.clip((4.5 - t) / 0.5, 0, 1) * vel

def drum(rng, kind, vel):
    """Hand drums: 'dum' (palm, centre), 'tek' (fingers, rim), 'ka' (ghost), 'shk' (seed shaker)."""
    length = {"dum": 0.9, "tek": 0.35, "ka": 0.2, "shk": 0.14}[kind]
    t = np.arange(int(length * SR)) / SR
    noise = rng.standard_normal(len(t))
    if kind == "shk":
        body = freq_filter(noise, lambda f: highpass(f, 4200) * lowpass(f, 9500))
        return body * np.sin(np.pi * np.clip(t / length, 0, 1) ** 0.6) ** 2 * vel * 0.5
    base, t60, slap, band = {"dum": (82, 0.62, 0.10, 900), "tek": (232, 0.2, 0.42, 2600),
                             "ka": (290, 0.11, 0.3, 2100)}[kind]
    base *= rng.uniform(0.985, 1.015)
    ph = TAU * np.cumsum(base * (1 + 0.32 * vel * np.exp(-t / 0.028))) / SR
    y = 0
    for ratio, a in ((1, 1), (1.594, 0.45), (2.136, 0.28), (2.653, 0.16), (3.6, 0.08)):
        y += a * np.sin(ph * ratio) * 10 ** (-3 * t * ratio ** 0.7 / t60)
    skin = freq_filter(noise, lambda f: bump(f, band, 0.55, 40) / 100) * np.exp(-t / 0.016)
    y = y * 0.8 + slap * skin * 2.2
    return y * np.clip(t / 0.0012, 0, 1) * np.clip((length - t) / 0.05, 0, 1) * vel
# ------------------------------------------------------------------ the mixer
BUS_EQ = {
    "pluck": lambda f: highpass(f, 60) * bump(f, 210, 0.5, 3) * bump(f, 480, 0.4, 2) * bump(f, 2600, 0.6, 2.5) * lowpass(f, 9500, 1),
    "bass": lambda f: highpass(f, 42) * bump(f, 120, 0.7, 3) * lowpass(f, 2600, 1),
    "strings": lambda f: highpass(f, 130) * bump(f, 290, 0.35, 3) * bump(f, 520, 0.3, 2) * bump(f, 1500, 0.4, -3) * lowpass(f, 3000, 1),
    "solo": lambda f: highpass(f, 170) * bump(f, 450, 0.4, 3) * bump(f, 2700, 0.4, 3) * lowpass(f, 4200, 1),
    "flute": lambda f: highpass(f, 200) * lowpass(f, 9000, 1),
    "chime": lambda f: highpass(f, 250) * lowpass(f, 9000, 1),
    "drums": lambda f: highpass(f, 45) * lowpass(f, 11000, 1),
}

class Piece:
    def __init__(self, bars, eighth, seed):
        self.rng = np.random.default_rng((SEED, seed))
        self.eighth, self.n = eighth, int(round(bars * 10 * eighth * SR))
        self.bus, self.key = {}, 0
        self.lute = Pluck(self.rng)
        self.low = Pluck(self.rng, sustain=3.4, damping=0.45, bright=2200, course=2.0)
    def put(self, bus, sig, eighths, gain=1.0, pan=0.0, loose=0.005):
        """Add mono/stereo material at a musical time, wrapping past the loop point."""
        if sig.ndim == 1:
            a = (pan + 1) * np.pi / 4
            sig = np.stack([sig * np.cos(a), sig * np.sin(a)])
        dst = self.bus.setdefault(bus, np.zeros((2, self.n)))
        at, done = int((eighths * self.eighth + self.rng.normal(0, loose)) * SR) % self.n, 0
        while done < sig.shape[1]:
            k = min(self.n - at, sig.shape[1] - done)
            dst[:, at:at + k] += gain * sig[:, done:done + k]
            done, at = done + k, 0
    def pluck_line(self, notes, pan=0.0, gain=1.0, ornament=0.0):
        for st, du, m, v in notes:
            self.put("pluck", self.lute.note(m, v), st, gain, pan)
            if du >= 5:                                   # long tones answered an octave below
                self.put("pluck", self.lute.note(m - 12, v * 0.55), st + 3, gain, -pan)
            if du >= 3 and self.rng.random() < ornament:  # quick upper-neighbour turn
                up = next(k for k in (1, 2) if (m + k - self.key - 62) % 12 in SCALE)
                self.put("pluck", self.lute.note(m + up, v * 0.45), st + du - 0.7, gain, pan)
                self.put("pluck", self.lute.note(m, v * 0.5), st + du - 0.35, gain, pan)
    def flute(self, notes, gain=1.0, pan=0.12):
        t0 = notes[0][0]
        local = [(s - t0 + 0.5, d, m, v) for s, d, m, v in notes]
        span = (local[-1][0] + local[-1][1]) * self.eighth + 0.4
        self.put("flute", flute_line(self.rng, local, self.eighth, span), t0 - 0.5, gain, pan, 0)
    def bow_line(self, notes, gain=1.0, bus="solo"):
        for st, du, m, v in notes:
            sec = du * self.eighth
            self.put(bus, bowed(self.rng, m, sec, v, min(0.16, sec * 0.35), 0.22, 3), st - 0.15, gain)
    def pad(self, chords, bar, level, tr=0, low=True):
        """Bowed chords, with common tones held through bar lines."""
        level = np.broadcast_to(level, (len(chords),))
        voices = [[midi(d, tr) for d in CHORDS[c][1]] for c in chords]
        for v in range(3):
            starts = [i for i in range(len(chords)) if i == 0 or voices[i][v] != voices[i - 1][v]]
            for i, j in zip(starts, starts[1:] + [len(chords)]):
                tone = bowed(self.rng, voices[i][v], (j - i) * 10 * self.eighth, level[i:j].mean(), 0.7, 0.9)
                self.put("strings", tone, (bar + i) * 10 - 0.6)
        if low:
            for i, c in enumerate(chords):
                self.put("bass", self.low.note(midi(CHORDS[c][0], tr), 0.8), (bar + i) * 10, level[i])
                self.put("bass", self.low.note(midi(CHORDS[c][0], tr) + 12, 0.5), (bar + i) * 10 + 5, level[i])
    def ostinato(self, chords, bar, vel, tr=0, octave=0, density=1.0, pan=-0.35):
        order = (0, 1, 2, 3, 1, 0, 2, 1, 3, 2)
        for i, c in enumerate(chords):
            tones = [midi(d, tr) + 12 * octave for d in CHORDS[c][1]]
            tones.append(tones[0] + 12)
            for e, k in enumerate(order):
                strong = e in (0, 3, 5, 8)
                if strong or self.rng.random() < density:
                    v = vel * (1 if strong else 0.68) * self.rng.uniform(0.9, 1.08)
                    self.put("pluck", self.lute.note(tones[k], v), (bar + i) * 10 + e, 0.62, pan)
    def drums(self, bar, bars, vel, busy=1.0, shaker=0.0):
        for b in range(bars):
            at = (bar + b) * 10
            hits = [(0, "dum", 1), (3, "tek", 0.6), (5, "dum", 0.78), (8, "tek", 0.7)]
            hits += [(e, "ka", 0.3) for e in (2, 4, 7, 9) if self.rng.random() < busy * 0.7]
            if b % 4 == 3:
                hits += [(8.5, "ka", 0.4), (9, "tek", 0.55), (9.5, "tek", 0.65)] if busy > 0.4 else []
            elif b % 2 == 1 and busy > 0.6:
                hits.append((6.5, "dum", 0.45))
            for e, kind, v in hits:
                v *= vel * self.rng.uniform(0.88, 1.08)
                self.put("drums", drum(self.rng, kind, v), at + e, 1, {"dum": 0, "tek": 0.22}.get(kind, -0.25))
            for e in range(10) if shaker else ():
                v = shaker * (1 if e in (0, 3, 5, 8) else 0.55) * self.rng.uniform(0.85, 1.1)
                self.put("drums", drum(self.rng, "shk", v), at + e, 1, 0.45)
    def chimes(self, events, gain=1.0):
        for i, (at, deg, v) in enumerate(events):
            self.put("chime", chime(self.rng, midi(deg, self.key), v), at, gain, (-0.55, 0.5, -0.15, 0.3)[i % 4])
    def mix(self, balance, sends, t60, wet, rms_db, echo=None):
        """Balance buses by level, add echo and convolution reverb, then master the loop."""
        dry, send = np.zeros((2, self.n)), np.zeros((2, self.n))
        for name, sig in self.bus.items():
            sig = freq_filter(sig, BUS_EQ[name])
            sig *= 10 ** (balance[name] / 20) / np.sqrt(np.mean(sig ** 2))
            if echo and name in echo[0]:
                delay, fb = echo[1] * self.eighth, 0.38
                rep = freq_filter(sig[::-1], lambda f: 0.34 * lowpass(f, 2600, 1) * np.exp(-1j * TAU * f * delay)
                                  / (1 - fb * lowpass(f, 2600, 1) * np.exp(-1j * TAU * f * delay)))
                sig = sig + rep
            dry += sig
            send += sig * sends.get(name, 0.5)
        ir = np.zeros((2, self.n))
        tail = reverb_ir(self.rng, t60, min(t60 * 1.4, 6.0), 0.7)
        ir[:, : tail.shape[1]] = tail
        rev = np.fft.irfft(np.fft.rfft(send) * np.fft.rfft(ir), self.n)
        return master(dry + wet * rev, rms_db)

def master(x, rms_db, peak_db=-1.5):
    """Circular DC/rumble removal, target RMS, soft-knee peak control, peak ceiling."""
    clean = lambda f: highpass(f, 28, 3)
    x = freq_filter(x, clean)
    x *= 10 ** (rms_db / 20) / np.sqrt(np.mean(x ** 2))
    knee, top = 0.55, 10 ** (peak_db / 20)
    a = np.abs(x)
    x = np.where(a > knee, np.sign(x) * (knee + (top - knee) * np.tanh((a - knee) / (top - knee))), x)
    x = freq_filter(x, clean)
    x -= x.mean(axis=1, keepdims=True)
    return x * min(1.0, top / np.abs(x).max())
# ----------------------------------------------------------------- the pieces
def day():
    """32 bars at eighth = 200: intro, theme on lute, theme on flute, development, coda."""
    p = Piece(32, 0.3, 1)
    p.ostinato(["D", "D7", "Gm/D", "D"], 0, 0.5, density=0.75)
    p.ostinato(H_THEME, 4, 0.42, density=0.5)
    p.ostinato(H_THEME + H_DEV, 12, 0.52, density=0.85)
    p.ostinato(["Gm", "C", "Gm6", "D"], 28, 0.42, density=0.55)
    p.pluck_line(flatten(THEME, 4, vel=0.85), 0.12, 1.15, 0.35)
    p.flute(flatten(THEME, 12, octave=1, vel=0.8))
    p.bow_line(flatten(COUNTER, 12, vel=0.75))
    p.pluck_line(flatten(DEVELOP[:2], 20, vel=0.9) + flatten(DEVELOP[4:6], 24, vel=0.95), 0.12, 1.1, 0.2)
    p.flute(flatten(DEVELOP[2:4], 22, vel=0.9) + flatten(DEVELOP[6:], 26, vel=0.95))
    p.bow_line(flatten(DEV_COUNTER, 20, vel=0.9))
    p.pluck_line(flatten(THEME[4:], 28, vel=0.7), 0.12, 1.1, 0.4)
    p.pad(["D", "D7", "Gm/D", "D"] + H_THEME + H_THEME + H_DEV + ["Gm", "C", "Gm6", "D"], 0,
          [.45] * 4 + [.5] * 8 + [.7] * 8 + [.8, .85, .95, 1, .9, .95, 1, .85] + [.7, .6, .5, .45])
    for part in ((4, 8, 0.55, 0.4), (12, 8, 0.75, 0.8, 0.3), (20, 8, 0.95, 1.0, 0.45), (28, 2, 0.5, 0.3)):
        p.drums(*part)
    p.chimes([(0, 7, .8), (15, 7, .5), (30, 4, .6), (120, 7, .6), (195, 9, .5), (200, 11, .7), (280, 7, .7), (315, 4, .5)])
    return p.mix({"pluck": 0, "bass": -5, "strings": -8, "solo": -8, "flute": -5, "chime": -15, "drums": -5},
                 {"pluck": .45, "bass": .15, "strings": .7, "solo": .6, "flute": .7, "chime": .9, "drums": .3}, 1.9, 0.5, -19)

def night():
    """24 bars at eighth = 150: the same theme heard from G minor, slow, with echoing lute."""
    p = Piece(24, 0.4, 2)
    p.flute(flatten(THEME[:4], 0, vel=0.62) + flatten(THEME[4:], 4, vel=0.68))
    head = [cell for bar in THEME[:2] for cell in bar]               # theme head at half speed
    p.chimes([(80 + 2 * sum(s for _, s in head[:i]), d + 7, 0.75) for i, (d, _) in enumerate(head)])
    p.bow_line(flatten(NIGHT_LINE, 8, vel=0.8))
    p.pluck_line(flatten(THEME[4:], 16, octave=-1, vel=0.7), -0.2, 1.2)
    p.flute([(s + 5, d, m, v) for s, d, m, v in flatten(THEME[4:5], 16, vel=0.5)])   # canon at five eighths
    p.flute(flatten(THEME[6:], 20, vel=0.55))
    p.ostinato(H_NIGHT + H_NIGHT2 + H_NIGHT[4:] + ["Gm", "C/E", "Am6", "D7"], 0, 0.4, density=0.22, pan=0.35)
    p.pad(H_NIGHT + H_NIGHT2 + H_NIGHT[4:] + ["Gm", "C/E", "Am6", "D7"], 0,
          [.5, .55, .65, .6, .7, .75, .65, .55, .7, .8, .9, .95, 1, .95, .85, .7, .7, .7, .6, .55, .5, .5, .45, .45])
    for b in range(8, 18):
        p.put("drums", drum(p.rng, "dum", 0.42), b * 10)
        p.put("drums", drum(p.rng, "ka", 0.2), b * 10 + 5, 1, -0.3)
    p.chimes([(8, 7, .5), (35, 7, .5), (78, 7, .45), (168, 7, .5), (195, 7, .6), (218, 4, .5), (228, 8, .4)])
    return p.mix({"pluck": -3, "bass": -7, "strings": -6, "solo": -7, "flute": -2, "chime": -10, "drums": -12},
                 {"pluck": .7, "bass": .2, "strings": .8, "solo": .8, "flute": .9, "chime": 1, "drums": .6}, 3.2, 0.7, -22,
                 (("pluck", "chime"), 3))

def flight():
    """32 bars at eighth = 300: theme in E, development, then the full theme lifted to G."""
    p = Piece(32, 0.2, 3)
    p.key = 2
    vamp = ["D", "Gm/D", "D7", "D"]
    p.ostinato(vamp + H_THEME + H_DEV, 0, 0.7, 2)
    p.ostinato(H_THEME, 20, 0.75, 5)
    p.ostinato(["Gm", "C", "Am6", "D7"], 28, 0.6, 2)
    p.pluck_line(flatten(THEME, 4, 2, vel=0.95), 0.15, 1.2)
    p.flute(flatten(THEME[4:], 8, 2, 1, 0.7))
    p.bow_line(flatten(DEVELOP, 12, 2, 0, 0.9), 1.1)
    p.pluck_line(flatten(DEV_COUNTER, 12, 2, vel=0.75), 0.3)
    p.bow_line(flatten(THEME, 20, 5, 0, 1.0), 1.2)
    p.flute(flatten(THEME, 20, 5, 1, 0.9))
    p.bow_line(flatten(COUNTER, 20, 5, 0, 0.8), 0.8)
    p.pad(vamp + H_THEME + H_DEV, 0, [.5] * 4 + [.6] * 8 + [.75, .8, .85, .85, .85, .9, .95, 1], 2)
    p.pad(H_THEME, 20, 1.0, 5)
    p.pad(["Gm", "C", "Am6", "D7"], 28, [.8, .7, .6, .5], 2)
    for part in ((0, 4, .6, .5, .3), (4, 8, .75, .8, .4), (12, 8, .85, .9, .45), (20, 8, 1, 1, .6), (28, 4, .7, .8, .35)):
        p.drums(*part)
    p.chimes([(0, 7, .7), (120, 8, .7), (200, 10, .9), (240, 12, .7), (280, 10, .7)])
    return p.mix({"pluck": -1, "bass": -5, "strings": -7, "solo": -5, "flute": -6, "chime": -16, "drums": -2},
                 {"pluck": .35, "bass": .1, "strings": .6, "solo": .55, "flute": .6, "chime": .9, "drums": .25}, 1.6, 0.45, -17)
# -------------------------------------------------------------- sound effects
def wind():
    """20 s: four noise bands breathing on whole-cycle gust curves."""
    rng, n = np.random.default_rng((SEED, 4)), 20 * SR
    ph = np.arange(n) / n * TAU
    out = np.zeros((2, n))
    for fc, width, gain, depth in ((130, .7, 1, .35), (320, .5, .8, .6), (760, .35, .38, .85), (1700, .85, .1, .9)):
        noise = rng.standard_normal((3, n))
        band = freq_filter(noise[:2] * 0.8 + noise[2] * 0.6, lambda f: bump(f, fc, width, 60) / 1000)
        gust = sum(np.sin(k * ph + rng.uniform(0, TAU)) / k ** 0.5 for k in (1, 2, 3, 5, 8))
        out += gain * band / band.std() * np.exp(depth * gust * 0.6)
    return master(out, -24, -3)

def wingbeat():
    """4 s, five strokes: air pushed by cloth (swept noise) over a soft spar flex."""
    rng, n = np.random.default_rng((SEED, 5)), 4 * SR
    x = np.arange(n) / n * 5 % 1.0
    out = np.zeros((2, n))
    for centre, width, level, lo, hi in ((.24, .11, 1, 190, 620), (.70, .13, .42, 260, 420)):
        env = np.exp(-0.5 * ((x - centre) / width) ** 2)
        carrier = np.cumsum(lo + (hi - lo) * env) / SR
        carrier *= round(carrier[-1]) / carrier[-1]                  # whole cycles per loop
        air = freq_filter(rng.standard_normal((2, n)), lambda f: lowpass(f, 210, 2)) * 9
        out += level * env * (air[0] * np.sin(TAU * carrier) + np.array([[.22], [-.22]]) * air[1] * np.cos(TAU * carrier))
        cloth = freq_filter(rng.standard_normal(n), lambda f: highpass(f, 900) * lowpass(f, 3200))
        out += level * 0.16 * env ** 2 * cloth
    for k in range(5):
        t = ((np.arange(n) / SR - (k + 0.13) * 0.8) % 4.0)
        flex = sum(a * np.sin(TAU * f * t) * np.exp(-t / d) for f, a, d in ((74, .5, .09), (163, .22, .06), (391, .07, .03)))
        out += flex * np.clip(t / 0.012, 0, 1) * rng.uniform(0.85, 1.1)
    return master(out, -22, -3)

def door():
    """1.2 s: wooden latch, dry hinge, timber settling against its stop."""
    rng, n = np.random.default_rng((SEED, 6)), int(1.2 * SR)
    t = np.arange(n) / SR
    def knock(at, modes, level):
        s = np.maximum(t - at, 0)
        tone = sum(a * np.sin(TAU * f * s) * np.exp(-s / d) for f, a, d in modes)
        return level * (tone + 0.5 * rng.standard_normal(n) * np.exp(-s / 0.003)) * (t >= at) * np.clip(s / 0.0006, 0, 1)
    y = knock(0.015, ((640, .6, .018), (1430, .4, .012), (2870, .2, .007)), .55)
    y += knock(0.085, ((410, .7, .028), (985, .4, .016), (2210, .2, .008)), .7)
    swing = np.clip((t - .14) / .1, 0, 1) * np.clip((.8 - t) / .2, 0, 1)
    rate = 46 + 34 * np.sin(np.pi * np.clip((t - .14) / .66, 0, 1)) + 5 * smooth(rng.standard_normal(n), .02) * 30
    ticks = np.diff(np.floor(np.cumsum(rate) / SR), prepend=0) * rng.uniform(.5, 1, n)
    y += freq_filter(ticks, lambda f: bump(f, 520, .16, 30) + .6 * bump(f, 1240, .12, 30)) * swing * .11
    y += freq_filter(rng.standard_normal(n), lambda f: highpass(f, 180) * lowpass(f, 900)) * swing * .2
    y += knock(0.80, ((88, 1, .085), (187, .55, .05), (342, .35, .03)), .6)
    ir = reverb_ir(rng, 0.45, 0.6, 0.6)
    pad = np.concatenate([y, np.zeros(ir.shape[1])])
    wet = np.fft.irfft(np.fft.rfft(pad) * np.fft.rfft(ir, len(pad)), len(pad))[:, :n]
    out = master(np.stack([y, y]) + 0.3 * wet, -20, -3)
    edge = np.clip(t / 0.002, 0, 1) * np.clip((t[-1] - t) / 0.15, 0, 1)
    return out * edge - edge * ((out * edge).mean(axis=1, keepdims=True) / edge.mean())

def save(name, x):
    rng = np.random.default_rng((SEED, 99))
    pcm = np.clip(np.round(x * 32767 + rng.random(x.shape) - rng.random(x.shape)), -32767, 32767).astype("<i2")
    with wave.open(os.path.join(OUT, name + ".wav"), "wb") as w:
        w.setparams((2, 2, SR, 0, "NONE", ""))
        w.writeframes(pcm.T.tobytes())
    y = pcm / 32768
    db = lambda v: 20 * np.log10(max(v, 1e-9))
    seam = np.abs(y[:, 0] - y[:, -1]).max() / np.percentile(np.abs(np.diff(y)), 99)
    print(f"{name:11s} {y.shape[1] / SR:6.2f} s  peak {db(np.abs(y).max()):6.2f} dBFS  rms {db(np.sqrt(np.mean(y ** 2))):6.2f} dBFS"
          f"  dc {np.abs(y.mean(axis=1)).max():.1e}  L/R corr {np.corrcoef(y)[0, 1]:.2f}  seam step / p99 step {seam:.2f}")

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    print("theme:", " | ".join(" ".join(f"{note_name(midi(d)) if d is not None else 'rest'}:{n}" for d, n in b) for b in THEME))
    for name, make in (("S_Day", day), ("S_Night", night), ("S_Flight", flight), ("S_Wind", wind),
                       ("S_Wingbeat", wingbeat), ("S_Door", door)):
        start = time.time()
        save(name, make())
        print(f"{'':11s} rendered in {time.time() - start:.1f} s")

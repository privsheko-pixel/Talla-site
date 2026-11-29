"""Original background music for Talla invitations.

Everything here is synthesized from scratch (additive synthesis, noise
percussion, convolution reverb), so the tracks are free of any rights.

    python3 make.py <out_dir> [track ...]

Tracks: romance, sharqi, zaffa, dream
"""
import sys, os, subprocess, math
import numpy as np
from scipy import signal

SR = 44100
RNG = np.random.default_rng(7)


def mtof(m):
    return 440.0 * 2 ** ((m - 69) / 12.0)


NOTE = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}


def n(name):
    """'F#5', 'Bb4', 'E~5' (quarter-flat, maqam), 'C6' -> midi (float)."""
    base = NOTE[name[0]]
    i = 1
    while i < len(name) and name[i] in '#b~':
        base += {'#': 1, 'b': -1, '~': -0.5}[name[i]]
        i += 1
    octv = int(name[i:])
    return base + 12 * (octv + 1)


class Bus:
    def __init__(self, seconds):
        self.buf = np.zeros((2, int(seconds * SR) + SR * 4))

    def add(self, x, t, pan=0.0, gain=1.0):
        i = int(round(t * SR))
        if i < 0:
            x = x[-i:]
            i = 0
        j = min(i + len(x), self.buf.shape[1])
        x = x[: j - i] * gain
        l = math.cos((pan + 1) * math.pi / 4)
        r = math.sin((pan + 1) * math.pi / 4)
        self.buf[0, i:j] += x * l
        self.buf[1, i:j] += x * r


def fade(x, a=0.004, r=0.02):
    na, nr = int(a * SR), int(r * SR)
    if na:
        x[:na] *= np.linspace(0, 1, na)
    if nr and nr < len(x):
        x[-nr:] *= np.linspace(1, 0, nr)
    return x


# ---------------------------------------------------------------- instruments
def piano(m, dur, vel=0.7):
    f0 = mtof(m)
    tail = 2.6 if m < 60 else 1.8
    L = dur + tail
    t = np.arange(int(L * SR)) / SR
    tau1 = float(np.clip(6.5 * (261.6 / f0) ** 0.55, 0.9, 10))
    B = 0.00035 * (f0 / 261.6) ** 0.4
    out = np.zeros_like(t)
    bright = 0.55 + 0.45 * vel
    for k in range(1, 30):
        fk = k * f0 * math.sqrt(1 + B * k * k)
        if fk > 9000:
            break
        a = (1 / k ** 1.15) * math.exp(-(k - 1) * (1.15 - bright) * 0.55)
        tk = tau1 / (1 + 0.45 * (k - 1))
        env = 0.72 * np.exp(-t / (tk * 0.22)) + 0.28 * np.exp(-t / tk)
        ph = RNG.uniform(0, 2 * np.pi)
        det = 1 + RNG.uniform(-0.6, 0.6) / 1731  # ~ +-0.6 cent between unison strings
        out += a * env * (np.sin(2 * np.pi * fk * t + ph) + 0.8 * np.sin(2 * np.pi * fk * det * t + ph * 1.3))
    # hammer
    hn = int(0.018 * SR)
    ham = RNG.standard_normal(hn) * np.exp(-np.arange(hn) / (0.004 * SR))
    ham = signal.lfilter(*signal.butter(2, min(0.99, f0 * 6 / (SR / 2)), 'low'), ham)
    out[:hn] += ham * 0.05
    # damper
    rel = t > dur
    out[rel] *= np.exp(-(t[rel] - dur) / 0.22)
    out *= vel * 0.11
    return fade(out, 0.002, 0.05)


def musicbox(m, dur, vel=0.7):
    f0 = mtof(m)
    L = max(dur, 2.4)
    t = np.arange(int(L * SR)) / SR
    modes = [(1.0, 1.0, 2.2), (2.0, 0.08, 0.9), (6.27, 0.22, 0.38), (17.55, 0.05, 0.09)]
    out = np.zeros_like(t)
    for ratio, amp, dec in modes:
        fk = f0 * ratio
        if fk > 16000:
            continue
        out += amp * np.exp(-t / dec) * np.sin(2 * np.pi * fk * t + RNG.uniform(0, 6.28))
    out *= vel * 0.16
    return fade(out, 0.001, 0.08)


def plucked(m, dur, vel=0.7, pos=0.13, tau0=1.5, bright=1.25, course=True):
    """Oud / qanun style plucked string (additive, near-harmonic)."""
    f0 = mtof(m)
    L = dur + 0.6
    t = np.arange(int(L * SR)) / SR
    out = np.zeros_like(t)
    for k in range(1, 34):
        fk = k * f0 * (1 + 0.00008 * k * k)
        if fk > 10000:
            break
        a = abs(math.sin(k * math.pi * pos)) / k ** bright
        tk = tau0 / (1 + 0.55 * (k - 1))
        env = np.exp(-t / tk)
        ph = RNG.uniform(0, 6.28)
        s = np.sin(2 * np.pi * fk * t + ph)
        if course:
            s += 0.85 * np.sin(2 * np.pi * fk * (1 + 1.6 / 1731) * t + ph + 0.7)
        out += a * env * s
    pn = int(0.006 * SR)
    out[:pn] += RNG.standard_normal(pn) * np.exp(-np.arange(pn) / (0.0015 * SR)) * 0.08
    rel = t > dur
    out[rel] *= np.exp(-(t[rel] - dur) / 0.09)
    out *= vel * 0.12
    return fade(out, 0.001, 0.04)


def oud(m, dur, vel=0.7):
    x = plucked(m, dur, vel, pos=0.14, tau0=1.25, bright=1.2)
    # wooden body: two gentle resonances and a little low-mid warmth
    for f, q, g in ((210, 2.2, 0.55), (480, 3.0, 0.35)):
        b, a = signal.iirpeak(f, q, fs=SR)
        x = x + g * signal.lfilter(b, a, x)
    return x * 0.8


def qanun(m, dur, vel=0.7):
    return plucked(m, dur, vel, pos=0.09, tau0=2.2, bright=1.05, course=True) * 0.75


def oud_trem(m, dur, vel=0.7, rate=11.0):
    """Rishe tremolo for long oud notes."""
    seg = 1.0 / rate
    k = max(1, int(dur / seg))
    total = np.zeros(int((dur + 0.8) * SR))
    for i in range(k):
        v = vel * (0.95 if i == 0 else 0.55 + 0.1 * (i % 2))
        x = oud(m, seg * 1.3, v)
        s = int(i * seg * SR)
        e = min(len(total), s + len(x))
        total[s:e] += x[: e - s]
    return total


def pad(m, dur, vel=0.5):
    """Soft string ensemble."""
    f0 = mtof(m)
    att, rel = 0.9, 1.4
    L = dur + rel
    t = np.arange(int(L * SR)) / SR
    out = np.zeros_like(t)
    vib = 1 + (7 / 1731) * np.sin(2 * np.pi * 5.1 * t + RNG.uniform(0, 6)) * np.clip(t / 0.8, 0, 1)
    for det in (-6, 0, 5.5):
        ph = 2 * np.pi * np.cumsum(f0 * (1 + det / 1731) * vib) / SR
        for k in range(1, 18):
            if k * f0 > 5000:
                break
            roll = 1 / (1 + (k * f0 / 1800) ** 2)
            out += (1 / k) * roll * np.sin(k * ph + RNG.uniform(0, 6))
    env = np.clip(t / att, 0, 1) ** 1.6
    r = t > dur
    env[r] *= np.exp(-(t[r] - dur) / (rel / 3))
    return out * env * vel * 0.03


def org(seq, bpm, vel=0.6):
    """Egyptian keyboard 'org' lead with glides and delayed vibrato.
    seq: list of (beat, beats, midi) ; returns mono buffer from beat 0."""
    spb = 60 / bpm
    end = max(b + d for b, d, _ in seq) * spb + 0.6
    N = int(end * SR)
    f = np.zeros(N)
    gate = np.zeros(N)
    prev = None
    onsets = np.zeros(N)
    for b, d, m in seq:
        s, e = int(b * spb * SR), int((b + d) * spb * SR)
        target = mtof(m)
        seg = np.full(e - s, target)
        if prev is not None and abs(prev[1] - s) < 50:
            g = min(int(0.035 * SR), e - s)
            seg[:g] = np.geomspace(prev[0], target, g)
        f[s:e] = seg
        gate[s:max(s, e - int(0.03 * SR))] = 1
        onsets[s:e] = np.arange(e - s) / SR
        prev = (target, e)
    f[f == 0] = 440
    vib = 1 + (13 / 1731) * np.sin(2 * np.pi * 6.2 * np.arange(N) / SR) * np.clip((onsets - 0.14) / 0.2, 0, 1)
    ph = 2 * np.pi * np.cumsum(f * vib) / SR
    ph2 = 2 * np.pi * np.cumsum(f * vib * (1 + 4 / 1731)) / SR
    out = np.zeros(N)
    for k in range(1, 26):
        if k * 900 > 14000:
            break
        a = (1 / k) * (1.0 if k % 2 else 0.55)
        roll = 1 / (1 + (k * f / 3200) ** 2)
        out += a * roll * (np.sin(k * ph) + 0.6 * np.sin(k * ph2))
    env = signal.lfilter([1 - 0.995], [1, -0.995], gate)
    return out * env * vel * 0.05


# ---------------------------------------------------------------- percussion
def _noise(sec):
    return RNG.standard_normal(int(sec * SR))


def dum(vel=0.8, f1=170, f2=95, dec=0.28):
    t = np.arange(int(0.6 * SR)) / SR
    f = f2 + (f1 - f2) * np.exp(-t / 0.035)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / dec)
    x += 0.4 * np.sin(2 * np.pi * np.cumsum(f * 2.3) / SR) * np.exp(-t / (dec * 0.4))
    nz = _noise(0.6) * np.exp(-t / 0.012)
    nz = signal.lfilter(*signal.butter(2, 900 / (SR / 2), 'low'), nz)
    return fade((x + nz * 0.5) * vel * 0.5, 0.001, 0.05)


def tek(vel=0.8, ring=1450):
    t = np.arange(int(0.25 * SR)) / SR
    nz = signal.lfilter(*signal.butter(2, [1800 / (SR / 2), 9000 / (SR / 2)], 'band'), _noise(0.25)) * np.exp(-t / 0.018)
    r = np.sin(2 * np.pi * ring * t) * np.exp(-t / 0.035) + 0.5 * np.sin(2 * np.pi * ring * 2.18 * t) * np.exp(-t / 0.02)
    return fade((nz * 1.4 + r * 0.35) * vel * 0.32, 0.0005, 0.03)


def riq(vel=0.6):
    t = np.arange(int(0.3 * SR)) / SR
    x = np.zeros_like(t)
    for f in (4700, 5900, 7300, 8600, 10100):
        x += np.sin(2 * np.pi * f * RNG.uniform(0.98, 1.02) * t + RNG.uniform(0, 6)) * np.exp(-t / RNG.uniform(0.05, 0.11))
    nz = signal.lfilter(*signal.butter(2, 6000 / (SR / 2), 'high'), _noise(0.3)) * np.exp(-t / 0.04)
    return fade((x * 0.12 + nz * 0.5) * vel * 0.22, 0.0008, 0.05)


def clap(vel=0.7):
    t = np.arange(int(0.25 * SR)) / SR
    x = np.zeros_like(t)
    for off in (0, 0.009, 0.019):
        i = int(off * SR)
        tt = t[: len(t) - i]
        x[i:] += _noise(len(tt) / SR)[: len(tt)] * np.exp(-tt / (0.009 if off < 0.019 else 0.07))
    x = signal.lfilter(*signal.butter(2, [900 / (SR / 2), 3200 / (SR / 2)], 'band'), x)
    return fade(x * vel * 0.55, 0.0005, 0.04)


def tabl(vel=0.9):
    return dum(vel, f1=120, f2=58, dec=0.42) * 1.25


def stick(vel=0.6):
    t = np.arange(int(0.12 * SR)) / SR
    x = signal.lfilter(*signal.butter(2, 2500 / (SR / 2), 'high'), _noise(0.12)) * np.exp(-t / 0.008)
    x += np.sin(2 * np.pi * 2100 * t) * np.exp(-t / 0.02) * 0.4
    return fade(x * vel * 0.35, 0.0003, 0.02)


# ---------------------------------------------------------------- mixing
def reverb(bus, seconds=2.4, wet=0.28, damp=3500):
    L = int(seconds * SR)
    t = np.arange(L) / SR
    out = np.zeros_like(bus)
    for ch in range(2):
        ir = RNG.standard_normal(L) * np.exp(-t * 6.9 / seconds)
        # darker as it decays
        hi = signal.lfilter(*signal.butter(1, damp / (SR / 2), 'low'), ir)
        mix = np.exp(-t * 3 / seconds)
        ir = ir * mix + hi * (1 - mix)
        for d, g in ((0.011, 0.5), (0.019, 0.35), (0.027, 0.25)):
            i = int((d + 0.003 * ch) * SR)
            ir[i] += g * 8
        ir /= np.sqrt(np.sum(ir ** 2))
        out[ch] = signal.fftconvolve(bus[ch], ir)[: bus.shape[1]]
    return bus * (1 - wet * 0.5) + out * wet


def master(buf, fade_out=3.0):
    b, a = signal.butter(2, 35 / (SR / 2), 'high')
    buf = signal.lfilter(b, a, buf, axis=1)
    # trim silence at end
    env = np.max(np.abs(buf), axis=0)
    last = np.nonzero(env > 1e-4)[0]
    end = (last[-1] if len(last) else buf.shape[1]) + int(0.2 * SR)
    buf = buf[:, :end]
    nf = int(fade_out * SR)
    buf[:, -nf:] *= np.linspace(1, 0, nf) ** 1.5
    # loudness to about -15 dB RMS, then soft limit
    rms = np.sqrt(np.mean(buf ** 2))
    buf *= (10 ** (-19 / 20)) / max(rms, 1e-9)
    buf = np.tanh(buf * 0.9) / np.tanh(0.9)
    peak = np.max(np.abs(buf))
    if peak > 0.93:
        buf *= 0.93 / peak
    return buf


def norm(x, level=1.0):
    r = np.sqrt(np.mean(x ** 2))
    return x * (level / max(r, 1e-9))


def write_mp3(buf, path):
    raw = (np.clip(buf.T, -1, 1) * 32767).astype('<i2').tobytes()
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 's16le', '-ar', str(SR), '-ac', '2', '-i', '-',
           '-codec:a', 'libmp3lame', '-b:a', '112k', path]
    subprocess.run(cmd, input=raw, check=True)


# ---------------------------------------------------------------- tracks
def chord_notes(root, kind):
    return [root + i for i in {'maj': (0, 4, 7), 'min': (0, 3, 7), 'm7': (0, 3, 7, 10), 'sus': (0, 5, 7)}[kind]]


def romance():
    bpm = 70
    spb = 60 / bpm
    D, A, Bm, G, Fs, Em = n('D3'), n('A2'), n('B2'), n('G2'), n('F#2'), n('E3')
    prog_a = [(D, 'maj', D), (A, 'maj', n('C#3')), (Bm, 'min', Bm), (G, 'maj', G), (D, 'maj', Fs), (G, 'maj', G), (Em, 'm7', Em), (A, 'maj', A)]
    prog_b = [(G, 'maj', G), (A, 'maj', A), (Fs, 'min', Fs), (Bm, 'min', Bm), (G, 'maj', G), (A, 'maj', A), (D, 'maj', D), (D, 'maj', D)]
    intro = [(D, 'maj', D), (G, 'maj', G), (D, 'maj', D), (A, 'maj', A)]
    bars = intro + prog_a + prog_b + prog_a + [(D, 'maj', D), (D, 'maj', D)]
    total = len(bars) * 4 * spb
    bus, pads = Bus(total), Bus(total)
    # left hand arpeggios
    for bi, (root, kind, bass) in enumerate(bars):
        t0 = bi * 4 * spb
        tones = chord_notes(root, kind)
        third = tones[1]
        pattern = [bass, root + 7, root + 12, third + 12, root + 19 if bi % 2 else root + 12, third + 12, root + 12, root + 7]
        last = bi == len(bars) - 1
        if last:
            pattern = [bass, root + 7, root + 12, third + 12]
        for i, m in enumerate(pattern):
            dur = (8 - i) * 0.5 * spb if last else 2.5 * spb
            v = 0.55 if i == 0 else 0.38 + 0.05 * (i % 3 == 0)
            bus.add(piano(m, dur, v), t0 + i * 0.5 * spb * (1.6 if last else 1), pan=-0.25)
        if 12 <= bi < len(bars) - 2:
            for k, m in enumerate(tones[:3]):
                pads.add(pad(m + 12, 4 * spb * 0.98, 0.5), t0, pan=(-0.5, 0.1, 0.5)[k])
    # melody
    A_mel = [('F#5', 1.5), ('E5', .5), ('D5', 1), ('E5', 1), ('C#5', 2), ('A4', 1), ('B4', .5), ('C#5', .5),
             ('D5', 1.5), ('C#5', .5), ('B4', 1), ('F#5', 1), ('G5', 2), ('F#5', 1), ('E5', 1),
             ('F#5', 1.5), ('A5', .5), ('A5', 1), ('F#5', 1), ('G5', 1), ('F#5', .5), ('E5', .5), ('D5', 1), ('B4', 1),
             ('E5', 1.5), ('F#5', .5), ('G5', 1), ('B5', 1), ('A5', 3), (None, 1)]
    B_mel = [('B5', 1.5), ('A5', .5), ('G5', 1), ('D5', 1), ('E5', 1.5), ('F#5', .5), ('G5', 1), ('A5', 1),
             ('A5', 1.5), ('C#6', .5), ('A5', 1), ('F#5', 1), ('F#5', 1.5), ('E5', .5), ('D5', 1), ('B4', 1),
             ('D5', 1), ('E5', 1), ('G5', 1), ('B5', 1), ('A5', 1.5), ('G5', .5), ('F#5', 1), ('E5', 1),
             ('F#5', 1), ('A5', 1), ('D6', 2), ('E5', 1), ('F#5', 1), ('D5', 2)]

    def play(mel, start_bar, vel=0.62, harm=False):
        b = start_bar * 4
        for name, d in mel:
            if name:
                m = n(name)
                bus.add(piano(m, d * spb * 0.95, vel + 0.06 * (d >= 1.5)), b * spb, pan=0.18)
                if harm:
                    # diatonic third below in D major
                    scale = [n(x) for x in ('D4', 'E4', 'F#4', 'G4', 'A4', 'B4', 'C#5', 'D5', 'E5', 'F#5', 'G5', 'A5', 'B5', 'C#6', 'D6')]
                    lower = [s for s in scale if s < m]
                    if len(lower) >= 2:
                        bus.add(piano(lower[-2], d * spb * 0.95, vel * 0.6), b * spb + 0.012, pan=0.3)
            b += d
    play(A_mel, 4)
    play(B_mel, 12, 0.66)
    play(A_mel, 20, 0.6, harm=True)
    mix = norm(bus.buf, 1.0) + norm(pads.buf, 0.32)
    return master(reverb(mix, 2.8, 0.34, 3000), 4.0)


def sharqi():
    bpm = 92
    spb = 60 / bpm
    bus, perc = Bus(100), Bus(100)
    phrase1 = [('D4', 1), ('Eb4', .5), ('F#4', .5), ('G4', 1), ('A4', 1),
               ('Bb4', 1), ('A4', .5), ('G4', .5), ('A4', 2),
               ('G4', .5), ('A4', .5), ('Bb4', .5), ('C5', .5), ('D5', 1), ('C5', .5), ('Bb4', .5),
               ('A4', 3), (None, 1),
               ('A4', .5), ('Bb4', .5), ('A4', .5), ('G4', .5), ('F#4', 1), ('G4', 1),
               ('A4', 1), ('G4', .5), ('F#4', .5), ('Eb4', 1), ('F#4', 1),
               ('G4', .5), ('F#4', .5), ('Eb4', .5), ('D4', .5), ('Eb4', 1), ('F#4', .5), ('Eb4', .5),
               ('D4', 3), (None, 1)]
    phrase2 = [('D5', 1), ('C5', .5), ('Bb4', .5), ('A4', 1), ('Bb4', 1),
               ('C5', 1), ('Bb4', .5), ('A4', .5), ('G4', 2),
               ('A4', .5), ('Bb4', .5), ('C5', .5), ('D5', .5), ('Eb5', 1), ('D5', 1),
               ('D5', 3), (None, 1)] + phrase1[18:]

    def play(mel, start_beat, inst='oud', vel=0.7, octave=0, pan=-0.2):
        b = start_beat
        for name, d in mel:
            if name:
                m = n(name) + 12 * octave
                if inst == 'oud':
                    x = oud_trem(m, d * spb, vel) if d >= 2 else oud(m, d * spb * 0.9, vel)
                else:
                    x = qanun(m, d * spb * 0.9, vel)
                bus.add(x, b * spb, pan=pan)
            b += d
    # free intro (taqsim feel)
    t = 0.0
    for name, d in [('D4', 1.5), ('Eb4', .75), ('F#4', .75), ('G4', 1), ('A4', 2.5), ('G4', .5), ('F#4', .5), ('Eb4', .5), ('D4', 3)]:
        x = oud_trem(n(name), d * spb, 0.62) if d >= 2 else oud(n(name), d * spb, 0.65)
        bus.add(x, t * spb, pan=-0.15)
        t += d
    start = 12
    bars = 32
    play(phrase1, start)
    play(phrase2, start + 32)
    play(phrase1, start + 64, 'oud', 0.62)
    play(phrase1, start + 64, 'qanun', 0.5, octave=1, pan=0.4)
    play(phrase2, start + 96, 'oud', 0.62)
    play(phrase2, start + 96, 'qanun', 0.5, octave=1, pan=0.4)
    # drone bass on bar starts
    for bar in range(bars + 1):
        b = start + bar * 4
        bus.add(oud(n('D2'), 1.8 * spb, 0.55), b * spb, pan=-0.05)
        bus.add(oud(n('A2'), 0.9 * spb, 0.4), (b + 2) * spb, pan=-0.05)
    # maqsum: D T - T D - T -
    for bar in range(bars):
        b = start + bar * 4
        if bar >= 1:
            perc.add(dum(0.7), b * spb, pan=0.05)
            perc.add(tek(0.45), (b + 0.5) * spb, pan=0.2)
            perc.add(tek(0.55), (b + 1.5) * spb, pan=0.2)
            perc.add(dum(0.6), (b + 2) * spb, pan=0.05)
            perc.add(tek(0.6), (b + 3) * spb, pan=0.2)
            if bar % 4 == 3:
                perc.add(tek(0.35), (b + 3.5) * spb, pan=0.25)
                perc.add(tek(0.4), (b + 3.75) * spb, pan=0.25)
        for k in range(8):
            if bar >= 2:
                perc.add(riq(0.35 if k % 2 else 0.22), (b + k * 0.5) * spb, pan=-0.45)
    mix = reverb(norm(bus.buf, 1.0), 2.2, 0.3, 3200) + reverb(norm(perc.buf, 0.45), 1.2, 0.18, 6000)
    return master(mix, 4.0)


def zaffa():
    bpm = 116
    spb = 60 / bpm
    bus, perc = Bus(90), Bus(90)
    mel = [('G5', .5), ('A5', .5), ('G5', .5), ('F5', .5), ('E~5', 1), ('D5', 1),
           ('E~5', .5), ('F5', .5), ('G5', 1), ('G5', 1), (None, 1),
           ('A5', .5), ('B~5', .5), ('C6', 1), ('B~5', .5), ('A5', .5), ('G5', 1),
           ('A5', .5), ('G5', .5), ('F5', .5), ('E~5', .5), ('F5', 2),
           ('E~5', .5), ('F5', .5), ('G5', .5), ('A5', .5), ('G5', 1), ('F5', .5), ('E~5', .5),
           ('D5', .5), ('E~5', .5), ('F5', 1), ('E~5', 1), ('D5', 1),
           ('C5', .5), ('D5', .5), ('E~5', .5), ('F5', .5), ('G5', .5), ('F5', .5), ('E~5', .5), ('D5', .5),
           ('C5', 3), (None, 1)]
    intro = 8
    seq = []
    b = intro
    for rep in range(4):
        for name, d in mel:
            if name:
                seq.append((b, d, n(name) - (12 if rep == 1 else 0)))
            b += d
    lead = org(seq, bpm, 0.7)
    bus.add(lead, 0, pan=0.05)
    # qanun doubling, second half
    for bb, d, m in seq:
        if bb >= intro + 64:
            bus.add(qanun(m - 12, d * spb * 0.8, 0.42), bb * spb, pan=0.45)
    bars = int((b + 4) / 4)
    for bar in range(bars):
        t = bar * 4
        if bar < 2:
            # build-up on the tabl
            for k in range(4 if bar == 0 else 8):
                perc.add(tabl(0.6 + 0.05 * k) if bar == 0 else tek(0.5 + 0.04 * k), (t + k * (1 if bar == 0 else 0.5)) * spb)
            continue
        # zaffa groove: D - T T D - T -  (+ tabl on 1 and 3, claps on 2 and 4)
        perc.add(tabl(0.85), t * spb, pan=0)
        perc.add(tabl(0.65), (t + 2) * spb, pan=0)
        perc.add(dum(0.6), t * spb, pan=0.1)
        perc.add(tek(0.5), (t + 1) * spb, pan=0.2)
        perc.add(tek(0.45), (t + 1.5) * spb, pan=0.2)
        perc.add(dum(0.55), (t + 2) * spb, pan=0.1)
        perc.add(tek(0.6), (t + 3) * spb, pan=0.2)
        perc.add(stick(0.4), (t + 3.5) * spb, pan=-0.2)
        perc.add(clap(0.55), (t + 1) * spb, pan=-0.35)
        perc.add(clap(0.6), (t + 3) * spb, pan=0.35)
        for k in range(8):
            perc.add(riq(0.3 if k % 2 else 0.2), (t + k * 0.5) * spb, pan=-0.5)
    mix = reverb(norm(bus.buf, 1.0), 1.8, 0.22, 4000) + reverb(norm(perc.buf, 0.62), 1.0, 0.14, 6000)
    return master(mix, 3.0)


def dream():
    bpm = 104
    spb = 60 / bpm
    bus, pads = Bus(80), Bus(80)
    mel = [('C6', 1), ('A5', 1), ('F5', 1), ('G5', 1), ('A5', 1), ('Bb5', 1), ('C6', 2), ('G5', 1), ('E5', 3),
           ('D6', 1), ('Bb5', 1), ('F5', 1), ('C6', 1), ('A5', 1), ('F5', 1), ('G5', 1), ('A5', 1), ('Bb5', 1), ('A5', 3),
           ('A5', 1), ('D6', 1), ('C6', 1), ('Bb5', 1), ('D6', 1), ('F6', 1), ('C6', 1.5), ('Bb5', .5), ('A5', 1), ('G5', 3),
           ('F5', 1), ('G5', 1), ('A5', 1), ('Bb5', 1), ('C6', 1), ('D6', 1), ('C6', 1), ('Bb5', 1), ('G5', 1), ('F5', 3)]
    chords = ['F', 'F', 'C', 'C', 'Bb', 'F', 'C', 'F', 'Dm', 'Bb', 'F', 'C', 'Bb', 'C', 'C', 'F']
    roots = {'F': (n('F3'), 'maj'), 'C': (n('C3'), 'maj'), 'Bb': (n('Bb2'), 'maj'), 'Dm': (n('D3'), 'min')}
    b = 0
    for rep in range(2):
        for name, d in mel:
            m = n(name) + (12 if rep == 1 and d < 3 else 0)
            bus.add(musicbox(m, d * spb, 0.7), b * spb, pan=0.15)
            b += d
    for rep in range(2):
        for i, c in enumerate(chords):
            t0 = (rep * 16 + i) * 3
            r, k = roots[c]
            bus.add(musicbox(r + 12, 1 * spb, 0.42), t0 * spb, pan=-0.3)
            tones = chord_notes(r + 12, k)
            bus.add(musicbox(tones[1] + 12, spb, 0.3), (t0 + 1) * spb, pan=-0.35)
            bus.add(musicbox(tones[2] + 12, spb, 0.3), (t0 + 2) * spb, pan=-0.35)
            for j, m in enumerate(tones):
                pads.add(pad(m + 12, 3 * spb * 0.98, 0.32), t0 * spb, pan=(-0.4, 0, 0.4)[j])
    final = (32 * 3) * spb
    for m in chord_notes(n('F4'), 'maj'):
        bus.add(musicbox(m + 12, 2.0, 0.5), final, pan=0)
    mix = norm(bus.buf, 1.0) + norm(pads.buf, 0.35)
    return master(reverb(mix, 3.0, 0.38, 5000), 3.5)


def bowed(seq, bpm, vel=0.6, kind='violin'):
    """Violin section or accordion lead with glides. seq: (beat, beats, midi)."""
    spb = 60 / bpm
    end = max(b + d for b, d, _ in seq) * spb + 1.2
    N = int(end * SR)
    f = np.full(N, 440.0)
    gate = np.zeros(N)
    on = np.zeros(N)
    prev = None
    for b, d, m in seq:
        s_, e_ = int(b * spb * SR), int((b + d) * spb * SR)
        target = mtof(m)
        seg = np.full(e_ - s_, target)
        if prev is not None and abs(prev[1] - s_) < 80:
            g = min(int((0.06 if kind == 'violin' else 0.02) * SR), e_ - s_)
            seg[:g] = np.geomspace(prev[0], target, g)
        f[s_:e_] = seg
        gate[s_:max(s_, e_ - int(0.02 * SR))] = 1
        on[s_:e_] = np.arange(e_ - s_) / SR
        prev = (target, e_)
    t = np.arange(N) / SR
    if kind == 'violin':
        vib = 1 + (22 / 1731) * np.sin(2 * np.pi * 5.6 * t) * np.clip((on - 0.18) / 0.3, 0, 1)
        dets = (-7, 0, 6, 11)
        prof = lambda k: 1 / k
        att = 0.9985
    else:  # accordion (musette: detuned reeds)
        vib = 1 + 0 * t
        dets = (-13, 0, 13)
        prof = lambda k: (1 / k ** 1.05) * (1.0 if k % 2 else 0.75)
        att = 0.993
    out = np.zeros(N)
    for det in dets:
        ph = 2 * np.pi * np.cumsum(f * vib * (1 + det / 1731)) / SR
        for k in range(1, 22):
            roll = 1 / (1 + (k * f / (3600 if kind == 'violin' else 4200)) ** 2)
            out += prof(k) * roll * np.sin(k * ph + RNG.uniform(0, 6.28))
    env = signal.lfilter([1 - att], [1, -att], gate)
    out = out * env
    if kind == 'violin':
        for fc, q, g in ((280, 1.5, 0.6), (1000, 2.0, 0.3), (2600, 2.5, 0.25)):
            b_, a_ = signal.iirpeak(fc, q, fs=SR)
            out = out + g * signal.lfilter(b_, a_, out)
    return out * vel * 0.02


def tarab():
    bpm = 76
    spb = 60 / bpm
    bus, perc, pads = Bus(120), Bus(120), Bus(120)
    A = [('A4', 1.5), ('Bb4', .5), ('A4', 1), ('G4', 1), ('F4', 1), ('G4', .5), ('A4', .5), ('D4', 2),
         ('D4', .5), ('E4', .5), ('F4', .5), ('G4', .5), ('A4', 1), ('C5', 1), ('Bb4', 3), (None, 1),
         ('Bb4', 1), ('A4', .5), ('G4', .5), ('F4', 1), ('E4', 1), ('F4', 1), ('E4', .5), ('D4', .5), ('C#4', 1), ('D4', 1),
         ('E4', 1), ('F4', .5), ('G4', .5), ('A4', 1), ('G4', .5), ('F4', .5), ('E4', 2), ('D4', 2)]
    B = [('D5', 1.5), ('C5', .5), ('Bb4', 1), ('A4', 1), ('G4', 1), ('A4', .5), ('Bb4', .5), ('A4', 2),
         ('A4', .5), ('Bb4', .5), ('C5', .5), ('D5', .5), ('E5', 1), ('D5', 1), ('C#5', 1), ('D5', .5), ('E5', .5), ('F5', 2),
         ('E5', 1), ('D5', .5), ('C5', .5), ('Bb4', 1), ('A4', 1), ('G4', 1), ('F4', .5), ('E4', .5), ('F4', 1), ('G4', 1),
         ('A4', 1), ('G4', .5), ('F4', .5), ('E4', 1), ('C#4', 1), ('D4', 4)]
    roots = ['D3', 'D3', 'D3', 'Bb2', 'G2', 'A2', 'C3', 'D3', 'D3', 'G2', 'A2', 'A2', 'C3', 'G2', 'A2', 'D3']
    minor = {'D3': (0, 3, 7), 'Bb2': (0, 4, 7), 'G2': (0, 3, 7), 'A2': (0, 4, 7), 'C3': (0, 4, 7)}
    intro = 8  # beats
    seq = []
    b = intro
    for rep, mel in enumerate([A, B, A]):
        for name, d in mel:
            if name:
                seq.append((b, d, n(name)))
            b += d
    lead = bowed(seq, bpm, 0.75, 'violin')
    bus.add(lead, 0, pan=0.1)
    # oud doubles the lead an octave lower in the first A, qanun answers in B
    for bb, d, m in seq:
        if bb < intro + 32:
            bus.add(oud(m - 12, d * spb * 0.9, 0.5), bb * spb, pan=-0.35)
        elif bb < intro + 64:
            x = qanun(m, d * spb * 0.9, 0.5) if d < 2 else oud_trem(m - 12, d * spb, 0.42)
            bus.add(x, bb * spb, pan=0.4)
    # qanun intro arpeggios on D minor
    for i, m in enumerate(['D4', 'F4', 'A4', 'D5', 'A4', 'F4', 'E4', 'C#4', 'D4', 'F4', 'A4', 'D5', 'F5', 'D5', 'A4', 'D4']):
        bus.add(qanun(n(m), 0.5 * spb, 0.55), i * 0.5 * spb, pan=0.3)
    total_bars = int(b / 4) + 1
    for bar in range(total_bars):
        t0 = bar * 4
        r = roots[(bar - 2) % 16] if bar >= 2 else 'D3'
        bus.add(oud(n(r) - 12, 1.6 * spb, 0.5), t0 * spb, pan=-0.05)
        for k, iv in enumerate(minor[r]):
            pads.add(pad(n(r) + 12 + iv, 4 * spb * 0.98, 0.45), t0 * spb, pan=(-0.5, 0, 0.5)[k])
        if bar >= 2:
            perc.add(dum(0.55), t0 * spb, pan=0.05)
            perc.add(tek(0.4), (t0 + 1.5) * spb, pan=0.2)
            perc.add(dum(0.42), (t0 + 2) * spb, pan=0.05)
            perc.add(tek(0.5), (t0 + 3) * spb, pan=0.2)
            for k in range(8):
                perc.add(riq(0.26 if k % 2 else 0.18), (t0 + k * 0.5) * spb, pan=-0.45)
    mix = reverb(norm(bus.buf, 1.0) + norm(pads.buf, 0.28), 2.6, 0.32, 3400) + reverb(norm(perc.buf, 0.32), 1.2, 0.16, 6000)
    return master(mix, 4.0)


def waltz():
    bpm = 132
    spb = 60 / bpm
    bus, pads = Bus(100), Bus(100)
    mel = [('E5', 2), ('A5', 1), ('C5', 2), ('B4', 1), ('A4', 1), ('D5', 1), ('F5', 1), ('E5', 2), ('D5', 1),
           ('G#4', 1), ('B4', 1), ('D5', 1), ('F5', 2), ('E5', 1), ('C5', 1), ('B4', 1), ('A4', 1), ('A4', 3),
           ('A4', 1), ('C5', 1), ('F5', 1), ('A5', 2), ('G5', 1), ('F5', 1), ('E5', 1), ('D5', 1), ('A5', 2), ('F5', 1),
           ('E5', 1), ('C5', 1), ('A4', 1), ('G#4', 1), ('B4', 1), ('E5', 1), ('C5', 1), ('B4', 1), ('G#4', 1), ('A4', 3)]
    chords = ['Am', 'Am', 'Dm', 'Dm', 'E7', 'E7', 'Am', 'Am', 'F', 'F', 'Dm', 'Dm', 'Am', 'E7', 'E7', 'Am']
    C = {'Am': (n('A2'), (0, 3, 7)), 'Dm': (n('D3'), (0, 3, 7)), 'E7': (n('E2'), (0, 4, 7, 10)), 'F': (n('F2'), (0, 4, 7))}
    intro = 6
    seq = []
    b = intro
    for rep in range(2):
        for name, d in mel:
            seq.append((b, d, n(name) + (12 if rep == 1 and d < 3 and n(name) < n('E5') else 0)))
            b += d
    lead = bowed(seq, bpm, 0.8, 'accordion')
    bus.add(lead, 0, pan=0.05)
    # violins enter the second time, a third below
    for bb, d, m in seq:
        if bb >= intro + 48:
            pass
    vio = bowed([(bb, d, m - 4) for bb, d, m in seq if bb >= intro + 48], bpm, 0.42, 'violin')
    bus.add(vio, 0, pan=-0.35)
    bars = int(b / 3) + 1
    for bar in range(bars):
        t0 = bar * 3
        ch = chords[(bar - 2) % 16] if bar >= 2 else 'Am'
        root, iv = C[ch]
        bus.add(piano(root, 0.9 * spb, 0.55), t0 * spb, pan=-0.1)
        for beat in (1, 2):
            for k in iv[1:]:
                bus.add(piano(root + 12 + k, 0.6 * spb, 0.28), (t0 + beat) * spb, pan=-0.2)
        if bar >= 2:
            for j, k in enumerate(iv[:3]):
                pads.add(pad(root + 24 + k, 3 * spb * 0.98, 0.35), t0 * spb, pan=(-0.4, 0, 0.4)[j])
    final = b * spb
    for k in (0, 3, 7, 12):
        bus.add(piano(n('A3') + k, 2.5, 0.45), final, pan=0)
    mix = norm(bus.buf, 1.0) + norm(pads.buf, 0.3)
    return master(reverb(mix, 2.4, 0.3, 3600), 3.5)


TRACKS = {'romance': romance, 'sharqi': sharqi, 'zaffa': zaffa, 'dream': dream, 'tarab': tarab, 'waltz': waltz}

if __name__ == '__main__':
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    names = sys.argv[2:] or list(TRACKS)
    for name in names:
        buf = TRACKS[name]()
        p = os.path.join(out, name + '.mp3')
        write_mp3(buf, p)
        print(name, round(buf.shape[1] / SR, 1), 's', os.path.getsize(p) // 1024, 'KB')

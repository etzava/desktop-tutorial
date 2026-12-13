"""Πρωτότυπη μουσική + ηχητικά εφέ για τα εορταστικά βίντεο (μόνο numpy).
Χρήση: python3 synth.py aic|netcore out.wav
Όλες οι μελωδίες/συγχορδίες είναι πρωτότυπες, συγχρονισμένες με τα timings των animations.
"""
import sys, wave
import numpy as np

SR = 44100
DUR = 30.0
N = int(SR * DUR)
rng = np.random.default_rng(7)


def note(name):
    names = {'C': 0, 'C#': 1, 'D': 2, 'D#': 3, 'E': 4, 'F': 5, 'F#': 6, 'G': 7, 'G#': 8, 'A': 9, 'A#': 10, 'B': 11}
    n, o = name[:-1], int(name[-1])
    return 440.0 * 2 ** ((names[n] + 12 * (o + 1) - 69) / 12)


class Track:
    def __init__(self):
        self.L = np.zeros(N); self.R = np.zeros(N)

    def add(self, sig, t, gain=1.0, pan=0.0):
        i = int(t * SR)
        if i >= N: return
        sig = sig[: N - i] * gain
        self.L[i:i + len(sig)] += sig * np.sqrt((1 - pan) / 2)
        self.R[i:i + len(sig)] += sig * np.sqrt((1 + pan) / 2)


def tt(d): return np.arange(int(d * SR)) / SR


def env_adsr(n, a=0.01, r=0.3):
    e = np.ones(n); na, nr = int(a * SR), int(r * SR)
    if na: e[:na] = np.linspace(0, 1, na)
    if nr: e[-nr:] *= np.linspace(1, 0, nr)
    return e


def bell(f, d=3.0, bright=1.0):
    t = tt(d)
    mod = bright * 2.2 * np.exp(-t / 0.35) * np.sin(2 * np.pi * f * 3.5 * t)
    s = np.sin(2 * np.pi * f * t + mod) * np.exp(-t / (d / 3.5))
    s += 0.25 * np.sin(2 * np.pi * f * 2.0 * t) * np.exp(-t / 0.4)
    return s * env_adsr(len(t), 0.002, 0.05)


def musicbox(f, d=1.2):
    t = tt(d)
    s = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * f * 2 * t) * np.exp(-t / 0.15) + 0.12 * np.sin(2 * np.pi * f * 4.01 * t) * np.exp(-t / 0.06)
    return s * np.exp(-t / 0.35) * env_adsr(len(t), 0.002, 0.05)


def pluck_bass(f, d=0.6):
    t = tt(d)
    s = np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * 2 * f * t)
    return s * np.exp(-t / 0.18) * env_adsr(len(t), 0.004, 0.05)


def pad(freqs, d, a=1.2, r=1.5):
    t = tt(d); s = np.zeros(len(t))
    for f in freqs:
        for det in (-0.004, 0, 0.0045):
            ph = rng.uniform(0, 6.28)
            ff = f * (1 + det)
            s += np.sin(2 * np.pi * ff * t + ph) + 0.18 * np.sin(2 * np.pi * 2 * ff * t + ph) + 0.06 * np.sin(2 * np.pi * 3 * ff * t)
    s /= (len(freqs) * 3)
    s *= 1 + 0.08 * np.sin(2 * np.pi * 0.25 * t)
    return s * env_adsr(len(t), a, r)


def lowpass(x, cutoff):
    # απλό one-pole, εφαρμοσμένο δύο φορές
    a = np.exp(-2 * np.pi * cutoff / SR)
    for _ in range(2):
        y = np.empty_like(x); acc = 0.0
        b = 1 - a
        for i in range(len(x)):
            acc = b * x[i] + a * acc; y[i] = acc
        x = y
    return x


def noise(d): return rng.standard_normal(int(d * SR))


def whoosh(d, rise=True, bright=3000):
    n = noise(d); t = tt(d)
    env = np.sin(np.pi * t / d) ** 2 if rise else np.exp(-t / (d / 3))
    # φιλτράρισμα με κινούμενο σημείο αποκοπής (block-wise)
    out = np.zeros_like(n); blk = 512
    for i in range(0, len(n), blk):
        p = i / len(n)
        c = 300 + (bright if rise else bright * (1 - p)) * (p if rise else 1)
        out[i:i + blk] = lowpass(n[i:i + blk].copy(), c)
    return out / (np.max(np.abs(out)) + 1e-9) * env


def thud(f=70, d=0.45):
    t = tt(d)
    fsweep = f * (1 + 1.5 * np.exp(-t / 0.03))
    ph = 2 * np.pi * np.cumsum(fsweep) / SR
    s = np.sin(ph) * np.exp(-t / 0.12)
    s += 0.25 * lowpass(noise(d), 900) * np.exp(-t / 0.03)
    return s


def pop(d=0.25):
    t = tt(d)
    f = 300 + 900 * (1 - np.exp(-t / 0.02))
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.05)
    s += 0.6 * noise(d) * np.exp(-t / 0.012)
    return s


def blip(f, d=0.22):
    t = tt(d)
    fs = f * (1 + 0.5 * np.exp(-t / 0.015))
    return np.sin(2 * np.pi * np.cumsum(fs) / SR) * np.exp(-t / 0.07) * env_adsr(len(t), 0.002, 0.03)


def shaker(d=0.12):
    t = tt(d); n = noise(d)
    hp = n - lowpass(n.copy(), 5000)
    return hp * np.exp(-t / 0.03)


def reverb(L, R, wet=0.25, rt=2.2):
    ir_n = int(rt * SR); t = np.arange(ir_n) / SR
    out = []
    for ch, seed in ((L, 1), (R, 2)):
        g = np.random.default_rng(seed).standard_normal(ir_n) * np.exp(-t * 6.9 / rt)
        g = lowpass(g, 5000); g /= np.sqrt(np.sum(g ** 2))
        m = len(ch) + ir_n
        nfft = 1 << (m - 1).bit_length()
        y = np.fft.irfft(np.fft.rfft(ch, nfft) * np.fft.rfft(g, nfft), nfft)[: len(ch)]
        out.append(ch * (1 - wet) + y * wet * 1.6)
    return out


def finish(tr, path, fade_in=0.6, fade_out=1.2, wet=0.25):
    L, R = reverb(tr.L, tr.R, wet)
    t = np.arange(N) / SR
    fade = np.clip(t / fade_in, 0, 1) * np.clip((DUR - t) / fade_out, 0, 1)
    L *= fade; R *= fade
    peak = max(np.max(np.abs(L)), np.max(np.abs(R)))
    g = 10 ** (-1.0 / 20) / peak
    L = np.tanh(L * g * 1.05) / np.tanh(1.05); R = np.tanh(R * g * 1.05) / np.tanh(1.05)
    data = (np.stack([L, R], 1) * 32000).astype('<i2')
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(data.tobytes())


# ---------------------------------------------------------------- AIC
def aic(path):
    tr = Track()
    # Ήρεμο, «σοβαρό» D major. Συγχορδίες ανά 3.75s
    prog = [['D3', 'A3', 'F#4'], ['B2', 'F#3', 'D4'], ['G2', 'D3', 'B3'], ['A2', 'E3', 'C#4'],
            ['D3', 'A3', 'F#4'], ['B2', 'F#3', 'D4'], ['G2', 'D3', 'B3'], ['D3', 'A3', 'F#4']]
    CH = 3.75
    for k, ch in enumerate(prog):
        fr = [note(n) for n in ch]
        tr.add(pad(fr, CH + 1.8, a=1.4, r=1.8), k * CH, gain=0.55 if k >= 3 else 0.35)
        tr.add(pluck_bass(fr[0] / 2, 2.5) * 0.9, k * CH + 0.02, gain=0.25 if k >= 2 else 0.0)
    # αρπέζ καμπανάκια (μπαίνουν σταδιακά)
    arp = {0: ['D5', 'F#5', 'A5', 'E5'], 1: ['B4', 'D5', 'F#5', 'C#5'], 2: ['G4', 'B4', 'D5', 'A4'], 3: ['A4', 'C#5', 'E5', 'B4'],
           4: ['D5', 'F#5', 'A5', 'E5'], 5: ['B4', 'D5', 'F#5', 'C#5'], 6: ['G4', 'B4', 'D5', 'A4'], 7: ['D5', 'F#5', 'A5', 'D6']}
    step = CH / 8
    for k in range(8):
        for j in range(8):
            t0 = k * CH + j * step
            if t0 < 3.6 or t0 > 26.6: continue
            nn = arp[k][j % 4]
            tr.add(bell(note(nn), 2.2, 0.6), t0, gain=0.10 + (0.05 if t0 > 12.4 else 0), pan=0.35 * np.sin(j))
    # «σπίθες» όταν ανάβουν οι κόμβοι
    for i in range(26):
        t0 = 0.5 + rng.uniform(0, 4.2)
        tr.add(bell(note(rng.choice(['A5', 'D6', 'F#6', 'E6', 'B5'])), 1.6, 0.4), t0, gain=0.05, pan=rng.uniform(-0.8, 0.8))
    # whoosh όταν πάνε στο δέντρο
    tr.add(whoosh(3.0, True, 2500), 4.6, gain=0.18)
    # άναμμα αστεριού
    tr.add(whoosh(1.2, True, 5000), 11.4, gain=0.12)
    for n, g in (('D5', 0.3), ('A5', 0.22), ('D6', 0.18), ('F#6', 0.12)):
        tr.add(bell(note(n), 4.5, 1.2), 12.45, gain=g)
    # παλμοί αστεριού (πολύ διακριτικοί)
    for k in range(6):
        tr.add(bell(note('A6'), 1.0, 0.3), 12.8 + k * 2.0, gain=0.035)
    # μετάβαση στο λευκό + λογότυπο
    tr.add(whoosh(1.4, True, 6000), 26.1, gain=0.18)
    for n, g in (('D4', 0.3), ('A4', 0.22), ('D5', 0.25), ('F#5', 0.18), ('A5', 0.12)):
        tr.add(bell(note(n), 3.2, 0.9), 27.35, gain=g)
    tr.add(pad([note('D3'), note('A3'), note('F#4'), note('A4')], 3.0, a=0.3, r=1.8), 27.2, gain=0.5)
    finish(tr, path, wet=0.32)


# ---------------------------------------------------------------- NETCORE
def netcore(path):
    tr = Track()
    # σφύριγμα πτώσης
    t = tt(1.1); f = 1400 * np.exp(-t * 1.2)
    tr.add(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t / 1.1), 0.5, gain=0.12)
    for ti, g in ((1.6, 0.9), (2.15, 0.45), (2.7, 0.22)):
        tr.add(thud(), ti, gain=g)
    # κούνημα
    for a, b in ((3.7, 4.3), (5.0, 5.6)):
        for k in range(8):
            tr.add(shaker(0.1), a + k * (b - a) / 8, gain=0.35, pan=(-0.4 if k % 2 else 0.4))
    tr.add(blip(note('E5'), 0.3), 5.3, gain=0.15)
    # pop + σπίθες
    tr.add(pop(), 6.45, gain=0.7)
    for k in range(14):
        tr.add(bell(note(['C6', 'E6', 'G6', 'B6', 'D7'][k % 5]), 0.9, 0.4), 6.5 + k * 0.06, gain=0.09, pan=rng.uniform(-0.7, 0.7))
    # εικονίδια βγαίνουν / μπαίνουν
    up = ['G5', 'A5', 'B5', 'D6', 'E6', 'G6']
    for i, n in enumerate(up):
        tr.add(blip(note(n)), 6.9 + i * 0.22, gain=0.28, pan=-0.6 + i * 0.24)
        tr.add(blip(note(n) / 2), 23.6 + (5 - i) * 0.12, gain=0.2, pan=-0.6 + i * 0.24)
    tr.add(thud(85, 0.35), 25.35, gain=0.5)

    # Μουσική: χαρούμενο G major, 120 bpm, μουσικό κουτί + pizzicato bass + shaker
    beat = 0.5
    chords = [('G', ['G4', 'B4', 'D5']), ('E', ['E4', 'G4', 'B4']), ('C', ['C4', 'E4', 'G4']), ('D', ['D4', 'F#4', 'A4'])]
    bass = {'G': 'G2', 'E': 'E2', 'C': 'C3', 'D': 'D3'}
    # πρωτότυπη μελωδία: 4 μέτρα x 8 όγδοα (None = παύση)
    mel = [
        ['D5', None, 'B4', 'D5', 'G5', None, 'F#5', 'E5'],
        ['E5', None, 'G5', 'B4', 'E5', None, 'D5', None],
        ['C5', 'E5', 'G5', None, 'E5', 'C5', 'D5', 'E5'],
        ['F#5', None, 'A5', 'F#5', 'D5', None, 'A4', None],
        ['B4', 'D5', 'G5', None, 'B5', None, 'A5', 'G5'],
        ['G5', None, 'E5', 'G5', 'B5', None, 'G5', None],
        ['E5', None, 'G5', 'C6', 'B5', 'A5', 'G5', 'E5'],
        ['D5', 'F#5', 'A5', None, 'G5', None, None, None],
    ]
    # εισαγωγή (ήσυχο) 0–6.4: μόνο μουσικό κουτί αραιά
    intro = ['G5', 'D5', 'B4', 'D5', 'E5', 'C5', 'A4', 'D5']
    for i, n in enumerate(intro):
        if 0.2 + i * 0.75 < 6.2: tr.add(musicbox(note(n), 1.4), 0.2 + i * 0.75, gain=0.1)
    start = 6.5
    bar = 4 * beat
    nbars = int((25.9 - start) / bar)
    for b in range(nbars):
        t0 = start + b * bar
        name, ch = chords[b % 4]
        for q in range(4):
            tr.add(pluck_bass(note(bass[name]), 0.5), t0 + q * beat, gain=0.32 if q % 2 == 0 else 0.2)
            # «στακάτο» συγχορδίες στα off-beats
            for cn in ch:
                tr.add(musicbox(note(cn), 0.35), t0 + q * beat + beat / 2, gain=0.045, pan=0.25)
        for j, n in enumerate(mel[b % 8]):
            if n: tr.add(musicbox(note(n), 1.0), t0 + j * beat / 2, gain=0.16, pan=-0.1)
        for e in range(8):
            tr.add(shaker(0.08), t0 + e * beat / 2, gain=0.08 if e % 2 else 0.05, pan=0.5)
    # φινάλε
    tr.add(whoosh(1.0, True, 5000), 25.4, gain=0.15)
    for n, g in (('G4', 0.25), ('B4', 0.2), ('D5', 0.2), ('G5', 0.22), ('B5', 0.12)):
        tr.add(bell(note(n), 3.3, 0.8), 26.3, gain=g)
    tr.add(pad([note('G3'), note('D4'), note('B4')], 3.6, a=0.2, r=2.0), 26.3, gain=0.45)
    for k, n in enumerate(['D6', 'G6', 'B6', 'D7']):
        tr.add(bell(note(n), 1.2, 0.3), 26.9 + k * 0.12, gain=0.05)
    finish(tr, path, wet=0.2)


if __name__ == '__main__':
    {'aic': aic, 'netcore': netcore}[sys.argv[1]](sys.argv[2])

"""Builds the sounds in engine/sfx from pure math, so they are free of copyright.

Only needed to change them. Run it with the Python of ~/.editing-studio/venv (it needs numpy).
"""
import wave

import numpy as np

from common import ENGINE

SR = 48000
rng = np.random.default_rng(7)


def t(sec):
    return np.arange(int(SR * sec)) / SR


def band(x, lo, hi):
    """Keep roughly lo..hi Hz, with soft edges."""
    f = np.fft.rfftfreq(len(x), 1 / SR)
    gain = 1 / (1 + (lo / np.maximum(f, 1)) ** 4) / (1 + (f / hi) ** 4)
    return np.fft.irfft(np.fft.rfft(x) * gain, len(x))


def noise(sec, lo, hi):
    return band(rng.standard_normal(int(SR * sec)), lo, hi)


def drop(sec, f0, f1, fall, decay):
    """A tone that falls from f0 to f1 Hz: the body of a kick or an impact."""
    x = t(sec)
    return np.sin(2 * np.pi * (f1 * x + (f0 - f1) / fall * (1 - np.exp(-x * fall)))) * np.exp(-x * decay)


def sweep(sec, f0, f1, peak, width=0.7):
    """Noise through a band that glides from f0 to f1 Hz, loudest at `peak` (0..1)."""
    n = int(SR * sec)
    out, win = np.zeros(n + 2048), np.hanning(2048)
    freqs = np.fft.rfftfreq(2048, 1 / SR)
    for i in range(0, n, 512):
        centre = f0 * (f1 / f0) ** (i / n)
        shape = np.exp(-0.5 * (np.log2(np.maximum(freqs, 1) / centre) / width) ** 2)
        out[i:i + 2048] += np.fft.irfft(np.fft.rfft(rng.standard_normal(2048)) * shape) * win
    p = np.arange(n) / n
    x = out[:n] * np.where(p < peak, (p / peak) ** 2, ((1 - p) / (1 - peak)) ** 2)
    return x / np.abs(x).max()


def mix(*parts):
    """Add (sound, start, gain) parts."""
    out = np.zeros(max(int(s * SR) + len(x) for x, s, _ in parts))
    for x, s, g in parts:
        i = int(s * SR)
        out[i:i + len(x)] += x * g
    return out


def space(x, sec=1.0, wet=0.25, lo=250, hi=7000):
    """Stereo reverb: a different tail of decaying noise for each ear."""
    n = len(x) + int(sec * SR)
    size = 1 << (n - 1).bit_length()
    out = []
    for _ in range(2):
        tail = noise(sec, lo, hi) * np.exp(-t(sec) * 6 / sec)
        tail /= np.sqrt((tail ** 2).sum())
        rev = np.fft.irfft(np.fft.rfft(x, size) * np.fft.rfft(tail, size), size)[:n]
        out.append(np.pad(x, (0, n - len(x))) + wet * rev)
    return np.stack(out, 1)


def pan(st, start, end):
    p = np.linspace(start, end, len(st))
    return st * np.stack([np.sqrt((1 - p) / 2 + .001), np.sqrt((1 + p) / 2 + .001)], 1) * 1.4


def write(path, st, peak=0.89):
    st = st if st.ndim == 2 else np.stack([st, st], 1)
    st = st / np.abs(st).max() * peak
    st[-480:] *= np.linspace(1, 0, 480)[:, None]
    with wave.open(str(path), "wb") as f:
        f.setnchannels(2)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes((st * 32767).astype("<i2").tobytes())


def save(name, x):
    write(ENGINE / "sfx" / f"{name}.wav", x)


soft = np.tanh

# --- effects ---------------------------------------------------------------
save("whoosh", pan(space(mix((sweep(0.6, 250, 3800, 0.42), 0, 1), (sweep(0.5, 120, 700, 0.5, 0.5), 0.02, 0.7)), 0.7, 0.3), -0.7, 0.7))
save("swish", pan(space(mix((sweep(0.4, 4200, 500, 0.35), 0, 1), (sweep(0.34, 700, 130, 0.4, 0.5), 0.02, 0.8)), 0.4, 0.2), 0.5, -0.5))
# The flash hit: a click, a falling body, a sub that hangs, and a burst of air.
crack = noise(0.12, 900, 9000) * np.exp(-t(0.12) * 55)
air = noise(0.9, 300, 5200) * np.exp(-t(0.9) * 7)
save("impact", space(soft(mix((drop(1.3, 210, 44, 17, 3.6), 0, 1.7), (drop(0.35, 420, 90, 30, 14), 0, 0.7),
                              (crack / np.abs(crack).max(), 0, 0.75), (air / np.abs(air).max(), 0, 0.4)) * 1.2), 1.4, 0.35, 120, 5000))
save("boom", space(soft(mix((drop(1.5, 120, 36, 9, 3), 0, 1.8), (crack / np.abs(crack).max(), 0, 0.3)) * 1.3), 1.2, 0.25, 60, 1800))
save("pop", space(mix((np.sin(2 * np.pi * (380 * t(0.14) + 2300 * t(0.14) ** 2)) * np.exp(-t(0.14) * 30), 0, 1),
                      (noise(0.02, 1500, 8000) * np.exp(-t(0.02) * 300), 0, 0.25)), 0.25, 0.12))


def tick(f, g):
    x = t(0.05)
    n = noise(0.05, 1800, 11000) * np.exp(-x * 380)
    return g * (n / np.abs(n).max() + 0.45 * np.sin(2 * np.pi * f * x) * np.exp(-x * 210))


save("click", space(mix((tick(2300, 1), 0, 1), (tick(3100, 0.65), 0.075, 1)), 0.12, 0.08))
bell = lambda f, d: sum(np.sin(2 * np.pi * f * k * t(1.1)) * np.exp(-t(1.1) * d * k ** 0.6) * g
                        for k, g in ((1, 1), (2.01, .45), (2.99, .2), (4.2, .1))) * np.minimum(1, t(1.1) * 400)
save("ding", space(mix((bell(1318.5, 6), 0, 0.8), (bell(1975.5, 5), 0.07, 1)), 0.9, 0.3, 800, 9000))
x = t(0.32)
hold = lambda v: np.repeat(v, len(x) // len(v) + 1)[:len(x)]
buzz = np.sign(np.sin(2 * np.pi * np.cumsum(hold(rng.choice([90, 180, 420, 900, 1700], 18))) / SR)) * hold(rng.random(18) > .35)
save("glitch", space(band(buzz + 0.5 * noise(0.32, 2000, 9000) * hold(rng.random(24) > .5), 150, 7000) * np.exp(-x * 4), 0.2, 0.1))
x = t(1.4)
tone = np.sin(2 * np.pi * np.cumsum(110 * 2 ** (2 * (x / 1.4) ** 2)) / SR) * (x / 1.4) ** 2
save("riser", space(mix((sweep(1.4, 200, 7000, 0.95), 0, 1), (tone, 0, 0.35)), 0.3, 0.15))

"""Find the beats and the strongest hits of a song, to cut on:  python beats.py SONG [--start 0] [--length 60]"""
import argparse
import json
import subprocess
import sys

from common import VENV_PY, die, tool

if VENV_PY.exists() and sys.prefix == sys.base_prefix:
    sys.exit(subprocess.run([str(VENV_PY), *sys.argv]).returncode)
try:
    import numpy as np
except ImportError:
    die("numpy is not installed. Run: python scripts/setup.py")

ap = argparse.ArgumentParser()
ap.add_argument("song")
ap.add_argument("--start", type=float, default=0)
ap.add_argument("--length", type=float, default=60)
a = ap.parse_args()

SR, HOP, WIN = 22050, 256, 1024
raw = subprocess.run([tool("ffmpeg"), "-v", "error", "-ss", str(a.start), "-t", str(a.length), "-i", a.song,
                      "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
x = np.frombuffer(raw, np.float32)
if len(x) < SR * 2:
    die("not enough audio to find beats")

# Onset strength: how much every frequency band grew since the previous frame.
frames = np.lib.stride_tricks.sliding_window_view(x, WIN)[::HOP]
mag = np.log1p(50 * np.abs(np.fft.rfft(frames * np.hanning(WIN), axis=1)))
onset = np.maximum(0, np.diff(mag, axis=0)).sum(axis=1)
smooth = np.convolve(onset, np.ones(43) / 43, "same")
onset = np.maximum(0, onset - smooth)
rate = SR / HOP

# Tempo from the autocorrelation, preferring about 120 BPM over its half and double.
ac = np.correlate(onset, onset, "full")[len(onset) - 1:]
lags = np.arange(int(rate * 60 / 200), int(rate * 60 / 60))
bpm = 60 * rate / lags
lag = lags[np.argmax(ac[lags] * np.exp(-0.5 * (np.log2(bpm / 120) / 0.9) ** 2))]

# Dynamic programming beat tracking: strong onsets, evenly spaced.
score, back = onset.copy(), np.full(len(onset), -1)
norm = onset.std() + 1e-9
for i in range(int(2 * lag), len(onset)):
    prev = np.arange(i - 2 * lag, i - lag // 2)
    s = score[prev] - 100 * norm * np.log((i - prev) / lag) ** 2
    j = int(np.argmax(s))
    score[i], back[i] = onset[i] + s[j], prev[j]
i = int(np.argmax(score[-2 * lag:])) + len(score) - 2 * lag
beats = []
while i >= 0:
    beats.append(i)
    i = back[i]
# A frame of the difference compares two windows; the hit sits near the middle of the second one.
sec = lambda f: round(float((f + 1) * HOP + WIN / 2) / SR + a.start, 3)
beats = beats[::-1]
hits = sorted(beats, key=lambda b: -onset[max(0, b - 2):b + 3].max())[:max(4, len(beats) // 6)]
print(json.dumps({"bpm": round(60 * rate / float(np.median(np.diff(beats))), 1),
                  "beats": [sec(b) for b in beats], "strongest": sorted(sec(b) for b in hits)}))

"""Word-level transcript with Whisper, on this computer:  python transcribe.py VIDEO [--lang he]

Writes VIDEO.words.json. Fix wrong words there: the captions are built from that file.
Writes VIDEO.transcript.txt too: the same by sentence, with the stretches where nobody speaks, for choosing the parts to keep.
"""
import argparse
import os
import re
import subprocess
import sys

from common import VENV_PY, die, tool, words_file, write_json

if VENV_PY.exists() and sys.prefix == sys.base_prefix:
    sys.exit(subprocess.run([str(VENV_PY), *sys.argv]).returncode)
try:
    import numpy as np
    import ctranslate2
    from faster_whisper import WhisperModel
except ImportError:
    die("Whisper is not installed. Run: python scripts/setup.py")

# ivrit.ai's model is trained on Hebrew and is far better at it than the general one.
MODELS = {"he": "ivrit-ai/whisper-large-v3-turbo-ct2"}

ap = argparse.ArgumentParser()
ap.add_argument("video")
ap.add_argument("--lang", default="he", help="language code, or auto")
ap.add_argument("--model")
ap.add_argument("--device", default="auto", choices=["auto", "cpu", "cuda"], help="auto uses an NVIDIA card when there is one")
a = ap.parse_args()

def load(device):
    m = WhisperModel(a.model or MODELS.get(a.lang, "large-v3-turbo"), device=device,
                     compute_type="int8" if device == "cpu" else "float16", cpu_threads=max(4, (os.cpu_count() or 4) // 2))
    if device == "cuda":  # missing NVIDIA libraries show only when the model runs
        list(m.transcribe(np.zeros(16000, np.float32), language="en")[0])
    return m


for libs in (VENV_PY.parent.parent / "Lib" / "site-packages" / "nvidia").glob("*/bin"):  # Windows: put in the venv by setup.py
    os.environ["PATH"] = f"{libs}{os.pathsep}{os.environ['PATH']}"
model = None
if a.device == "cuda" or a.device == "auto" and ctranslate2.get_cuda_device_count():
    try:
        model = load("cuda")
        print("using the NVIDIA card", flush=True)
    except Exception as e:
        if a.device == "cuda":
            die(f"cannot use the NVIDIA card: {e}")
        print(f"the NVIDIA card cannot be used ({e}), using the processor", flush=True)
if not model:
    model = load("cpu")
# FFmpeg decodes the sound: the decoder inside faster-whisper breaks with newer PyAV versions.
audio = subprocess.run([tool("ffmpeg"), "-v", "error", "-i", a.video, "-vn", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                       capture_output=True).stdout
if not audio:
    die("this file has no sound")
segments, info = model.transcribe(np.frombuffer(audio, np.float32), language=None if a.lang == "auto" else a.lang,
                                  word_timestamps=True, vad_filter=True, condition_on_previous_text=False)
words, text, last = [], [], 0
for s in segments:
    for w in s.words or []:
        words.append({"text": re.sub(r"([^\d\s])\1{3,}", r"\1\1\1", w.word.strip()), "start": round(w.start, 3), "end": round(w.end, 3), "speaker": 1})
    if s.start - last > 3:
        text.append(f"        ... {s.start - last:.0f} seconds without speech, {last:.1f}-{s.start:.1f}. Look at the picture there.")
    text.append(f"{s.start:.2f}-{s.end:.2f}  {s.text.strip()}")
    last = s.end
    print(text[-1], flush=True)
out = words_file(a.video)
write_json(out, {"language": info.language, "words": [w for w in words if w["text"]]})
out.with_name(out.name.replace(".words.json", ".transcript.txt")).write_text("\n".join(text) + "\n", encoding="utf-8")
print(f"\n{len(words)} words -> {out}")

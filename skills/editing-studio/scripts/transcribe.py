"""Word-level transcript, made in the cloud:  python transcribe.py VIDEO [--youtube LINK] [--lang he]

No key: YouTube's automatic captions. Without --youtube this writes VIDEO.upload.mp4, a small file with only the sound.
The person uploads it to their channel as Unlisted, and you run this again with --youtube LINK.
If the same video is already on YouTube, its link works right away.
With an ElevenLabs key in the .env file: automatic, no upload.
--local: Whisper on this computer, after setup.py --local (up to 4 GB). Only if the person asks for it.

Writes VIDEO.words.json. Fix wrong words there: the captions are built from that file.
Writes VIDEO.transcript.txt too: the same by sentence, with the stretches where nobody speaks, for choosing the parts to keep.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path

from common import VENV_PY, die, eleven, eleven_key, probe, run, tool, words_file, write_json

ap = argparse.ArgumentParser()
ap.add_argument("video")
ap.add_argument("--lang", default="he", help="language code, or auto")
ap.add_argument("--youtube", metavar="LINK", help="this same recording on YouTube")
ap.add_argument("--local", action="store_true", help="Whisper on this computer")
ap.add_argument("--model", help="with --local: another Whisper model")
ap.add_argument("--device", default="auto", choices=["auto", "cpu", "cuda"], help="with --local: auto uses an NVIDIA card when there is one")
a = ap.parse_args()


def sound(*form):
    out = subprocess.run([tool("ffmpeg"), "-v", "error", "-i", a.video, "-vn", "-ac", "1", "-ar", "16000", *form, "-"], capture_output=True).stdout
    if not out:
        die("this file has no sound")
    return out


def youtube():
    """YouTube's automatic captions carry the start of every word."""
    codes = ["iw", "he"] if a.lang in ("he", "iw") else [a.lang] if a.lang != "auto" else [".*"]
    want = ",".join([f"{c}-orig" for c in codes] + ([] if a.lang == "auto" else codes))
    with tempfile.TemporaryDirectory() as tmp:
        r = subprocess.run([tool("yt-dlp"), "--no-playlist", "--no-warnings", "-q", "--js-runtimes", "node", "--no-simulate", "--skip-download",
                            "--print", "duration", "--write-auto-subs", "--sub-langs", want, "--sub-format", "json3",
                            "-P", tmp, "-o", "c.%(ext)s", "--", a.youtube], capture_output=True, text=True, encoding="utf-8", errors="replace")
        found = sorted(Path(tmp).glob("c.*.json3"), key=lambda p: "-orig" not in p.name)
        if r.returncode and not found:
            die(f"cannot read that link. The video must be Unlisted or Public, not Private. {r.stderr.strip()[-300:]}")
        there, here = float((r.stdout.split() or ["0"])[0].replace("NA", "0")), probe(a.video)["duration"]
        if there and abs(there - here) > 2:
            die(f"that is another video: {there:.0f} seconds on YouTube, {here:.0f} here. The times would be wrong.")
        if not found:
            die("YouTube has no automatic captions for it yet. They appear some time after the upload, later for a long recording. "
                "Try again in 10 minutes. If they never come, check that the video's language is set to the spoken one.")
        events = json.loads(found[0].read_text(encoding="utf-8"))["events"]
        lang = found[0].name.split(".")[1].replace("-orig", "").replace("iw", "he")
    said = sorted((round((e["tStartMs"] + s.get("tOffsetMs", 0)) / 1000, 3), s["utf8"].replace(">>", "").strip()) for e in events for s in e.get("segs", []))
    said = [(t, x) for t, x in said if x and not re.fullmatch(r"\[.*\]|♪+", x)]
    ends = [t for t, _ in said[1:]] + [here]
    # YouTube gives no word ends. This length per letter fits what was measured on real speech.
    return lang, [(x, t, min(n, t + 0.15 + 0.08 * len(re.sub(r"\W", "", x)))) for (t, x), n in zip(said, ends)]


def cloud():
    """Returns the language and the words as (text, start, end)."""
    fields = {"model_id": "scribe_v2", "timestamps_granularity": "word", "tag_audio_events": "false"}
    if a.lang != "auto":
        fields["language_code"] = a.lang
    line = uuid.uuid4().hex
    body = b"".join(f'--{line}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode() for k, v in fields.items())
    body += (f'--{line}\r\nContent-Disposition: form-data; name="file"; filename="sound.flac"\r\nContent-Type: audio/flac\r\n\r\n').encode()
    body += sound("-f", "flac") + f"\r\n--{line}--\r\n".encode()
    print(f"sending the sound to ElevenLabs ({len(body) / 1e6:.1f} MB)...", flush=True)
    r = json.loads(eleven("/v1/speech-to-text", body, f"multipart/form-data; boundary={line}", "speech to text", 1800))
    return r.get("language_code") or a.lang, [(w["text"], w["start"], w["end"]) for w in r["words"]
                                              if w["type"] == "word" and w.get("start") is not None and w.get("end") is not None]


def local():
    import ctranslate2
    import numpy as np
    from faster_whisper import WhisperModel
    # ivrit.ai's model is trained on Hebrew and is far better at it than the general one.
    name = a.model or {"he": "ivrit-ai/whisper-large-v3-turbo-ct2"}.get(a.lang, "large-v3-turbo")

    def load(device):
        m = WhisperModel(name, device=device, compute_type="int8" if device == "cpu" else "float16", cpu_threads=max(4, (os.cpu_count() or 4) // 2))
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
    model = model or load("cpu")
    # FFmpeg decodes the sound: the decoder inside faster-whisper breaks with newer PyAV versions.
    segments, info = model.transcribe(np.frombuffer(sound("-f", "f32le"), np.float32), language=None if a.lang == "auto" else a.lang,
                                      word_timestamps=True, vad_filter=True, condition_on_previous_text=False)
    words = []
    for s in segments:
        words += [(w.word, w.start, w.end) for w in s.words or []]
        print(f"{s.end:.0f}s done", flush=True)
    return info.language, words


if a.youtube:
    lang, found = youtube()
elif a.local:
    if VENV_PY.exists() and sys.prefix == sys.base_prefix:
        sys.exit(subprocess.run([str(VENV_PY), *sys.argv]).returncode)
    try:
        import faster_whisper  # noqa: F401
    except ImportError:
        die("Whisper is not installed. If the person wants it on this computer (up to 4 GB): python scripts/setup.py --local")
    lang, found = local()
elif eleven_key():
    lang, found = cloud()
else:  # never start a big download on our own
    info = probe(a.video)
    if not info['audio']:
        die('this file has no sound')
    up = Path(a.video + ".upload.mp4")
    run([tool("ffmpeg"), "-v", "error", "-y", "-i", a.video, "-f", "lavfi", "-i", "color=black:s=640x360:r=5", "-map", "0:a:0", "-map", "1:v",
         "-c:v", "libx264", "-preset", "ultrafast", "-tune", "stillimage", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-t", f"{info['duration']:.3f}", up])
    print(f"wrote {up.resolve()} ({up.stat().st_size / 1e6:.0f} MB, black picture, only the sound)")
    sys.exit("NEXT: the person uploads that file at https://studio.youtube.com as Unlisted, with the spoken language set, and sends you the link. "
             f"Then: python transcribe.py {a.video} --youtube LINK. After that they can delete the upload.")

words = [{"text": re.sub(r"([^\d\s])\1{3,}", r"\1\1\1", t.strip()), "start": round(s, 3), "end": round(e, 3), "speaker": 1}
         for t, s, e in found if t.strip()]
lines = []
for w in words:
    g = lines[-1] if lines else None
    if not g or w["start"] - g[-1]["end"] > 1 or g[-1]["text"][-1] in ".?!" or w["end"] - g[0]["start"] > 15:
        lines.append([w])
    else:
        g.append(w)
text, last = [], 0
for g in lines:
    if g[0]["start"] - last > 3:
        text.append(f"        ... {g[0]['start'] - last:.0f} seconds without speech, {last:.1f}-{g[0]['start']:.1f}. Look at the picture there.")
    last = g[-1]["end"]
    text.append(f"{g[0]['start']:.2f}-{last:.2f}  {' '.join(w['text'] for w in g)}")
out = words_file(a.video)
write_json(out, {"language": lang, "words": words})
out.with_name(out.name.replace(".words.json", ".transcript.txt")).write_text("\n".join(text) + "\n", encoding="utf-8")
print("\n".join(text))
print(f"\n{len(words)} words -> {out}")

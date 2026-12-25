"""Shared helpers. Standard library only, so every script except transcribe/beats runs on any Python 3.10+."""
import array
import hashlib
import json
import os
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
ENGINE = SKILL / "engine"
HOME = Path.home() / ".editing-studio"  # survives skill updates: Python env and the user's own styles
VENV_PY = HOME / "venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
HYPERFRAMES = "hyperframes@0.10.69"
ENV_FILE = HOME / ".env"

for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8", errors="replace")


try:  # rendering and transcribing take every core: let the person's own programs go first. Child processes inherit this.
    if os.name == "nt":
        import ctypes
        k32 = ctypes.WinDLL("kernel32")
        k32.GetCurrentProcess.restype = ctypes.c_void_p
        k32.SetPriorityClass(ctypes.c_void_p(k32.GetCurrentProcess()), 0x4000)  # below normal
    elif os.nice(0) < 10:
        os.nice(10)
except OSError:
    pass

if os.name == "nt":  # programs installed a minute ago are in the registry's PATH, not yet in this process
    import winreg
    for root, key in ((winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"),
                      (winreg.HKEY_CURRENT_USER, "Environment")):
        try:
            with winreg.OpenKey(root, key) as k:
                os.environ["PATH"] += ";" + os.path.expandvars(winreg.QueryValueEx(k, "Path")[0])
        except OSError:
            pass


def die(msg):
    sys.exit(f"error: {msg}")


def tool(name):
    path = shutil.which(name)
    if not path:
        die(f"{name} is not installed. Run: python scripts/setup.py")
    return path


def run(cmd, **kw):
    r = subprocess.run([str(c) for c in cmd], **kw)
    if r.returncode:
        die(f"{Path(str(cmd[0])).name} failed with exit code {r.returncode}")
    return r


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def write_json(path, data):
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def probe(path):
    out = subprocess.run(
        [tool("ffprobe"), "-v", "error", "-show_entries",
         "stream=codec_type,codec_name,pix_fmt,color_transfer,avg_frame_rate,width,height:stream_side_data=rotation:format=duration", "-of", "json", str(path)],
        capture_output=True, text=True, encoding="utf-8")
    if out.returncode:
        die(f"cannot read {path}: {out.stderr.strip()}")
    d = json.loads(out.stdout)
    video = next((s for s in d["streams"] if s["codec_type"] == "video"), None)
    w = h = turn = 0
    if video:
        w, h = video["width"], video["height"]
        turn = next((s["rotation"] for s in video.get("side_data_list", []) if "rotation" in s), 0)
        if abs(int(turn)) % 180 == 90:  # phones store portrait video sideways
            w, h = h, w
    v = video or {}
    n, _, d_ = v.get("avg_frame_rate", "0/1").partition("/")
    return {"w": w, "h": h, "codec": v.get("codec_name"), "pix": v.get("pix_fmt"), "turned": bool(turn),
            "hdr": v.get("color_transfer") in ("arib-std-b67", "smpte2084"),
            "fps": float(n) / float(d_ or 1) if float(d_ or 1) else 0, "duration": float(d["format"].get("duration", 0)),
            "audio": any(s["codec_type"] == "audio" for s in d["streams"])}


def merge(base, extra):
    out = dict(base)
    for k, v in extra.items():
        out[k] = merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def load_style(name):
    """The user's file in ~/.editing-studio/styles wins; {"extends": "shorts"} keeps the rest of a style."""
    own, shipped = HOME / "styles" / f"{name}.json", SKILL / "styles" / f"{name}.json"
    path = own if own.exists() else shipped
    if not path.exists():
        die(f"no style called {name}")
    style = read_json(path)
    parent = style.pop("extends", None)
    if parent:
        base = read_json(shipped) if parent == name else load_style(parent)
        style = merge(base, style)
    return style


def find_sound(name):
    """The creator's own sound or the ElevenLabs one, by name. None if there is none."""
    kinds = (".wav", ".mp3", ".m4a", ".ogg")
    return next((p for p in sorted((HOME / "sfx").glob(f"{name}.*")) if p.suffix.lower() in kinds), None)


def eleven_key():
    key = os.environ.get("ELEVENLABS_API_KEY", "")
    if not key and ENV_FILE.exists():
        for line in ENV_FILE.read_text(encoding="utf-8-sig").splitlines():
            if line.strip().startswith("ELEVENLABS_API_KEY="):
                key = line.split("=", 1)[1]
    return key.strip().strip("\"'")


def eleven(path, data, kind, need, timeout=120):
    """One request to ElevenLabs. Returns the raw answer."""
    key = eleven_key()
    if not key:
        die(f"no ElevenLabs key. The person adds it to {ENV_FILE} as ELEVENLABS_API_KEY=... and then you run this again.")
    base = os.environ.get("ELEVENLABS_API_URL", "https://api.elevenlabs.io").rstrip("/")
    try:
        with urllib.request.urlopen(urllib.request.Request(base + path, data, {"xi-api-key": key, "Content-Type": kind}), timeout=timeout) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        why = e.read().decode("utf-8", "replace")[:300]
        hint = f" The key is wrong, or it has no permission for {need}." if e.code in (401, 403) else ""
        die(f"ElevenLabs answered {e.code}.{hint} {why}")
    except OSError as e:
        die(f"cannot reach ElevenLabs: {e}")


def make_sound(prompt, seconds=None, redo=False):
    """Text to sound effect. The result is kept, so the same request is paid for once."""
    body = {"text": prompt, "model_id": "eleven_text_to_sound_v3", "prompt_influence": 0.5}
    if seconds:
        body["duration_seconds"] = max(0.5, min(30, seconds))
    done = HOME / "sfx-cache" / (hashlib.sha1(json.dumps(body, sort_keys=True).encode()).hexdigest()[:14] + ".wav")
    if done.exists() and not redo:
        return done
    data = eleven("/v1/sound-generation?output_format=mp3_44100_128", json.dumps(body).encode(), "application/json", "sound effects")
    done.parent.mkdir(parents=True, exist_ok=True)
    raw = done.with_suffix(".mp3")
    raw.write_bytes(data)
    # Cut the silence before the sound, so it plays exactly when it is placed, and bring every sound to one peak.
    trim = "silenceremove=start_periods=1:start_threshold=-45dB"
    x = samples(raw, trim)
    peak = max((abs(v) for v in x), default=0)
    if peak < 100:
        die("ElevenLabs returned an empty sound. Try other words.")
    run([tool("ffmpeg"), "-v", "error", "-y", "-i", raw, "-af", f"{trim},volume={29000 / peak:.3f}", "-ar", "48000", done])
    raw.unlink()
    return done


def samples(f, af="anull", rate=8000):
    r = subprocess.run([tool("ffmpeg"), "-v", "error", "-i", str(f), "-vn", "-af", af, "-ac", "1", "-ar", str(rate),
                        "-f", "s16le", "-"], capture_output=True)
    return array.array("h", r.stdout[:len(r.stdout) // 2 * 2])


def loudest(f):
    """Seconds from the start of a sound to its strongest moment."""
    x = samples(f)
    step = 160  # 20 ms
    power = [sum(v * v for v in x[i:i + step]) for i in range(0, len(x), step)]
    return power.index(max(power)) * step / 8000 if power else 0


def words_file(media):
    return Path(str(media) + ".words.json")

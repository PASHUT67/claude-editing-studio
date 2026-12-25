"""Check the computer and install what the studio needs.

  python setup.py --check   only report
  python setup.py           install the engine
  python setup.py --local   also install Whisper, to transcribe on this computer without a key (up to 4 GB)
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import venv

from common import ENGINE, ENV_FILE, HOME, VENV_PY, eleven_key, run

SYSTEM = {
    "node": {"nt": "winget install --id OpenJS.NodeJS.LTS -e", "mac": "brew install node", "linux": "https://nodejs.org"},
    "ffmpeg": {"nt": "winget install --id Gyan.FFmpeg -e", "mac": "brew install ffmpeg", "linux": "sudo apt install ffmpeg"},
    "yt-dlp": {"nt": "winget install --id yt-dlp.yt-dlp -e", "mac": "brew install yt-dlp", "linux": "pipx install yt-dlp"},
}


def status():
    missing = []
    osname = "nt" if os.name == "nt" else "mac" if sys.platform == "darwin" else "linux"
    for name, how in SYSTEM.items():
        path = shutil.which(name)
        note = path
        if name == "node" and path:
            v = subprocess.run([path, "--version"], capture_output=True, text=True).stdout.strip()
            major, minor = map(int, re.findall(r"\d+", v)[:2])
            if (major, minor) < (22, 19):
                path, note = None, f"{v} is too old, 22.19 or newer is needed"
        print(f"{'ok     ' if path else 'MISSING'} {name}: {note or ''}")
        if not path:
            missing.append(how[osname])
    engine = (ENGINE / "node_modules" / "remotion").exists()
    print(f"{'ok     ' if engine else 'MISSING'} Remotion engine")
    has = lambda m: VENV_PY.exists() and subprocess.run([str(VENV_PY), "-c", f"import {m}"], capture_output=True).returncode == 0
    numpy, whisper, key = has("numpy"), has("faster_whisper"), bool(eleven_key())
    print(f"{'ok     ' if numpy else 'MISSING'} Python environment")
    print(f"{'ok     ' if key or whisper else 'MISSING'} transcription: " + ("ElevenLabs" if key else "Whisper on this computer" if whisper else
          f"needs an ElevenLabs key in {ENV_FILE}, or setup.py --local"))
    return missing, engine, numpy, whisper, key


ap = argparse.ArgumentParser()
ap.add_argument("--check", action="store_true")
ap.add_argument("--local", action="store_true")
args = ap.parse_args()

missing, engine, numpy, whisper, key = status()
if missing:
    print("\nInstall these first, open a new terminal, and run setup again:")
    for cmd in missing:
        print("  " + cmd)
if args.check or missing:
    sys.exit(0 if not missing and engine and numpy and (key or whisper) else 2)

if not engine:
    run([shutil.which("npm"), "install", "--no-audit", "--no-fund"], cwd=ENGINE)
    run([shutil.which("node"), ENGINE / "node_modules/@remotion/cli/remotion-cli.js", "browser", "ensure"], cwd=ENGINE)
if not numpy:
    HOME.mkdir(exist_ok=True)
    venv.create(HOME / "venv", with_pip=True)
    run([VENV_PY, "-m", "pip", "install", "-q", "--disable-pip-version-check", "numpy"])
if args.local and not whisper:
    run([VENV_PY, "-m", "pip", "install", "-q", "--disable-pip-version-check", "faster-whisper==1.2.1"])
    if os.name == "nt" and shutil.which("nvidia-smi"):  # makes the transcription many times faster
        subprocess.run([VENV_PY, "-m", "pip", "install", "-q", "--disable-pip-version-check", "nvidia-cublas-cu12", "nvidia-cudnn-cu12>=9,<10"])
if not ENV_FILE.exists():
    HOME.mkdir(exist_ok=True)
    ENV_FILE.write_text("ELEVENLABS_API_KEY=\n", encoding="utf-8")
if key or whisper or args.local:
    print("\nReady.")
else:
    print(f"\nAlmost ready. For captions the person puts an ElevenLabs key in {ENV_FILE}, after ELEVENLABS_API_KEY=")
    print("Keys: https://elevenlabs.io/app/settings/api-keys (permissions: Speech to Text, and Sound Effects for making sounds)")
if args.local and not whisper:
    print("The first transcription downloads a speech model of about 1.6 GB, once.")

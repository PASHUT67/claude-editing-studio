"""Check the computer and install what the studio needs.

  python setup.py --check   only report
  python setup.py           install the engine and the transcription environment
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
    whisper = VENV_PY.exists() and subprocess.run([str(VENV_PY), "-c", "import faster_whisper"], capture_output=True).returncode == 0
    print(f"{'ok     ' if whisper else 'MISSING'} Whisper environment")
    print(f"{'ok     ' if eleven_key() else 'optional'} ElevenLabs key for sound effects{'' if eleven_key() else f', goes in {ENV_FILE}'}")
    return missing, engine, whisper


ap = argparse.ArgumentParser()
ap.add_argument("--check", action="store_true")
args = ap.parse_args()

missing, engine, whisper = status()
if missing:
    print("\nInstall these first, open a new terminal, and run setup again:")
    for cmd in missing:
        print("  " + cmd)
if args.check or missing:
    sys.exit(0 if not missing and engine and whisper else 2)

if not engine:
    run([shutil.which("npm"), "install", "--no-audit", "--no-fund"], cwd=ENGINE)
    run([shutil.which("node"), ENGINE / "node_modules/@remotion/cli/remotion-cli.js", "browser", "ensure"], cwd=ENGINE)
if not whisper:
    HOME.mkdir(exist_ok=True)
    venv.create(HOME / "venv", with_pip=True)
    run([VENV_PY, "-m", "pip", "install", "-q", "--disable-pip-version-check", "faster-whisper==1.2.1", "numpy"])
    if os.name == "nt" and shutil.which("nvidia-smi"):  # makes the transcription many times faster
        subprocess.run([VENV_PY, "-m", "pip", "install", "-q", "--disable-pip-version-check", "nvidia-cublas-cu12", "nvidia-cudnn-cu12>=9,<10"])
if not ENV_FILE.exists():
    HOME.mkdir(exist_ok=True)
    ENV_FILE.write_text("ELEVENLABS_API_KEY=\n", encoding="utf-8")
print("\nReady. The first transcription downloads a speech model of about 1.6 GB, once.")

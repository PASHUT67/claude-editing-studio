"""Sound effects from ElevenLabs.

  python sounds.py --check                                is a key set, and which sounds are ready
  python sounds.py --pack                                 make every sound in styles/sounds.json that is missing
  python sounds.py --pack --only impact,whoosh --redo     make these again
  python sounds.py "a metal door slams" --seconds 1.2     make one sound and print its file

The key is read from ELEVENLABS_API_KEY or from ~/.editing-studio/.env. The person puts it there, never you.
"""
import argparse
import shutil

from common import ENV_FILE, HOME, SKILL, die, eleven_key, find_sound, make_sound, read_json

ap = argparse.ArgumentParser()
ap.add_argument("prompt", nargs="?")
ap.add_argument("--seconds", type=float)
ap.add_argument("--check", action="store_true")
ap.add_argument("--pack", action="store_true")
ap.add_argument("--only", default="")
ap.add_argument("--redo", action="store_true")
a = ap.parse_args()

pack = read_json(SKILL / "styles" / "sounds.json")
if a.pack:
    only = [n for n in a.only.split(",") if n] or list(pack)
    unknown = set(only) - set(pack)
    if unknown:
        die(f"not in sounds.json: {', '.join(sorted(unknown))}")
    todo = [n for n in only if a.redo or not find_sound(n)]
    print(f"{len(todo)} sounds, about {round(sum(pack[n]['seconds'] for n in todo) * 40)} ElevenLabs credits")
    (HOME / "sfx").mkdir(parents=True, exist_ok=True)
    for n in todo:
        f = make_sound(pack[n]["prompt"], pack[n]["seconds"], redo=a.redo)
        for old in (HOME / "sfx").glob(f"{n}.*"):
            old.rename(old.with_name(old.name + ".old")) if not old.name.endswith(".old") else None
        shutil.copy2(f, HOME / "sfx" / f"{n}.wav")
        print(f"ok {n}", flush=True)
elif a.prompt:
    print(make_sound(a.prompt, a.seconds, redo=a.redo))
else:
    print("ElevenLabs key:", "set" if eleven_key() else f"MISSING. The person adds it to {ENV_FILE} as ELEVENLABS_API_KEY=...")
    for n in pack:
        print(f"{'ready  ' if find_sound(n) else 'missing'} {n}")

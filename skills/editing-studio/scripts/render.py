"""Render an edit.json to MP4.

  python render.py edit.json --out final.mp4        full quality
  python render.py edit.json --out test.mp4 --draft half size, 30 fps, much faster
  python render.py edit.json --out part.mp4 --from 4 --to 8
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

from common import ENGINE, HYPERFRAMES, SKILL, die, find_sound, load_style, loudest, make_sound, merge, probe, read_json, run, tool, words_file, write_json

ap = argparse.ArgumentParser()
ap.add_argument("edit")
ap.add_argument("--out", default="final.mp4")
ap.add_argument("--draft", action="store_true")
ap.add_argument("--from", dest="start", type=float)
ap.add_argument("--to", dest="end", type=float)
ap.add_argument("--concurrency")
a = ap.parse_args()

path = Path(a.edit).resolve()
base = path.parent
edit = read_json(path)
style = load_style(edit["style"])
fps = 30 if a.draft else edit.get("fps", style["fps"])
width, height = edit.get("width", 1080), edit.get("height", 1920)
build = base / ".studio" / path.stem
public = build / "public"
public.mkdir(parents=True, exist_ok=True)
used, probes = set(), {}


def source(p):
    f = (base / p).resolve()
    if not f.exists():
        die(f"file not found: {f}")
    return f


def publish(f):
    """Put a file where Remotion can serve it, under a name without spaces or Hebrew letters."""
    st = f.stat()
    name = hashlib.sha1(f"{f}{st.st_size}{st.st_mtime_ns}".encode()).hexdigest()[:12] + f.suffix.lower()
    target = public / name
    if not target.exists():
        try:
            os.link(f, target)
        except OSError:  # another drive
            shutil.copy2(f, target)
    used.add(name)
    return name


def info(f):
    if f not in probes:
        probes[f] = probe(f)
    return probes[f]


def spans_of(f):
    """The parts of a file that the edit uses, joined where they are close to each other."""
    got = sorted((c["in"], c["out"]) for c in listed if source(c.get("src", edit.get("src"))) == f)
    out = []
    for s, e in got:
        if out and s - out[-1][1] < 1.5:
            out[-1][1] = max(out[-1][1], e)
        else:
            out.append([s, e])
    return [(round(max(0, s - 0.25), 3), round(e + 0.25, 3)) for s, e in out]


def ready(f, at):
    """A small, plain H.264 file with the moment `at` in it, and where in the source it starts.
    Long recordings, HEVC, HDR and turned phone video are slow or wrong in the browser that renders."""
    m = info(f)
    if m["codec"] == "h264" and m["pix"] in ("yuv420p", "yuvj420p") and not m["hdr"] and not m["turned"] \
            and m["duration"] < 120 and max(m["w"], m["h"]) <= 2560:
        return f, 0
    lo, hi = next(s for s in spans_of(f) if s[0] <= at < s[1])
    st = f.stat()
    key = hashlib.sha1(f"{f}{st.st_size}{st.st_mtime_ns}{lo}{hi}".encode()).hexdigest()[:12]
    done = base / ".studio" / "cuts" / f"{key}.mp4"
    if not done.exists():
        done.parent.mkdir(parents=True, exist_ok=True)
        print(f"preparing {lo:.1f}-{hi:.1f} of {f.name}", flush=True)
        k = min(1, 2560 / max(m["w"], m["h"]))
        vf = [f"scale={round(m['w'] * k / 2) * 2}:{round(m['h'] * k / 2) * 2}"]
        if m["hdr"]:
            if " zscale " in subprocess.run([tool("ffmpeg"), "-hide_banner", "-filters"], capture_output=True, text=True).stdout:
                vf.append("zscale=t=linear:npl=203,format=gbrpf32le,zscale=p=bt709,tonemap=mobius:desat=0,zscale=t=bt709:m=bt709:r=tv")
            else:
                print("WARNING: this is HDR video and this FFmpeg cannot convert it (no zscale). Colors may look pale.")
        rate = min(60, round(m["fps"] * 1001 / 1000) if abs(m["fps"] - round(m["fps"])) < 0.05 else round(m["fps"]) or 30)
        part = done.with_suffix(".part.mp4")
        run([tool("ffmpeg"), "-v", "error", "-y", "-ss", lo, "-t", round(hi - lo, 3), "-i", f, "-map", "0:v:0", "-map", "0:a:0?",
             "-vf", ",".join([*vf, "format=yuv420p"]), "-fps_mode", "cfr", "-r", rate, "-c:v", "libx264", "-preset", "veryfast",
             "-crf", "16", "-g", "15", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
             "-c:a", "aac", "-b:a", "320k", "-ac", "2", part])
        part.replace(done)
    return done, lo


def loudness(f, start=0, end=None):
    """Integrated loudness in LUFS, or None for silence."""
    cmd = [tool("ffmpeg"), "-hide_banner", "-nostats", "-ss", start, *(["-to", end] if end else []), "-i", f,
           "-vn", "-af", "ebur128", "-f", "null", os.devnull]
    log = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    found = re.findall(r"I:\s+(-?[\d.]+) LUFS", log)
    return float(found[-1]) if found and float(found[-1]) > -60 else None


# --- clips ---------------------------------------------------------------
clips, flashes, smears, spoken, pos = [], [], [], [], 0.0
crop = None if edit.get("split") else edit.get("crop")
listed = list(edit["clips"])
card = edit.get("endCard")
if card:  # hold a frame of the last clip while the music plays alone
    tail = {**listed[-1], **{k: v for k, v in card.items() if k in ("src", "crop", "full", "grade")}}
    at = card.get("at", tail["out"] - 0.1)
    listed.append({**tail, "in": at, "out": at + 0.05, "hold": card.get("duration", 3), "zoom": [1, 1], "flash": 0,
                   "smear": True, "effects": [], "ramp": None, "speed": 1, "captions": False})
for n, c in enumerate(listed, 1):
    c = {**style["clip"], **c}
    f = source(c.get("src", edit.get("src")))
    m = info(f)
    if not m["w"]:
        die(f"clip {n}: {f.name} has no picture")
    if not 0 <= c["in"] < c["out"] <= m["duration"] + 0.1:
        die(f"clip {n}: in/out {c['in']}-{c['out']} is outside {f.name}, which is {m['duration']:.2f}s long")
    ramp, speed = c.get("ramp"), c.get("speed", 1)
    length = (c["out"] - c["in"]) / (sum(ramp) / 2 if ramp else speed)
    if c.get("hold"):
        length = c["hold"]
    cutfile, offset = ready(f, c["in"])
    clips.append({
        "src": publish(cutfile), "start": pos, "duration": length, "in": round(c["in"] - offset, 3), "speed": speed, "ramp": ramp,
        "srcW": m["w"], "srcH": m["h"], "crop": c.get("crop", crop), "zoom": c.get("zoom", [1, 1]),
        "zoomEase": c["zoomEase"], "focus": c["focus"], "rotate": c.get("rotate", 0), "grade": c["grade"],
        "colorPop": c.get("colorPop"), "effects": c.get("effects", []),
        "volume": c.get("volume", 1) if m["audio"] and not c.get("hold") else 0,
        "freeze": bool(c.get("hold")), "full": bool(c.get("full")),
    })
    if c.get("flash"):
        warm = c["flash"] == "warm"
        flashes.append({"at": pos, "strength": 1 if warm else float(c["flash"]), "warm": warm})
    if c.get("smear"):
        smears.append(pos)
    if words_file(f).exists() and not ramp and c.get("captions", True):
        for w in read_json(words_file(f))["words"]:
            if c["in"] <= (w["start"] + w["end"]) / 2 < c["out"]:  # most of the word is heard in this clip
                spoken.append({**w, "said": (str(f), w["start"]), "start": pos + (max(w["start"], c["in"]) - c["in"]) / speed,
                               "end": pos + (min(w["end"], c["out"]) - c["in"]) / speed})
    pos += length
total = pos

# --- captions ------------------------------------------------------------
cs = merge(style["captions"], edit.get("captionStyle", {}))


def lines_of(words):
    if cs["maxLines"] == 1:
        return [words]
    first, chars = [], 0
    for w in words:
        if first and chars + len(w["text"]) > cs["lineChars"]:
            break
        first.append(w)
        chars += len(w["text"]) + 1
    rest = words[len(first):]
    return [first, rest] if rest else [first]


LINKS = set("""את עם של על גם כי אני זה זאת לא הוא היא אבל או אם כל רק עד אל יש אין מה איך הכי יותר ואז כמו בלי אחרי לפני בין
the a an of to and in on at for with my your his her is are i you we but or if so very not no this that""".split())
groups = []
for w in spoken:
    g = groups[-1] if groups else None
    full = g and (len(g) >= cs["maxWords"] or sum(len(x["text"]) + 1 for x in g) + len(w["text"]) > cs["maxChars"])
    here, before = w["said"], g[-1]["said"] if g else w["said"]
    jump = here[0] != before[0] or not 0 <= here[1] - before[1] < 2.5  # another part of the recording: never one sentence
    if (not g or jump or w.get("break") or w["start"] - g[-1]["end"] > 0.45 or w.get("speaker") != g[-1].get("speaker")
            or (re.search(r"[.!?…,]$", g[-1]["text"]) and w["start"] - g[0]["start"] > 0.5)):
        groups.append([w])
    elif full:  # a small word belongs with what comes after it: "bought the / white one" and not "bought / the"
        small = len(g) > 1 and g[-1]["text"].lower() in LINKS and len(g[-1]["text"]) + 1 + len(w["text"]) <= cs["maxChars"]
        groups.append([g.pop(), w] if small else [w])
    else:
        g.append(w)
for p, g in zip(groups, groups[1:]):  # do not leave the last word of a sentence alone
    if (len(g) == 1 and len(p) > 2 and 0 <= g[0]["said"][1] - p[-1]["said"][1] < 2.5 and g[0]["start"] - p[-1]["end"] < 0.45 and g[0].get("speaker") == p[-1].get("speaker")
            and not g[0].get("break") and not re.search(r"[.!?…,]$", p[-1]["text"])):
        g.insert(0, p.pop())
hand = [(c["at"], c["at"] + c["duration"]) for c in edit.get("captions", [])]
groups = [g for g in groups if not any(s < g[-1]["end"] and g[0]["start"] < e for s, e in hand)]  # one text at a time
captions = []
for i, g in enumerate(groups):
    text = " ".join(w["text"] for w in g)
    after = groups[i + 1][0]["start"] if i + 1 < len(groups) else total
    who = str(g[0].get("speaker", 1))
    colors = cs["colors"]
    clean = [{"text": re.sub(r"[.,]+$", "", w["text"]), "start": w["start"], "end": w["end"]} for w in g]
    captions.append({
        "start": g[0]["start"], "end": min(after, g[-1]["end"] + 0.5), "lines": lines_of(clean),
        "color": cs.get("speakers", {}).get(who) or colors[i % len(colors)],
        "big": bool(cs["bigWords"] and re.search(cs["bigWords"], text, re.I)),
    })
for c in edit.get("captions", []):  # text written by hand, on top of the transcript
    ws = [{"text": t, "start": c["at"], "end": c["at"] + c["duration"]} for t in c["text"].split()]
    captions.append({"start": c["at"], "end": c["at"] + c["duration"], "lines": lines_of(ws),
                     "color": c.get("color", cs["colors"][0]), "big": c.get("big", False)})

captions.sort(key=lambda c: c["start"])
if cs["mode"] == "neon":
    # Hand over from one phrase to the next: the old one starts to wipe just before the new one is said, and no new
    # word shows before the old phrase is gone. EXIT is the wipe time in Captions.tsx.
    EXIT, free = 0.22, 0.0
    for i, c in enumerate(captions):
        ws = [w for line in c["lines"] for w in line]
        after = captions[i + 1]["start"] if i + 1 < len(captions) else None
        spoken_end = c["end"]
        for w in ws:
            w["start"] = round(max(free, w["start"] - 0.06), 3)
            free = w["start"] + 0.04  # two words never pop up in the same frame
        c["start"] = ws[0]["start"]
        c["end"] = round(max(ws[-1]["start"] + 0.12, min(spoken_end, after - 0.18) if after is not None else spoken_end), 3)
        for w in ws:
            w["fade"] = round(max(0.1, min(0.24, c["end"] + 0.06 - w["start"])), 3)
        free = round(c["end"] + EXIT, 3)


# --- look for mistakes before spending time on the picture ---
def where(c):
    return f"{c['start']:.2f}s \"{' '.join(w['text'] for l in c['lines'] for w in l)}\""


for p, n in zip(captions, captions[1:]):
    if n["start"] < p["end"] - 0.001:
        if cs["mode"] == "neon" or n["start"] <= p["start"]:
            die(f"two captions at the same time: {where(p)} and {where(n)}")
        p["end"] = n["start"]
for c in captions:
    wide = max(sum(len(w["text"]) + 1 for w in l) for l in c["lines"]) * cs["size"] * (cs["bigScale"] if c["big"] else 1) * 0.56
    if wide > width * 0.94:
        print(f"CHECK caption too wide for the picture: {where(c)}")
    if c["end"] - c["start"] < 0.2:
        print(f"CHECK caption is only {c['end'] - c['start']:.2f}s on the screen: {where(c)}")
for p, n in zip(clips, clips[1:]):
    if n["duration"] < 0.25:
        print(f"CHECK clip of only {n['duration']:.2f}s at {n['start']:.2f}s looks like a mistake")


# --- graphics, music, sounds ---------------------------------------------
def hyperframes(o):
    """Render a Hyperframes composition to a video with transparency. Cached until it changes."""
    name = o["template"]
    folder = SKILL / "hyperframes" / name
    if not folder.exists():
        folder = source(name)
    content = b"".join(p.read_bytes() for p in sorted(folder.rglob("*")) if p.is_file())
    variables = json.dumps(o.get("vars", {}), ensure_ascii=False, sort_keys=True)
    key = hashlib.sha1(content + variables.encode() + str(fps).encode()).hexdigest()[:12]
    done = base / ".studio" / "graphics" / f"{folder.name}-{key}.mov"
    if not done.exists():
        done.parent.mkdir(parents=True, exist_ok=True)
        work = build / f"hf-{key}"
        shutil.copytree(folder, work, dirs_exist_ok=True)
        (work / "vars.json").write_text(variables, encoding="utf-8")
        env = {**os.environ, "HYPERFRAMES_NO_TELEMETRY": "1", "DO_NOT_TRACK": "1", "CI": "1"}
        run([tool("npx"), "--yes", HYPERFRAMES, "render", "--format", "mov", "--fps", str(fps), "--quiet",
             "--variables-file", "vars.json", "-o", str(done)], cwd=work, env=env)
    return done


overlays = []
for o in edit.get("overlays", []):
    o = {"x": 0.5, "y": 0.5, "scale": 1, "duration": 1.3, **o}
    if o["type"] == "hyperframes":
        f = hyperframes(o)
        o = {**o, "type": "video", "src": publish(f), "duration": min(o["duration"], info(f)["duration"])}
    elif o.get("src"):
        o["src"] = publish(source(o["src"]))
    overlays.append({k: v for k, v in o.items() if k not in ("template", "vars")})

if card and card.get("sticker"):
    overlays.append({"type": "image", "src": publish(source(card["sticker"])), "at": clips[-1]["start"], "still": True,
                     "duration": clips[-1]["duration"], "x": 0.5, "y": card.get("y", 0.585), "scale": 1})

sfx = []
for s in edit.get("sfx", []):
    if s.get("src"):
        f = source(s["src"])
    elif s.get("prompt"):
        f = make_sound(s["prompt"], s.get("seconds"))
    else:  # the creator's own sound, or the ElevenLabs one, wins over the built-in one
        f = find_sound(s["name"]) or SKILL / "engine" / "sfx" / f"{s['name']}.wav"
        if not f.exists():
            die(f"no sound called {s['name']}. Run sounds.py --check")
    at = s["at"] - (loudest(f) if s.get("hit") else 0)  # "hit" puts the strongest moment on the time
    sfx.append({"src": publish(f), "at": round(max(0, at), 3), "volume": s.get("volume", 0.55)})

music = None
if edit.get("music"):
    m = {**style.get("music", {}), "start": 0, **edit["music"]}
    f = source(m["src"])
    if "volume" in edit["music"] or "under" not in m:
        volume = m["volume"]
    else:  # sit a fixed distance under the voice, however loud the two files are
        voice = loudness(source(edit.get("src") or listed[0]["src"]), min(c["in"] for c in listed), max(c["out"] for c in listed))
        song = loudness(f, m["start"], m["start"] + total)
        volume = round(min(1, 10 ** (((voice or -20) - m["under"] - (song or -14)) / 20)), 3)
    music = {"src": publish(f), "volume": volume, "duck": m["duck"], "start": m["start"]}
split = None
if edit.get("split"):
    split = merge(style.get("split", {}), edit["split"])
    if split.get("badge"):
        split["badge"] = publish(source(split["badge"]))

props = {"width": width, "height": height, "fps": fps, "duration": total, "clips": clips, "flashes": flashes, "smears": smears,
         "captions": captions, "captionStyle": cs, "overlays": overlays, "split": split, "music": music, "sfx": sfx}
props = {k: v for k, v in props.items() if v is not None}
props["clips"] = [{k: v for k, v in c.items() if v is not None} for c in clips]
write_json(build / "props.json", props)
for old in public.iterdir():
    if old.name not in used:
        old.unlink()

# --- render, then set the loudness ----------------------------------------
cli = ENGINE / "node_modules" / "@remotion" / "cli" / "remotion-cli.js"
if not cli.exists():
    die("the engine is not installed. Run: python scripts/setup.py")
raw = build / "raw.mp4"
cmd = [tool("node"), cli, "render", "src/index.ts", "Edit", raw, f"--props={build / 'props.json'}",
       f"--public-dir={public}", "--log=error", "--crf=18", "--color-space=bt709", "--pixel-format=yuv420p"]
if a.draft:
    cmd.append("--scale=0.5")
# Remotion's own default is about half as fast; more than 8 browser tabs gained nothing in our tests.
cmd.append(f"--concurrency={a.concurrency or max(1, min(8, (os.cpu_count() or 2) // 2))}")
if a.start is not None or a.end is not None:
    first, last = round((a.start or 0) * fps), round(min(a.end or total, total) * fps) - 1
    cmd.append(f"--frames={first}-{last}")
print(f"rendering {total:.1f}s, {len(clips)} clips, {len(captions)} captions...", flush=True)
run(cmd, cwd=ENGINE)

out = Path(a.out).resolve()
out.parent.mkdir(parents=True, exist_ok=True)
# One fixed gain for the whole video. A moving gain would pump the music up in every pause.
now = loudness(raw)
gain = style["loudness"] - now if now is not None else 0
run([tool("ffmpeg"), "-v", "error", "-y", "-i", raw, "-c:v", "copy", "-af",
     f"volume={gain:.2f}dB,alimiter=limit=0.84:level=0:attack=2:release=60", "-ar", "48000", "-c:a", "aac", "-b:a", "256k",
     "-movflags", "+faststart", out])
print(out)

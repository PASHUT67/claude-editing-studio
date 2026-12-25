"""Turn raw footage and its transcript into a first edit.json, following a style.

  python draft.py VIDEO --style shorts --out edit.json [--start S --end S] [--music SONG]
  python draft.py VIDEO --style edit --facecam x,y,w,h --gameplay x,y,w,h [--badge IMG]

  python draft.py VIDEO --finished ...                 the video is already edited: keep its cuts, sound and flashes

  python draft.py VIDEO --keep 312.4-318,40-52.5,700-704!      a long recording: only these parts, in this order.
                                                       ! keeps a part whole, for a silent moment worth seeing

Boxes are fractions of the source picture, 0..1. The result is a starting point: improve it by hand.
"""
import argparse
import array
import math
import os
import re
import subprocess
from pathlib import Path

from common import die, find_sound, load_style, probe, read_json, tool, words_file, write_json

ap = argparse.ArgumentParser()
ap.add_argument("video")
ap.add_argument("--style", default="shorts")
ap.add_argument("--out", default="edit.json")
ap.add_argument("--start", type=float, default=0)
ap.add_argument("--end", type=float)
ap.add_argument("--music")
ap.add_argument("--crop")
ap.add_argument("--facecam")
ap.add_argument("--gameplay")
ap.add_argument("--badge")
ap.add_argument("--keep-silence", action="store_true")
ap.add_argument("--finished", action="store_true")
ap.add_argument("--keep", help="parts of the source, in the order of the video")
ap.add_argument("--topics", help="times in the source where a new subject starts, like 4.5,15.2: each gets a flash")
ap.add_argument("--sticker", help="picture for the end card, which comes with --music")
a = ap.parse_args()
if a.finished and a.music:
    die("a finished edit has its own music. Adding a second track on top is always wrong.")

style = load_style(a.style)
info = probe(a.video)
end = min(a.end or info["duration"], info["duration"])
out = Path(a.out).resolve()
rel = lambda p: Path(os.path.relpath(Path(p).resolve(), out.parent)).as_posix() if Path(p).resolve().drive == out.drive else str(Path(p).resolve())
box = lambda s: dict(zip("xywh", (float(v) for v in s.split(","))))

wf = words_file(a.video)
words = [w for w in read_json(wf)["words"] if w["end"] > a.start and w["start"] < end] if wf.exists() else []
if not words:
    print("note: no transcript, so no captions and no silence cuts. Run transcribe.py first if someone speaks.")



def bed():
    """How far the sound between the words lies under the words, in dB. None when there is too little to tell."""
    rate = 8000
    raw = subprocess.run([tool("ffmpeg"), "-v", "error", "-ss", str(a.start), "-t", str(min(end - a.start, 240)), "-i", a.video,
                          "-vn", "-ac", "1", "-ar", str(rate), "-f", "s16le", "-"], capture_output=True).stdout
    x = array.array("h", raw[:len(raw) // 2 * 2])

    def level(s, e):
        part = x[max(0, int((s - a.start) * rate)):max(0, int((e - a.start) * rate))]
        return 10 * math.log10(sum(v * v for v in part) / len(part) + 1) if len(part) > 400 else None

    talk = sorted(v for w in words if (v := level(w["start"], w["end"])) is not None)
    rest = sorted(v for p, n in zip(words, words[1:]) if n["start"] - p["end"] > 0.3
                  and (v := level(p["end"] + 0.1, n["start"] - 0.05)) is not None)
    return talk[len(talk) // 2] - rest[len(rest) // 2] if len(rest) > 2 else None


under = bed() if words and info["audio"] else None
print("sound between the words:", f"{under:.0f} dB under the voice" if under is not None else "too few pauses to measure, listen for music")
if under is not None and under < 25:
    print(f"WARNING: there is already sound under the voice ({under:.0f} dB below it): music or game sound. "
          "If it is music, add no other music. Not sure? Ask.")
if not a.finished and info["h"] > info["w"]:
    print("WARNING: this video is vertical. If it is an edit that is already finished, draft it again with --finished.")

# 1. Jump cuts: drop the silences between phrases.
pad = style["cutPad"]


def talk_only(a_, b_):
    spans = []
    for w in words:
        if not a_ <= (w["start"] + w["end"]) / 2 < b_:
            continue
        s, e = max(0, w["start"] - pad), min(info["duration"], w["end"] + pad)  # whole words, also at the edges
        if spans and w["start"] - spans[-1][1] + pad < style["cutGap"]:
            spans[-1][1] = max(e, spans[-1][1])
        else:
            spans.append([max(s, spans[-1][1]) if spans else s, e])
    return spans or [[a_, b_]]


parts = []
for p in (a.keep or f"{a.start}-{end}").split(","):
    m = re.fullmatch(r"\s*([\d.]+)-([\d.]+)(!?)\s*", p)
    if not m or not 0 <= float(m[1]) < float(m[2]) <= info["duration"] + 0.1:
        die(f"--keep: '{p}' is not a part like 12.5-18 inside a video of {info['duration']:.1f}s")
    parts.append((float(m[1]), min(float(m[2]), info["duration"]), bool(m[3])))
spans = []
for s, e, whole in parts:
    spans += [[s, e]] if whole or a.keep_silence or a.finished or not words else talk_only(s, e)

# A long stretch of speech gets extra cuts, preferably between sentences, so the framing keeps changing.
longest = style.get("maxClip")
if longest and words and not a.finished:
    pieces = []
    for s, e in spans:
        while e - s > longest:
            inside = [(i, w["start"]) for i, w in enumerate(words) if s + 1 < w["start"] <= s + longest and e - w["start"] > 0.7]
            if not inside:
                break
            ends = [t for i, t in inside if re.search(r"[.!?,…]$", words[i - 1]["text"])]
            cut = round((ends or [t for _, t in inside])[-1] - 0.03, 3)
            pieces.append([s, cut])
            s = cut
        pieces.append([s, e])
    spans = pieces

if a.finished:
    style.update(zooms=[[1, 1]], hook=[], opening=None, cutFlash=None, triggers=[], sfx={}, music={})
zooms = style["zooms"]
clips = [{"in": round(s, 3), "out": round(e, 3), "zoom": zooms[i % len(zooms)]} for i, (s, e) in enumerate(spans)]


def split(t):
    """Cut the timeline at t and return the index of the clip that starts there."""
    pos = 0
    for i, c in enumerate(clips):
        length = c["out"] - c["in"]
        if abs(t - pos) < 0.12:
            return i
        if pos < t < pos + length - 0.12:
            at = round(c["in"] + t - pos, 3)
            z0, z1 = c["zoom"]
            zm = round(z0 + (z1 - z0) * (t - pos) / length, 3)
            clips[i:i + 1] = [{**c, "out": at, "zoom": [z0, zm]}, {**c, "in": at, "zoom": [zm, z1]}]
            return i + 1
        pos += length
    return len(clips)


total = lambda: sum(c["out"] - c["in"] for c in clips)

# 2. The hook: tight inserts in the first seconds. Skipped on very short pieces.
for h in style.get("hook", []):
    if h["at"] + h.get("length", 0) + 0.5 < total():
        i = split(h["at"])
        j = split(h["at"] + h["length"]) if h.get("length") else i + 1
        for c in clips[i:j]:
            c.update({k: v for k, v in h.items() if k not in ("at", "length", "flash")})
        if h.get("flash") and i < j:
            clips[i]["flash"] = h["flash"]
if style.get("opening"):
    clips[0].update(style["opening"])
if style.get("cutFlash"):
    for c in clips[1:]:
        c["flash"] = style["cutFlash"]

# A new subject starts with a flash. Which moments those are is a choice: read the transcript and pick them.
if a.topics:
    for at in sorted(float(v) for v in a.topics.split(",")):
        pos = 0
        for c in clips:
            if c["in"] - 1.5 < at < c["out"]:
                i = split(pos + (at - c["in"] if at - c["in"] > 0.4 else 0))  # a cut just before the first word is the place
                if 0 < i < len(clips):
                    clips[i]["flash"] = style.get("topicFlash", 1)
                break
            pos += c["out"] - c["in"]
elif style.get("topicFlash") and words and not a.finished:
    turn = re.compile(r"^(אוקיי|אוקי|טוב|עכשיו|אבל|ואז|פתאום|רגע|בואו|okay|so|now|but|then|wait)\W*$", re.I)
    maybe = [w for p, w in zip(words, words[1:]) if w["start"] - p["end"] > 0.6 or (turn.match(w["text"]) and re.search(r"[.!?]$", p["text"]))]
    print("possible new subjects:", ", ".join(f"{w['start']:.2f} ({w['text']})" for w in maybe) or "none found",
          "\n  read the transcript, choose one to three real ones, and draft again with --topics")

# Cuts that fall close together leave slivers. Give each one to the neighbour it continues.
i = 0
while i < len(clips):
    c, p, n = clips[i], clips[i - 1] if i else None, clips[i + 1] if i + 1 < len(clips) else None
    if c["out"] - c["in"] < 0.3 and len(clips) > 1:
        if p and abs(p["out"] - c["in"]) < 0.01 and not c.get("flash"):
            p["out"] = c["out"]
            del clips[i]
            continue
        if n and abs(c["out"] - n["in"]) < 0.01:
            n["in"] = c["in"]
            n.update({"flash": c["flash"]} if c.get("flash") else {})
            del clips[i]
            continue
    i += 1

# 3. Words that call for a graphic, and the sounds that go with every effect.
overlays, sfx, names, pos = [], [], style.get("sfx", {}), 0
last, silent = {}, set()


def sounds(kind, at, stretch=1):
    for s in names.get(kind, []):
        if style.get("ownSoundsOnly") and not find_sound(s["name"]):
            silent.add(s["name"])
            continue
        sfx.append({"name": s["name"], "at": round(max(0, at + s.get("offset", 0) * stretch), 2), "volume": s.get("volume", 0.55), **({"hit": True} if s.get("hit") else {})})


for c in clips:
    kinds = (["flash"] if c.get("flash") else []) + c.get("effects", [])
    for k in kinds:
        sounds(k, pos)
    for w in words:
        if c["in"] <= w["start"] < c["out"]:
            t = pos + w["start"] - c["in"]
            for n, tr in enumerate(style.get("triggers", [])):
                count, prev = last.get(n, (0, -999))
                if re.search(tr["match"], w["text"], re.I) and count < tr["max"] and t - prev >= tr["every"]:
                    last[n] = (count + 1, t)
                    o = {**tr["overlay"], "at": round(max(0, t - tr.get("lead", 0)), 2)}
                    p = overlays[-1] if overlays else None
                    if p and o["at"] < p["at"] + p["duration"]:  # one graphic at a time
                        p["duration"] = round(max(0.7, o["at"] - p["at"]), 2)
                        o["at"] = max(o["at"], round(p["at"] + p["duration"], 2))
                    overlays.append(o)
    pos += c["out"] - c["in"]

for o in overlays:
    full = o["duration"]
    if o["type"] == "subscribe":  # the press comes at 45 percent, so a shorter button is pressed sooner
        o["duration"] = round(min(full, max(0.6, total() - o["at"])), 2)
    sounds(o["type"], o["at"], o["duration"] / full)
sfx.sort(key=lambda s: s["at"])

edit = {"style": a.style, "src": rel(a.video), "clips": clips, "overlays": overlays, "sfx": sfx}
if a.crop:
    edit["crop"] = box(a.crop)
if "split" in style:
    if not (a.facecam and a.gameplay):
        die("this style needs --facecam and --gameplay. Look at a frame of the video and measure the two areas.")
    edit["split"] = {"facecam": box(a.facecam), "gameplay": box(a.gameplay)}
    if a.badge:
        edit["split"]["badge"] = rel(a.badge)
if a.music:
    edit["music"] = {"src": rel(a.music), "start": 0}
    if style.get("endCard"):
        edit["endCard"] = dict(style["endCard"])
        if a.sticker:
            edit["endCard"]["sticker"] = rel(a.sticker)
if edit.get("endCard"):
    sounds("endCard", total())
if silent:
    print(f"no sounds placed for: {', '.join(sorted(silent))}. Make them once with sounds.py --pack (ElevenLabs key needed).")
write_json(out, edit)
pos, blind = 0, []
for c in clips:
    if c.get("grade") == "bw":
        blind.append(f"{pos:.1f}")
    pos += c["out"] - c["in"]
if blind:
    print("AIM THESE: the black and white inserts at", ", ".join(blind), "were placed without looking. Set focus and zoom on a real face or object, or remove them.")
print(f"{len(clips)} clips, {total():.1f}s, {len(overlays)} graphics, {len(sfx)} sounds -> {out}")
if style.get("maxLength") and total() > style["maxLength"] and not a.finished:
    print(f"TOO LONG: a {a.style} video is up to {style['maxLength']}s. Read the transcript, choose the best parts, and draft again with --keep.")

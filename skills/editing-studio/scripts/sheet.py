"""Frames of a video on one timestamped picture, to look at an edit:

  python sheet.py VIDEO --out sheet.jpg [--fps 2] [--start 0] [--end 10]

For a long recording use --fps 0.2, one frame in 5 seconds: that reads only key frames and is fast.
One sheet holds 28 frames; longer ranges make sheet_01.jpg, sheet_02.jpg and so on.
"""
import argparse
from pathlib import Path

from common import probe, run, tool

ap = argparse.ArgumentParser()
ap.add_argument("video")
ap.add_argument("--out", default="sheet.jpg")
ap.add_argument("--fps", type=float, default=2)
ap.add_argument("--start", type=float, default=0)
ap.add_argument("--end", type=float)
a = ap.parse_args()

m = probe(a.video)
end = min(a.end or m["duration"], m["duration"])
count = max(1, round((end - a.start) * a.fps))
out = Path(a.out)
many = count > 28
rows = 4 if many else -(-count // 7)
target = out.with_name(f"{out.stem}_%02d{out.suffix}") if many else out
# FFmpeg on Windows and macOS often has no font configuration, so name a font file there.
fonts = [Path("C:/Windows/Fonts/arial.ttf"), Path("/System/Library/Fonts/Supplemental/Arial.ttf")]
font = next(("fontfile='" + p.as_posix().replace(":", "\\:") + "':" for p in fonts if p.exists()), "")
width = 270 if m["h"] > m["w"] else 400
run([tool("ffmpeg"), "-v", "error", "-y", *(["-skip_frame", "nokey"] if a.fps <= 0.5 else []), "-ss", a.start, "-t", end - a.start, "-i", a.video, "-vf",
     f"fps={a.fps},scale={width}:-2,drawtext={font}text='%{{pts\\:hms\\:{a.start}}}':fontsize=20:fontcolor=yellow:box=1:boxcolor=black:x=4:y=4,tile=7x{rows}",
     *([] if many else ["-frames:v", "1"]), target])
print(target)

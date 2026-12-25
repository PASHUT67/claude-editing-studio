"""Download a video or its audio with yt-dlp:  python fetch.py URL [--out DIR] [--audio] [--name NAME]"""
import argparse
import subprocess

from common import die, tool

ap = argparse.ArgumentParser()
ap.add_argument("url")
ap.add_argument("--out", default="media")
ap.add_argument("--name", default="%(id)s")
ap.add_argument("--audio", action="store_true")
a = ap.parse_args()

cmd = [tool("yt-dlp"), "--no-playlist", "--no-warnings", "-q", "--js-runtimes", "node", "--print", "after_move:filepath", "-P", a.out, "-o", f"{a.name}.%(ext)s"]
cmd += ["-x", "--audio-format", "m4a"] if a.audio else ["-f", "bv*[height<=2160]+ba/b", "--merge-output-format", "mp4"]
if subprocess.run(cmd + ["--", a.url]).returncode:
    die("the download failed. If the site changed, update yt-dlp and try once more.")

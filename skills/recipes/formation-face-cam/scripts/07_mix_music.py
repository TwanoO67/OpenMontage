#!/usr/bin/env python
"""Étape 8 — Mixe la musique (bouclée, basse, fondus) sous la voix -> final.mp4.

Usage:
    .venv/bin/python 07_mix_music.py <PROJET> [volume=0.08]

Pré: projects/<PROJET>/renders/video_voice.mp4 (rendu Remotion) et
     projects/<PROJET>/assets/music/bed.mp3 (musique).
Produit: projects/<PROJET>/renders/final.mp4
"""
import sys, subprocess
from pathlib import Path

PROJ = sys.argv[1]
VOL = sys.argv[2] if len(sys.argv) > 2 else "0.08"
r = Path(f"projects/{PROJ}/renders")
voice = r / "video_voice.mp4"
music = Path(f"projects/{PROJ}/assets/music/bed.mp3")
out = r / "final.mp4"

dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
    "-of", "default=noprint_wrappers=1:nokey=1", str(voice)],
    capture_output=True, text=True).stdout.strip())
fout = max(0.0, dur - 3.5)

fc = (f"[1:a]volume={VOL},afade=t=in:st=0:d=1.5,afade=t=out:st={fout:.1f}:d=3.5[m];"
      f"[0:a][m]amix=inputs=2:duration=first:normalize=0[a]")
cmd = ["ffmpeg", "-y", "-i", str(voice), "-stream_loop", "3", "-i", str(music),
       "-filter_complex", fc, "-map", "0:v", "-map", "[a]",
       "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", str(out)]
rc = subprocess.run(cmd, capture_output=True, text=True)
print("rc:", rc.returncode)
if rc.returncode != 0: print(rc.stderr[-1200:]); sys.exit(1)
print("OK ->", out)

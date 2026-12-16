#!/usr/bin/env python
"""Étape 3 — Anchor cut: applique les keep-spans via trim+concat (image+son verrouillés).

Usage:
    .venv/bin/python 03_make_tight.py <SRC.mp4> <PROJET> [W=608] [H=864] [FPS=30]

Produit:
    projects/<PROJET>/assets/video/lucas_tight.mp4

IMPORTANT — ne PAS utiliser select='between(...)',setpts=N/FRAME_RATE/TB :
sur une source haute-fps ça renumérote au framerate source et comprime la
vidéo (désync audio). trim+atrim+concat (entrées entrelacées) garde a/v calés.
Voir la mémoire [[ffmpeg-jumpcut-trim-concat]].
"""
import sys, json, subprocess
from pathlib import Path

SRC = sys.argv[1]
PROJ = sys.argv[2]
W = sys.argv[3] if len(sys.argv) > 3 else "608"
H = sys.argv[4] if len(sys.argv) > 4 else "864"
FPS = sys.argv[5] if len(sys.argv) > 5 else "30"

spans = json.load(open(f"projects/{PROJ}/artifacts/cut_plan.json"))["keep_spans"]
parts, inter = [], []
for i, (a, b) in enumerate(spans):
    parts.append(f"[0:v]trim=start={a}:end={b},setpts=PTS-STARTPTS[v{i}];")
    parts.append(f"[0:a]atrim=start={a}:end={b},asetpts=PTS-STARTPTS[a{i}];")
    inter.append(f"[v{i}][a{i}]")
n = len(spans)
fc = ("".join(parts) + "".join(inter) +
      f"concat=n={n}:v=1:a=1[vc][ac];[vc]fps={FPS},scale={W}:{H}[vout]")

out = Path(f"projects/{PROJ}/assets/video/lucas_tight.mp4")
out.parent.mkdir(parents=True, exist_ok=True)
cmd = ["ffmpeg", "-y", "-i", SRC, "-filter_complex", fc,
       "-map", "[vout]", "-map", "[ac]",
       "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-r", FPS,
       "-c:a", "aac", "-b:a", "192k", str(out)]
r = subprocess.run(cmd, capture_output=True, text=True)
print("rc:", r.returncode)
if r.returncode != 0:
    print(r.stderr[-1500:]); sys.exit(1)

# vérifie que le flux vidéo a bien la bonne longueur (pas de désync)
probe = subprocess.run(
    ["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0",
     "-show_entries", "stream=nb_read_frames", "-show_entries", "format=duration",
     "-of", "default=noprint_wrappers=1", str(out)], capture_output=True, text=True).stdout
print(probe.strip())
print("VÉRIF: nb_read_frames / FPS doit ≈ duration (sinon désync).")

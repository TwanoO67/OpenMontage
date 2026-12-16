#!/usr/bin/env python
"""Étape 2 — Plan de jump-cut: détecte les silences et calcule les keep-spans.

Usage:
    .venv/bin/python 02_cut_plan.py <SRC.mp4> <PROJET> [noise_dB=-30] [min_sil=0.35] [pad=0.07]

Produit:
    projects/<PROJET>/artifacts/cut_plan.json  (keep_spans + new_duration)

Idée: on garde la parole et on resserre chaque silence >= min_sil à ~2*pad.
Vise ~target en jouant sur min_sil/pad. Vérifie new_duration affiché.
"""
import sys, re, json, subprocess
from pathlib import Path

SRC = sys.argv[1]
PROJ = sys.argv[2]
NOISE = sys.argv[3] if len(sys.argv) > 3 else "-30"
MIN_SIL = sys.argv[4] if len(sys.argv) > 4 else "0.35"
PAD = float(sys.argv[5]) if len(sys.argv) > 5 else 0.07

# durée source
dur = float(subprocess.run(
    ["ffprobe", "-v", "error", "-show_entries", "format=duration",
     "-of", "default=noprint_wrappers=1:nokey=1", SRC],
    capture_output=True, text=True).stdout.strip())

# silences
out = subprocess.run(
    ["ffmpeg", "-i", SRC, "-af", f"silencedetect=noise={NOISE}dB:d={MIN_SIL}", "-f", "null", "-"],
    capture_output=True, text=True).stderr
sil, cur = [], None
for line in out.splitlines():
    m = re.search(r'silence_start: ([\d.]+)', line)
    if m: cur = float(m.group(1))
    m = re.search(r'silence_end: ([\d.]+)', line)
    if m and cur is not None:
        sil.append((cur, float(m.group(1)))); cur = None

keep, prev = [], 0.0
for s, e in sil:
    a, b = prev, min(s + PAD, dur)
    if b - a > 0.05: keep.append([round(max(0, a), 3), round(b, 3)])
    prev = max(0, e - PAD)
if prev < dur - 0.05: keep.append([round(prev, 3), round(dur, 3)])

merged = []
for k in keep:
    if merged and k[0] <= merged[-1][1] + 0.001:
        merged[-1][1] = max(merged[-1][1], k[1])
    else:
        merged.append(k)
new_dur = sum(b - a for a, b in merged)

art = Path(f"projects/{PROJ}/artifacts"); art.mkdir(parents=True, exist_ok=True)
json.dump({"keep_spans": merged, "new_duration": round(new_dur, 3),
           "pad": PAD, "source_duration": dur},
          open(art / "cut_plan.json", "w"), indent=1)
print(f"silences={len(sil)} keep_spans={len(merged)} source={dur:.1f}s -> new={new_dur:.1f}s")

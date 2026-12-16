#!/usr/bin/env bash
# Usage: proxy_sheets.sh <source.mp4> <out_dir> [extra_vf]
# Builds a 640px proxy, 1 fps contact sheets (6x5 = 30 s per sheet) and a 16 kHz mono wav.
# extra_vf: e.g. "transpose=1" when the phone wrote a wrong rotation flag (check first!).
set -euo pipefail
SRC="$1"; OUT="$2"; VF="${3:-}"; [ -n "$VF" ] && VF="$VF,"
mkdir -p "$OUT/sheets"
ffmpeg -y -v error -i "$SRC" -vf "${VF}scale=640:-2" -c:v libx264 -preset veryfast -crf 28 -c:a aac -b:a 96k "$OUT/proxy_360.mp4"
ffmpeg -y -v error -i "$OUT/proxy_360.mp4" -vf "fps=1,scale=320:-2,tile=6x5" "$OUT/sheets/sheet_%03d.jpg"
ffmpeg -y -v error -i "$OUT/proxy_360.mp4" -vn -ac 1 -ar 16000 "$OUT/audio16k.wav"
echo "sheet_NNN tile (row r, col c) => t = (NNN-1)*30 + r*6 + c"

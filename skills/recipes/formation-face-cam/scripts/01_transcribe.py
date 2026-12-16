#!/usr/bin/env python
"""Étape 1 — Transcription mot-à-mot du footage source (faster-whisper, local).

Usage:
    .venv/bin/python 01_transcribe.py <SRC.mp4> <PROJET> [taille_modele]

Produit:
    projects/<PROJET>/artifacts/source_words.json     (segments + words avec timestamps)
    projects/<PROJET>/artifacts/source_transcript.json (segments lisibles)

Pré-requis: pip install faster-whisper ; ffmpeg dans le PATH.
"""
import sys, json, os
from pathlib import Path

SRC = sys.argv[1]
PROJ = sys.argv[2]
MODEL = sys.argv[3] if len(sys.argv) > 3 else "small"

art = Path(f"projects/{PROJ}/artifacts")
art.mkdir(parents=True, exist_ok=True)

from faster_whisper import WhisperModel
model = WhisperModel(MODEL, device="cpu", compute_type="int8")
segments, info = model.transcribe(SRC, beam_size=5, word_timestamps=True)

segs, words, readable = [], [], []
for s in segments:
    segs.append({"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip()})
    readable.append({"start": round(s.start, 1), "end": round(s.end, 1), "text": s.text.strip()})
    for w in (s.words or []):
        words.append({"w": w.word.strip(), "s": round(w.start, 2), "e": round(w.end, 2)})

json.dump({"segments": segs, "words": words}, open(art / "source_words.json", "w"), ensure_ascii=False)
json.dump(readable, open(art / "source_transcript.json", "w"), ensure_ascii=False, indent=1)
print(f"langue={info.language} mots={len(words)} segments={len(segs)} fin={words[-1]['e']}s")

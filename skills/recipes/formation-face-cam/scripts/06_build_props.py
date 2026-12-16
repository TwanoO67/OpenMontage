#!/usr/bin/env python
"""Étape 6 — Assemble les props Remotion + stage la vidéo dans public/.

Usage:
    .venv/bin/python 06_build_props.py <PROJET>

Lit:
    projects/<PROJET>/assets/captions.json
    projects/<PROJET>/artifacts/timeline.json   (à éditer à la main — voir timeline.template.json)
Produit:
    remotion-composer/lacher_props.json          (consommé par `remotion render`)
    projects/<PROJET>/artifacts/remotion_props.json (copie d'archive)
    remotion-composer/public/lucas_tight.mp4     (copie de l'anchor cut)

timeline.json contient: schemas[], sections[], openTitle, openTitleOutSeconds,
endTitle, endTitleInSeconds. Les `steps` sont en secondes LOCALES (new - inSeconds).
"""
import sys, json, shutil
from pathlib import Path

PROJ = sys.argv[1]
base = Path(f"projects/{PROJ}")
caps = json.load(open(base / "assets/captions.json"))
tl = json.load(open(base / "artifacts/timeline.json"))

words = [{"word": t["word"], "startMs": round(t["start"] * 1000), "endMs": round(t["end"] * 1000)}
         for t in caps["tokens"]]
props = {"videoSrc": "lucas_tight.mp4", "words": words, **tl}

json.dump(props, open("remotion-composer/lacher_props.json", "w"), ensure_ascii=False)
json.dump(props, open(base / "artifacts/remotion_props.json", "w"), ensure_ascii=False, indent=1)
shutil.copy(base / "assets/video/lucas_tight.mp4", "remotion-composer/public/lucas_tight.mp4")
print(f"props OK — mots={len(words)} schemas={len(tl.get('schemas', []))}")
print("Rends avec: cd remotion-composer && npx remotion render LacherPrise <out> --props=lacher_props.json")

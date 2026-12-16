#!/usr/bin/env python
"""Étape 4 — Sous-titres karaoké: remappe les mots sur la timeline condensée.

Usage:
    .venv/bin/python 04_captions.py <PROJET>

Produit:
    projects/<PROJET>/assets/captions.json  ({tokens:[{word,start,end}], lines:[...]})

Le remap utilise les mêmes keep_spans que l'anchor cut -> sous-titres calés
sur la voix (timeline audio = somme des durées de spans).
"""
import sys, json
from pathlib import Path

PROJ = sys.argv[1]
words = json.load(open(f"projects/{PROJ}/artifacts/source_words.json"))["words"]
cut = json.load(open(f"projects/{PROJ}/artifacts/cut_plan.json"))

remap, acc = [], 0.0
for a, b in cut["keep_spans"]:
    remap.append((a, b, acc)); acc += b - a

def o2n(t):
    for a, b, base in remap:
        if t < a: return round(base, 3)
        if t <= b: return round(base + (t - a), 3)
    return round(acc, 3)

toks = []
for w in words:
    s, e = o2n(w["s"]), o2n(w["e"])
    if e <= s: e = s + 0.08
    toks.append({"word": w["w"], "start": s, "end": e})

lines, cur = [], []
for i, t in enumerate(toks):
    cur.append(t)
    gap = (toks[i + 1]["start"] - t["end"]) if i + 1 < len(toks) else 99
    if len(cur) >= 4 or gap > 0.5 or t["word"].endswith((".", "!", "?")):
        lines.append({"start": cur[0]["start"], "end": cur[-1]["end"], "tokens": cur}); cur = []
if cur: lines.append({"start": cur[0]["start"], "end": cur[-1]["end"], "tokens": cur})

out = Path(f"projects/{PROJ}/assets/captions.json")
out.parent.mkdir(parents=True, exist_ok=True)
json.dump({"tokens": toks, "lines": lines}, open(out, "w"), ensure_ascii=False)
print(f"tokens={len(toks)} lines={len(lines)} fin={toks[-1]['end']}s")

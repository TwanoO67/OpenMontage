#!/usr/bin/env python
"""Étape 5 (aide au timing) — donne l'instant (timeline finale) où une phrase est dite.

Sert à caler l'apparition de chaque schéma / élément de schéma sur la voix.

Usage:
    .venv/bin/python 05_find_triggers.py <PROJET> "mot ou phrase" ["autre phrase" ...]

Affiche pour chaque requête: old=<temps source> new=<temps timeline finale>.
Utilise `new` pour fixer inSeconds/outSeconds et les `steps` (new - inSeconds).
"""
import sys, json

PROJ = sys.argv[1]
queries = sys.argv[2:]
words = json.load(open(f"projects/{PROJ}/artifacts/source_words.json"))["words"]
cut = json.load(open(f"projects/{PROJ}/artifacts/cut_plan.json"))

remap, acc = [], 0.0
for a, b in cut["keep_spans"]:
    remap.append((a, b, acc)); acc += b - a
def o2n(t):
    for a, b, base in remap:
        if t < a: return round(base, 2)
        if t <= b: return round(base + (t - a), 2)
    return round(acc, 2)

toks = [w["w"].strip().lower().strip(".,!?;:«»") for w in words]
def find(seq):
    seq = [s.lower() for s in seq]
    for i in range(len(toks) - len(seq) + 1):
        if toks[i:i + len(seq)] == seq:
            return words[i]["s"], o2n(words[i]["s"])
    return None

for q in queries:
    r = find(q.split())
    if r: print(f'"{q}": old={r[0]:.2f}s  new={r[1]:.2f}s')
    else: print(f'"{q}": introuvable (essaie moins de mots / sans ponctuation)')

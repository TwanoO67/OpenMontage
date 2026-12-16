"""Construit le items.json de review_page.py à partir des points calés (align.py) : un extrait
par point, du service au service suivant (26 s max), filtré et étiqueté par le score.

Usage : python -I points_to_review.py cfg.json items.json

cfg.json :
{"aligned": "artifacts/points/aligned.json",
 "title": "Ostwald 0-3 Sélestat — à vérifier",
 "intro": "Score après le point (nous en premier), d'après la feuille FFVB.",
 "winner": "SEL",              # "SEL" = nos points gagnés, "ADV", ou null = tous
 "only": ["1:23", "2:30"],     # optionnel : seulement ces points (set:n), quel que soit le gagnant — LE cas normal :
                               #   ne soumettre que les points que l'analyse n'a pas su trancher
 "question": "Qui marque ?", "choices": ["27", "28", "autre"],   # optionnels, pour tous
 "per_point": {"1:23": {"hint": "ACE ?", "question": "...", "choices": ["..."]}},
 "sets": {"1": {"video": "assets/proxy/gp1/src_360.mp4", "offset": -19.35,
                "end": 1112, "score": "25-12"}}}
  - t_video = t_timeline - offset ; end = fin du set sur la timeline.
"""
import json, sys

cfg = json.load(open(sys.argv[1]))
A = json.load(open(cfg["aligned"]))
want, only, per = cfg.get("winner", "SEL"), set(cfg.get("only", [])), cfg.get("per_point", {})
items = []
for s, sc in cfg["sets"].items():
    pts = A[s]
    for k, p in enumerate(pts):
        key = f"{s}:{p['n']}"
        if only and key not in only: continue
        if want and not only and p["winner"] != want: continue  # "only" est explicite
        prev = next((q["t_serve"] for q in reversed(pts[:k]) if q["t_serve"]), None)
        nxt = next((q["t_serve"] for q in pts[k + 1:] if q["t_serve"]), sc["end"])
        a = p["t_serve"] - 1 if p["t_serve"] else (prev + 8 if prev else nxt - 30)
        b = min(nxt - 2, a + 26)
        sv = "on sert" if p["server"] == "SEL" else "ils servent"
        it = {"id": f"set {s} · {p['score']}", "group": f"Set {s}" + (f" — {sc['score']}" if sc.get("score") else ""),
              "label": p["score"], "sub": f"point {p['n']} · {sv}" + ("" if p["t_serve"] else " · extrait approximatif"),
              "src": sc["video"], "start": round(a - sc.get("offset", 0), 2), "end": round(b - sc.get("offset", 0), 2)}
        for f in ("question", "choices"):
            if cfg.get(f): it[f] = cfg[f]
        it.update(per.get(key, {}))
        items.append(it)
json.dump({"title": cfg.get("title", "Vérification"), "intro": cfg.get("intro", ""), "rate": cfg.get("rate", 1.5),
           "items": items}, open(sys.argv[2], "w"), indent=1, ensure_ascii=False)
print(len(items), "points")

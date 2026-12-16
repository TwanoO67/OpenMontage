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
 "question": "...", "choices": ["..."],   # optionnels, pour tous ; sinon défaut ci-dessous
 "per_point": {"1:23": {"hint": "ACE ?", "question": "...", "choices": ["..."]}},
 "sets": {"1": {"video": "assets/proxy/gp1/src_360.mp4", "offset": -19.35,
                "end": 1112, "score": "25-12"}}}
  - t_video = t_timeline - offset ; end = fin du set sur la timeline.
Question par défaut, selon la feuille (fdme_seq.py avec "lineup") — ne jamais demander qui
gagne un point, la feuille le dit déjà :
  - notre point sur notre service : « Ace du n°X ? Sinon, qui marque ? » ;
  - notre point : « Qui marque ? » (les 6 sur le terrain + faute adverse) ;
  - point adverse : « Qui touche le ballon en dernier ? » (règle du dernier toucher).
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
        sp = p.get("server_player")
        sv = (f"service du n°{sp}" if sp else "on sert") if p["server"] == "SEL" else "ils servent"
        it = {"id": f"set {s} · {p['score']}", "group": f"Set {s}" + (f" — {sc['score']}" if sc.get("score") else ""),
              "label": p["score"], "sub": f"point {p['n']} · {sv}" + ("" if p["t_serve"] else " · extrait approximatif"),
              "src": sc["video"], "start": round(a - sc.get("offset", 0), 2), "end": round(b - sc.get("offset", 0), 2)}
        court = p.get("on_court", [])
        if p["winner"] == "SEL" and sp:
            it["question"] = f"Ace du n°{sp} ? Sinon, qui marque ?"
            it["choices"] = [f"ace du {sp}"] + [n for n in court if n != sp] + ["faute adverse"]
        elif p["winner"] == "SEL":
            it["question"], it["choices"] = "Qui marque ?", court + ["faute adverse"] if court else []
        else:
            it["question"], it["choices"] = "Point adverse : qui touche le ballon en dernier ?", court + ["adversaire"] if court else []
        if not it["choices"]: del it["choices"]
        for f in ("question", "choices"):
            if cfg.get(f): it[f] = cfg[f]
        it.update(per.get(key, {}))
        items.append(it)
json.dump({"title": cfg.get("title", "Vérification"), "intro": cfg.get("intro", ""), "rate": cfg.get("rate", 1.5),
           "items": items}, open(sys.argv[2], "w"), indent=1, ensure_ascii=False)
print(len(items), "points")

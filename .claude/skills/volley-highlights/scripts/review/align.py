"""Cale la séquence officielle (fdme_seq.py) sur les services détectés (rally_detect.py) par
programmation dynamique : services manqués, fausses alertes, familles « qui sert » inversées.

Usage : python -I align.py align.json aligned.json

align.json :
{"sequence": "artifacts/points/sequence_fdme.json",
 "sets": {"1": {"rallies": "artifacts/detect/set1/rallies.json",
                "offset": 0,        # t_timeline = t_rallies + offset (vidéo de référence commune)
                "end": 1110,        # ignorer les détections après (fin du set sur la timeline)
                "extra": [[49, "?"]]}}}   # services ajoutés à la main (t timeline, "SEL"|"ADV"|"?")
Sortie : {"1": [{"n","server","winner","score","t_serve"|null,"lab_ok"}...]} ; t_serve null =
point officiel sans service repéré (extrait approximatif).
"""
import json, sys

cfg = json.load(open(sys.argv[1]))
seq = json.load(open(cfg["sequence"]))
FLIP = {"SEL": "ADV", "ADV": "SEL"}
res = {}
for s, c in cfg["sets"].items():
    R = json.load(open(c["rallies"]))["rallies"]
    end = c.get("end", float("inf"))
    det = [(r["t_serve"] + c.get("offset", 0), r["server"]) for r in R if r["t_serve"] + c.get("offset", 0) < end]
    det += [tuple(x) for x in c.get("extra", [])]
    det.sort()
    true = [x["server"] for x in seq[s]]
    best = None
    for flip in (False, True):
        lab = [(t, FLIP.get(l, l) if flip else l) for t, l in det]
        N, M = len(true), len(lab); INF = 1e9
        D = [[INF] * (M + 1) for _ in range(N + 1)]; B = [[None] * (M + 1) for _ in range(N + 1)]
        D[0][0] = 0
        for i in range(N + 1):
            for j in range(M + 1):
                if D[i][j] >= INF: continue
                if i < N and j < M:  # point officiel <-> service détecté
                    v = D[i][j] + (0 if lab[j][1] in (true[i], "?") else 1)
                    if v < D[i + 1][j + 1]: D[i + 1][j + 1] = v; B[i + 1][j + 1] = (i, j, "m")
                if i < N:  # service manqué : moins cher s'il y a un long trou
                    gap = (lab[j][0] - lab[j - 1][0]) if 0 < j < M else 60
                    v = D[i][j] + (1.2 if gap > 40 else 3)
                    if v < D[i + 1][j]: D[i + 1][j] = v; B[i + 1][j] = (i, j, "miss")
                if j < M:  # fausse alerte
                    v = D[i][j] + 2.5
                    if v < D[i][j + 1]: D[i][j + 1] = v; B[i][j + 1] = (i, j, "false")
        if best is None or D[N][M] < best[0]: best = (D[N][M], flip, B, lab, N, M)
    cost, flip, B, lab, N, M = best
    i, j = N, M; path = []
    while (i, j) != (0, 0):
        pi, pj, k = B[i][j]; path.append((pi, pj, k)); i, j = pi, pj
    pts = []
    for i, j, k in reversed(path):
        if k == "m": pts.append({**seq[s][i], "n": i + 1, "t_serve": round(lab[j][0], 1), "lab_ok": lab[j][1] in (true[i], "?")})
        elif k == "miss": pts.append({**seq[s][i], "n": i + 1, "t_serve": None, "lab_ok": False})
    res[s] = pts
    print(f"set{s} coût {cost:.1f} inversé {flip} calés {sum(1 for p in pts if p['t_serve'])}/{N} "
          f"bon côté {sum(1 for p in pts if p['lab_ok'])} fausses alertes {sum(1 for x in path if x[2] == 'false')}")
json.dump(res, open(sys.argv[2], "w"), indent=1)

"""Séquence point par point d'un match, rejouée depuis les tours au service de la feuille de
match électronique FFVB (FDME).

Usage : python -I fdme_seq.py service_boxes.json sequence.json

service_boxes.json — recopié de la FDME, une entrée par set :
{"1": {"first": "SEL", "SEL": [0,1,5,9,12,17,24,25], "ADV": [1,2,6,7,9,11,12]}, ...}
  - first : équipe marquée « S » (qui sert en premier) sur la ligne du set ;
  - SEL / ADV : les cases des tours au service = score de l'équipe au moment où elle PERD le
    service (la dernière case est son score final si elle sert la balle de set).
Sortie : {"1": [{"server","winner","score"}...], ...}, score = « nous-eux » après le point.
Contrôle : le score final de chaque set imprimé doit être celui de la feuille.
"""
import json, sys

boxes = json.load(open(sys.argv[1]))
out = {}
for s, d in boxes.items():
    to = 15 if int(s) == 5 else 25
    sc = {"SEL": 0, "ADV": 0}; srv = d["first"]
    it = {"SEL": iter(d["SEL"]), "ADV": iter(d["ADV"])}
    target = next(it[srv]); seq = []
    while True:
        oth = "ADV" if srv == "SEL" else "SEL"
        w = srv if sc[srv] < target else oth
        sc[w] += 1
        seq.append({"server": srv, "winner": w, "score": f'{sc["SEL"]}-{sc["ADV"]}'})
        if max(sc.values()) >= to and abs(sc["SEL"] - sc["ADV"]) >= 2: break
        if len(seq) > 200: sys.exit(f"set {s} : séquence incohérente, vérifier les cases")
        if w != srv:
            srv = oth
            target = next(it[srv], 99)
    out[s] = seq
    print(s, seq[-1]["score"], len(seq), "".join("S" if x["winner"] == "SEL" else "a" for x in seq))
json.dump(out, open(sys.argv[2], "w"), indent=1)

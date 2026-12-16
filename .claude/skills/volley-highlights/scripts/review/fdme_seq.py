"""Séquence point par point d'un match, rejouée depuis les tours au service de la feuille de
match électronique FFVB (FDME), avec le serveur et les 6 joueurs sur le terrain à chaque point.

Usage : python -I fdme_seq.py service_boxes.json sequence.json

service_boxes.json — recopié de la FDME, une entrée par set :
{"1": {"first": "SEL",
       "SEL": [0,1,5,9,12,17,24,25], "ADV": [1,2,6,7,9,11,12],
       "lineup": ["19","28","7","18","27","5"],      # optionnel : NOTRE formation, postes I..VI
       "subs": [[4, "2", "22-11"]]}}                 # optionnel : [poste, entrant, score « nous-eux »]
  - first : équipe marquée « S » (qui sert en premier) sur la ligne du set ;
  - SEL / ADV : les cases des tours au service = score de l'équipe au moment où elle PERD le
    service (la dernière case est son score final si elle sert la balle de set) ;
  - lineup : ligne « Formation de départ ». Le poste I sert le 1er tour, puis l'ordre I→VI ;
  - subs : cases « Joueur N° / Score » sous chaque poste (score de NOTRE côté de la feuille,
    écrit « nous-eux »). Le remplacement s'applique dès que ce score est atteint.
Sortie : {"1": [{"server","winner","score","server_player"?,"on_court"?}...], ...},
score = « nous-eux » après le point ; server_player = notre serveur quand on sert.
Contrôle : le score final de chaque set imprimé doit être celui de la feuille.
Le libéro n'est pas suivi (il ne sert pas) : on_court = les 6 de la rotation officielle.
"""
import json, sys

boxes = json.load(open(sys.argv[1]))
out = {}
for s, d in boxes.items():
    to = 15 if int(s) == 5 else 25
    sc = {"SEL": 0, "ADV": 0}; srv = d["first"]
    it = {"SEL": iter(d["SEL"]), "ADV": iter(d["ADV"])}
    pos = list(d.get("lineup", []))               # joueur à chaque poste de départ I..VI
    subs = [(int(p) - 1, n, tuple(map(int, at.split("-")))) for p, n, at in d.get("subs", [])]
    turn = 0 if srv == "SEL" else -1              # index de notre tour au service en cours
    target = next(it[srv]); seq = []
    while True:
        for p, n, at in subs:                      # remplacements atteints à ce score
            if (sc["SEL"], sc["ADV"]) == at: pos[p] = n
        oth = "ADV" if srv == "SEL" else "SEL"
        w = srv if sc[srv] < target else oth
        pt = {"server": srv, "winner": w}
        if pos:
            pt["on_court"] = list(pos)
            if srv == "SEL": pt["server_player"] = pos[turn % 6]
        sc[w] += 1
        pt["score"] = f'{sc["SEL"]}-{sc["ADV"]}'
        seq.append(pt)
        if max(sc.values()) >= to and abs(sc["SEL"] - sc["ADV"]) >= 2: break
        if len(seq) > 200: sys.exit(f"set {s} : séquence incohérente, vérifier les cases")
        if w != srv:
            srv = oth
            if srv == "SEL": turn += 1
            target = next(it[srv], 99)
    out[s] = seq
    print(s, seq[-1]["score"], len(seq), "".join("S" if x["winner"] == "SEL" else "a" for x in seq))
json.dump(out, open(sys.argv[2], "w"), indent=1)

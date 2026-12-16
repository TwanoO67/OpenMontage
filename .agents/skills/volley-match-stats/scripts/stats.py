"""Statistiques « dernier toucher » d un match de volley (skill volley-match-stats).

Arborescence attendue (projet) : artifacts/stats/{set<N>_<tranche>.json, blocked_attacks.json, stats.py},
artifacts/players/names.json ({"27": "Prénom"}), artifacts/catalog/match_meta.json (scores officiels).

  python stats.py       # set*_a/b.json -> points.json + STATS.md (+ affichage)

Règle : point marqué / perdu = joueur SEL qui a touché le ballon en dernier,
SAUF attaque SEL contrée par l'adversaire = point PERDU par l'attaquant (liste explicite blocked_attacks.json).
« ASVS » = dernier toucher adverse (faute ASVS sur un point gagné, point direct ASVS sur un point perdu).
"""
import glob, json, os
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
NAMES = json.load(open(f"{HERE}/../players/names.json"))
_meta = f"{HERE}/../catalog/match_meta.json"
OFFICIAL = ({int(k): tuple(map(int, v.split("-"))) for k, v in json.load(open(_meta))["official_set_scores"].items()}
            if os.path.exists(_meta) else {})
_ba = f"{HERE}/blocked_attacks.json"
BLOCKED = {k: v for k, v in json.load(open(_ba)).items() if not k.startswith("_")} if os.path.exists(_ba) else {}
ORDER = list(NAMES)  # ordre d affichage = ordre de players/names.json


def load():
    pts = []
    for p in sorted(glob.glob(f"{HERE}/set*_*.json")):
        try:
            data = json.load(open(p))
        except Exception as e:
            print(f"! {os.path.basename(p)}: {e}")
            continue
        for r in data:
            if r.get("winner") in ("SEL", "ASVS"):
                r["set"] = int(r.get("set") or os.path.basename(p)[3])
                r["last_touch"] = str(r.get("last_touch") or "SEL?").lstrip("#").replace("libero", "30")
                rid = r.get("rally_id")
                # attaque contrée -> point perdu par l'attaquant (blocked_attacks.json prioritaire, sinon champ blocked_attacker)
                if r["winner"] == "ASVS" and (rid in BLOCKED or "blocked_attacker" in r):
                    r["last_touch_raw"] = r["last_touch"]
                    r["last_touch"] = str(BLOCKED[rid] if rid in BLOCKED else r["blocked_attacker"] or "SEL?")
                    r["action"] = "attaque_contrée"
                pts.append(r)
    # dédoublonnage des recouvrements entre tranches (même set, service à < 2 s)
    pts.sort(key=lambda r: (r["set"], r.get("t_serve") or 0))
    out = []
    for r in pts:
        if out and out[-1]["set"] == r["set"] and abs((out[-1].get("t_serve") or 0) - (r.get("t_serve") or 0)) < 2:
            continue
        out.append(r)
    return out


def who(r):
    lt = r["last_touch"]
    if lt in NAMES:
        return lt
    if lt in ("ASVS", "faute_ASVS"):
        return "ASVS"
    return "?"


def table(rows, title):
    won, lost = defaultdict(Counter), defaultdict(Counter)
    for r in rows:
        (won if r["winner"] == "SEL" else lost)[who(r)][r.get("action") or "autre"] += 1
    L = [f"### {title}", "", "| Joueur | Points marqués | Points perdus | Solde | Détail marqués | Détail perdus |", "|---|---|---|---|---|---|"]
    for p in ORDER + ["?", "ASVS"]:
        w, l = sum(won[p].values()), sum(lost[p].values())
        if not (w or l):
            continue
        name = {"?": "SEL non identifié", "ASVS": "Dernier toucher ASVS"}.get(p, f"#{p} {NAMES.get(p, '')}")
        det = lambda c: ", ".join(f"{k} {v}" for k, v in c.most_common())
        solde = f"{w - l:+d}" if p not in ("?", "ASVS") else ""
        L.append(f"| {name} | {w} | {l} | {solde} | {det(won[p])} | {det(lost[p])} |")
    tw = sum(r["winner"] == "SEL" for r in rows)
    tl = len(rows) - tw
    L += ["", f"Total : SEL {tw} – ASVS {tl}", ""]
    return L, won, lost


def main():
    pts = load()
    json.dump(pts, open(f"{HERE}/points.json", "w"), indent=1, ensure_ascii=False)
    L = ["# Statistiques du match — SM3 Sélestat 3-0 ASVS (24/10/2026)", "",
         "Règle : un point est attribué au joueur de Sélestat qui a touché le ballon **en dernier**, "
         "sauf une **attaque contrée** par l'adversaire, comptée comme point **perdu par l'attaquant** (liste `blocked_attacks.json`). "
         "« Dernier toucher ASVS » = faute adverse (sur un point gagné) ou point direct adverse (sur un point perdu). "
         "« SEL non identifié » = joueur de Sélestat dont l'identité n'a pas pu être lue avec certitude.", ""]
    for s in sorted({r["set"] for r in pts}):
        rows = [r for r in pts if r["set"] == s]
        t, _, _ = table(rows, f"Set {s}")
        w = sum(r["winner"] == "SEL" for r in rows)
        if s not in OFFICIAL:
            ok = ""
        else:
            ok = "✅" if (w, len(rows) - w) == OFFICIAL[s] else f"⚠️ officiel {OFFICIAL[s][0]}-{OFFICIAL[s][1]}"
        t[-2] += f" {ok}"
        L += t
    t, _, _ = table(pts, "Match complet")
    L += t
    conf = Counter(r.get("confidence", "?") for r in pts)
    L += [f"Confiance des attributions : {dict(conf)}", ""]
    open(f"{HERE}/STATS.md", "w").write("\n".join(L))
    print("\n".join(L))


if __name__ == "__main__":
    main()

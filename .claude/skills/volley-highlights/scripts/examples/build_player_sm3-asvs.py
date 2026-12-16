# Exemple tiré du projet sm3-asvs : chemins, sources et données en dur, à adapter au projet.
"""Vidéo individuelle d'un joueur — SM3 vs ASVS.

  python build_player.py 27        # -> remotion-composer/player_27_props.json

Plans : shots/player_<n>.json (validés). Prénoms : players/names.json. Conseils des flops : players/videos.json.
Structure (unité = demi-mesure de « Energetic Action Sport », 1.207 s) :
  intro 4u · positifs (sauf le meilleur) 3u chacun · flops 4u chacun · meilleur 3u · outro 8u (fin musicale).
Feel good : ~2/3 positifs, 1/3 flops ; on finit sur la meilleure action.
"""
import json, os, subprocess, sys

ROOT = "."  # lancer depuis la racine du dépôt
A = f"{ROOT}/projects/sm3-asvs/artifacts"
PUB = f"{ROOT}/remotion-composer/public"
SRC = {1: f"{ROOT}/projects/sm3-asvs/assets/20261024_200118.mp4",
       2: f"{ROOT}/projects/sm3-asvs/assets/20261024_202325.mp4",
       3: f"{ROOT}/projects/sm3-asvs/assets/20261024_205134.mp4"}
U = 2 * 0.6036
LABEL = {"attaque": "ATTAQUE", "block": "BLOCK", "block_out": "BLOCK-OUT", "ace": "ACE", "plongeon": "PLONGEON",
         "passe": "PASSE DÉCISIVE", "defense": "DÉFENSE", "reception": "RÉCEPTION", "service": "SERVICE"}

num = sys.argv[1]
name = json.load(open(f"{A}/players/names.json")).get(num, f"N°{num}")
tips = json.load(open(f"{A}/players/videos.json")).get(num, {}).get("flops", {})
shots = [s for s in json.load(open(f"{A}/shots/player_{num}.json")) if s.get("valid")]
for s in shots:
    s["set"] = int(s["id"][1])
pos = sorted([s for s in shots if not s.get("flop")], key=lambda s: -(s.get("quality") or 5))  # stable: file order = agent ranking
flops = [s for s in shots if s.get("flop")][: max(1, len(pos) // 2)]


def cut(setn, a, b):
    fs = max(0.0, a - 0.5)
    rel = f"asvs/s{setn}_{fs:.1f}_{b + 0.5:.1f}.mp4"
    out = f"{PUB}/{rel}"
    if not os.path.exists(out):
        os.makedirs(os.path.dirname(out), exist_ok=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{fs:.2f}", "-i", SRC[setn], "-t", f"{b + 0.5 - fs:.2f}",
                        "-vf", "scale=1920:1080,fps=30", "-c:v", "libx264", "-preset", "fast", "-crf", "16",
                        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", out], check=True)
    return rel, fs


clips, titles, u = [], [], 0


def vlabel(s):
    """Étiquette vidéo : video_label sans le « N°x » redondant (c'est sa vidéo)."""
    v = s.get("video_label")
    if v:
        return v.replace(f" N°{num}", "").replace(f" · N°{num}", "").strip(" ·")
    return LABEL.get(s.get("type"), s.get("label") or "ACTION")


def place(s, units, *, hero=True, label=None, rate=None, fx=True, lead_max=1.6):
    dur = units * U
    pk = s["peak"]
    z = s.get("zoom") or 1.6
    zc = s.get("zoom_center") or [0.5, 0.5]
    c = {"start": round(u * U, 3), "dur": round(dur, 3), "zoomCx": zc[0], "zoomCy": zc[1], "zoomScale": z,
         "zoomBase": round(1 + (z - 1) * 0.55, 2), "center": True, "sourceVolume": 0.25,
         "setTag": f"SET {s['set']}"}
    if hero:
        lead = min(lead_max, max(0.6, pk - (s.get("clip_start") or pk - 1.6)))
        t0 = pk - lead
        need = t0 + lead + 1.3 * 0.3 + (dur - lead - 1.3)
        c.update(slowAt=round(lead, 2), slowDur=1.3, slowRate=0.3)
    else:
        t0 = s.get("clip_start") or pk - 2.0
        span = (s.get("clip_end") or pk + 2.0) - t0
        r = rate or min(1.3, max(0.8, span / dur))
        need = t0 + dur * r
        if r != 1.0:
            c["baseRate"] = round(r, 3)
    rel, fs = cut(s["set"], t0, need)
    c.update(src=rel, srcFrom=round(t0 - fs, 3))
    if label: c["label"] = label
    if not fx: c["fx"] = False
    clips.append(c)


def title(units, kind, *lines, at=None):
    titles.append({"start": round((u if at is None else at) * U, 3), "dur": round(units * U, 3), "kind": kind, "lines": list(lines)})


# Peu d'actions (≤ 2) : pas de « meilleur pour la fin », plans chronologiques et plus longs (le dernier encore plus).
FEW = len(pos) <= 3
CELEB = {"id": "S3-celeb", "set": 3, "peak": 1110.0, "clip_start": 1108.5, "clip_end": 1116.0,
         "zoom_center": [0.45, 0.47], "zoom": 1.5}
best = pos[0]
# Intro : meilleure action au ralenti, assombrie (ou célébration d'équipe si peu d'actions)
place(CELEB if FEW else best, 4, hero=False, rate=0.5, fx=False)
title(4, "intro", f"N°{num}" if num != "30" else "LIBÉRO", name.upper())
u += 4
if FEW:
    # chronologique, la meilleure action en dernier (sans l'annoncer) ; overrides par plan : units, hero, rate, lead
    seq = sorted(pos[1:], key=lambda s: (s["set"], s["peak"])) + [best]
    for i, s in enumerate(seq):
        n = s.get("units") or (7 if i == len(seq) - 1 else 5)
        place(s, n, label=vlabel(s), hero=s.get("hero", True), rate=s.get("rate"), lead_max=s.get("lead", 2.8))
        u += n
else:
    for s in pos[1:]:
        place(s, 3, label=vlabel(s))
        u += 3
for i, s in enumerate(flops):
    place(s, 4, hero=False, label="À TRAVAILLER", fx=False)
    title(4, "stamp", tips.get(s["id"]) or s.get("tip") or "ON PROGRESSE ENSEMBLE")
    u += 4
if not FEW:
    place(best, 3, label=vlabel(best))
    title(1, "stamp", "LE MEILLEUR POUR LA FIN")
    u += 3
# Outro sur la fin musicale (8u) : célébration de fin de match
celeb = {"id": "S3-celeb", "set": 3, "peak": 1110.0, "clip_start": 1108.5, "clip_end": 1116.0,
         "zoom_center": [0.45, 0.47], "zoom": 1.5}
place(celeb, 8, hero=False, rate=0.75, fx=False)
title(4, "outro", "MERCI", f"{name.upper()} !")
title(4, "outro", "PROCHAIN MATCH", "VS LA FRATERNELLE", "JEU. 06.11 · 20H30", at=u + 4)
a_units = u
u += 8

MUSIC = "asvs/music_v2.mp3"
music = [{"src": MUSIC, "at": 0, "from": 5.04, "to": round(5.04 + a_units * U, 3)},
         {"src": MUSIC, "at": round(a_units * U, 3), "from": 94.37, "to": 104.03}]
props = {"clips": clips, "titles": titles, "music": music, "totalSeconds": round(u * U, 3)}
out = f"{ROOT}/remotion-composer/player_{num}_props.json"
json.dump(props, open(out, "w"), indent=1, ensure_ascii=False)
print(f"#{num} {name}: {len(pos)} positifs, {len(flops)} flops, {round(u * U, 1)} s -> {os.path.basename(out)}")

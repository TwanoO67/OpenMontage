"""Découpage local des échanges + côté serveur + gagnant + score — SANS tokens (caméra fixe, plan large).

Principe (validé sur sm3-asvs, 118 points) :
  1. Sifflets de l'arbitre (son) : chaque service suit un sifflet de 2 à 4 s. Les sifflets de FIN d'échange
     se distinguent par le mouvement : après un sifflet de service, les joueurs restent immobiles quelques secondes.
     Petit modèle logistique (serve_model.json, réentraînable) -> 85-93 % des services retrouvés.
  2. Côté qui sert : la FORMATION des joueurs avant le service (occupation d'une grille 16x16 par les silhouettes)
     forme 2 familles (« nous servons » / « nous réceptionnons ») -> k-means k=2, nommage par le 1er serveur du set.
     95-100 % de bon côté.
  3. Gagnant d'un point = camp qui sert le point suivant ; score cumulé contrôlé contre le score officiel.
  4. Points douteux listés dans `to_verify` -> seuls eux méritent une vérification par un agent (tokens).

Usage :
  python rally_detect.py extract VIDEO OUT [--fps 4]            # lent (~2-4 min/set), cache OUT/features.npz
  python rally_detect.py detect OUT --first-server SEL|ADV [--official 25-14] [--truth points.json ...] [--clips SRC]
  python rally_detect.py train OUT1 TRUTH1 [OUT2 TRUTH2 ...]     # réentraîne serve_model.json sur des sets annotés

--first-server : qui sert le 1er point du set (SEL = notre équipe). Seule donnée à fournir (ou à vérifier sur 1 image).
--truth        : fichiers de points de référence (t_serve, server) -> évaluation.
--clips SRC    : vidéo source 1080p -> découpe une vignette 640 px de fin d'échange pour chaque point douteux.
"""
import argparse, glob, json, os, subprocess
import numpy as np
from scipy import ndimage

W, H = 320, 180
HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = f"{HERE}/serve_model.json"
GRID = 16


# ------------------------------------------------------------------ extraction
def extract(video, out, fps):
    os.makedirs(out, exist_ok=True)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", video, "-vf", f"fps={fps},scale={W}:{H}", "-f", "rawvideo",
                          "-pix_fmt", "gray", "-"], capture_output=True, check=True).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(-1, H, W)
    n, blk = len(fr), int(120 * fps)
    bgs = [np.median(fr[i:i + blk:max(1, fps)], axis=0) for i in range(0, n, blk)]
    idx, flat, motion = [0], [], np.zeros(n, np.float32)
    for i in range(n):
        fg = np.abs(fr[i].astype(np.int16) - bgs[min(i // blk, len(bgs) - 1)]) > 28
        fg = ndimage.binary_closing(ndimage.binary_opening(fg, iterations=1), iterations=2)
        lab, k = ndimage.label(fg)
        if k:
            areas = ndimage.sum(fg, lab, range(1, k + 1))
            for j, sl in enumerate(ndimage.find_objects(lab)):
                if 12 <= areas[j] <= 2500 and sl[0].stop - sl[0].start >= 5:
                    flat.append(((sl[1].start + sl[1].stop) / 2 / W, sl[0].stop / H, areas[j]))
        idx.append(len(flat))
        if i:
            motion[i] = np.abs(fr[i].astype(np.int16) - fr[i - 1]).mean()
    # son : énergie RMS + « sifflet » (énergie tonale 2-4,5 kHz), pas de 50 ms
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", video, "-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(pcm, np.int16).astype(np.float32) / 32768
    hop, win = 800, 2048
    frames = np.lib.stride_tricks.sliding_window_view(x, win)[::hop]
    S = np.abs(np.fft.rfft(frames * np.hanning(win), axis=1))
    f = np.fft.rfftfreq(win, 1 / 16000)
    band = (f > 2000) & (f < 4500)
    b = S[:, band]
    wh = (b.max(1) / (np.median(b, 1) + 1e-9)) * (b.sum(1) / (S.sum(1) + 1e-9))
    rms = np.sqrt((frames ** 2).mean(1))
    np.savez_compressed(f"{out}/features.npz", idx=np.array(idx), flat=np.array(flat, np.float32).reshape(-1, 3),
                        motion=motion, fps=fps, a_t=np.arange(len(wh)) * hop / 16000, a_rms=rms, a_wh=wh)
    print(f"{n} images, {len(flat)} silhouettes, {len(wh)} trames audio -> {out}/features.npz")


def load(out):
    z = np.load(f"{out}/features.npz")
    idx, flat = z["idx"], z["flat"]
    blobs = [flat[idx[i]:idx[i + 1]] for i in range(len(idx) - 1)]
    return blobs, z


# ------------------------------------------------------------------ sifflets -> services
def whistles(z, pct=96, gap=1.5):
    t, wh = z["a_t"], z["a_wh"]
    thr, ev, last = np.percentile(wh, pct), [], -9.0
    for i in np.where(wh > thr)[0]:
        if t[i] - last > gap:
            ev.append(float(t[i]))
        last = t[i]
    return np.array(ev)


def whistle_features(z, ev):
    fps = float(z["fps"])
    mot = np.convolve(z["motion"], np.ones(4) / 4, "same")
    med = np.median(mot) + 1e-6
    m = lambda a, b: mot[max(0, int(a * fps)):max(1, int(b * fps))].mean() if int(b * fps) > max(0, int(a * fps)) else 0.0
    F = np.array([[m(w - 6, w - 0.5), m(w + 0.5, w + 4), m(w + 4, w + 10)] for w in ev]) / med
    return np.c_[F, F[:, 2] / (F[:, 0] + 1e-6)]


def serve_prob(F, model):
    mu, sd, w = np.array(model["mu"]), np.array(model["sd"]), np.array(model["w"])
    return 1 / (1 + np.exp(-(np.c_[(F - mu) / sd, np.ones(len(F))] @ w)))


def serve_time(z, w, lag=3.4):
    """Instant de frappe ≈ reprise du mouvement après le sifflet de service (sinon sifflet + délai médian)."""
    fps, mot = float(z["fps"]), np.convolve(z["motion"], np.ones(3) / 3, "same")
    a, b = int((w + 0.8) * fps), int((w + 8) * fps)
    seg = mot[a:b]
    if len(seg) < 4:
        return w + lag
    base = np.median(mot[int(w * fps):a + 2]) if a + 2 > int(w * fps) else np.median(seg)
    up = np.where(seg > base * 1.6 + 0.3)[0]
    return (a + up[0]) / fps if len(up) else w + lag


# ------------------------------------------------------------------ formation -> côté
def formation(blobs, fps, t, a=-2.0, b=-0.3):
    g = np.zeros((GRID, GRID))
    fr = range(int((t + a) * fps), int((t + b) * fps))
    for i in fr:
        if 0 <= i < len(blobs):
            for x, y, _ in blobs[i]:
                g[min(GRID - 1, int(y * GRID)), min(GRID - 1, int(x * GRID))] += 1
    return (g / max(1, len(fr)) > 0.5).astype(float).ravel()


def kmeans2(X, runs=30, seed=0):
    rng, best = np.random.default_rng(seed), None
    for _ in range(runs):
        c = X[rng.choice(len(X), 2, replace=False)]
        for _ in range(60):
            lab = ((X[:, None] - c[None]) ** 2).sum(-1).argmin(1)
            c = np.array([X[lab == k].mean(0) if (lab == k).any() else c[k] for k in (0, 1)])
        d = ((X[:, None] - c[None]) ** 2).sum(-1)
        inertia = d[np.arange(len(X)), lab].sum()
        if best is None or inertia < best[0]:
            best = (inertia, lab, d)
    return best[1], best[2]


# ------------------------------------------------------------------ détection complète
def detect(out, first_server, official=None, truth=None, clips_src=None, gap=11.0, label=None):
    blobs, z = load(out)
    fps = float(z["fps"])
    model = json.load(open(MODEL))
    ev = whistles(z)
    p = serve_prob(whistle_features(z, ev), model)
    keep = []
    for i in np.argsort(-p):  # un service par fenêtre de `gap` s
        if p[i] > 0.5 and all(abs(ev[i] - ev[j]) > gap for j in keep):
            keep.append(i)
    # trop de services par rapport au total officiel -> on retire les moins probables
    if official and len(keep) > sum(official):
        keep = sorted(keep, key=lambda i: -p[i])[:sum(official)]
    keep.sort(key=lambda i: ev[i])
    serves = [{"t_whistle": round(float(ev[i]), 1), "t_serve": round(float(serve_time(z, ev[i])), 1),
               "p_serve": round(float(p[i]), 2)} for i in keep]
    # côté du service par formation
    # formation mesurée entre le sifflet de service et la frappe (joueurs en place)
    X = np.array([formation(blobs, fps, s["t_whistle"], 0.3, max(0.8, min(2.5, s["t_serve"] - s["t_whistle"] - 0.2)))
                  for s in serves])
    lab, d = kmeans2(X)
    # nommage des 2 familles : avec le score officiel, NOUS servons ≈ autant de fois que nous marquons
    # (gagnant d'un point = serveur du suivant) ; sinon on se fie au 1er serveur du set.
    # nommage : --label Rxx=SEL|ADV (vérifié sur 1 image) sinon 1er serveur du set
    if label:
        rid, who = label.split("=")
        k = int(rid.lstrip("R")) - 1
        sel_cluster = lab[k] if who == "SEL" else 1 - lab[k]
    else:
        sel_cluster = lab[0] if first_server == "SEL" else 1 - lab[0]
    for s, l, dd in zip(serves, lab, d):
        s["server"] = "SEL" if l == sel_cluster else "ADV"
        s["side_margin"] = round(float(abs(dd[0] - dd[1]) / (dd.sum() + 1e-9)), 2)  # 0 = ambigu
    # gagnants + score
    sel = opp = 0
    for i, s in enumerate(serves):
        if i + 1 < len(serves):
            s["winner"] = serves[i + 1]["server"]
            s["t_end"] = serves[i + 1]["t_whistle"]
        else:  # dernier point : gagné par le vainqueur du set
            s["winner"] = ("SEL" if official[0] > official[1] else "ADV") if official else None
            s["t_end"] = None
        sel += s["winner"] == "SEL"
        opp += s["winner"] == "ADV"
        s["score_after"] = f"{sel}-{opp}"
        s["rally_id"] = f"R{i + 1:02d}"
    # points douteux : service peu probable, côté ambigu, échange très court/long
    for i, s in enumerate(serves):
        why = []
        if s["p_serve"] < 0.7: why.append("service incertain")
        if s["side_margin"] < 0.1: why.append("côté ambigu")
        if s["t_end"] and not 4 <= s["t_end"] - s["t_serve"] <= 60: why.append("durée atypique (point manquant ?)")
        s["to_verify"] = why
    conf = max(serves, key=lambda s: s["side_margin"] + s["p_serve"])
    rep = [f"services détectés : {len(serves)} ; score reconstitué SEL {sel}-{opp} ADV",
           f"service le plus sûr pour nommer les familles : {conf['rally_id']} à {conf['t_serve']} s "
           f"(classé {conf['server']}) -> si faux : --label {conf['rally_id']}=SEL|ADV"]
    if official:
        tot = sum(official)
        rep.append(f"officiel {official[0]}-{official[1]} ({tot} points) -> écart {len(serves) - tot:+d} point(s), "
                   f"{'OK' if (sel, opp) == tuple(official) else 'À VÉRIFIER'}")
    nv = sum(bool(s["to_verify"]) for s in serves)
    rep.append(f"points douteux à vérifier (tokens) : {nv}/{len(serves)}")
    if truth:
        rep += evaluate(serves, truth)
    if clips_src:
        cdir = f"{out}/verify"
        os.makedirs(cdir, exist_ok=True)
        for s in serves:
            if s["to_verify"] and s["t_end"]:
                a = s["t_end"] - 5
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a:.1f}", "-i", clips_src, "-t", "4",
                                "-vf", "fps=3,scale=640:-2,tile=4x3", "-frames:v", "1", f"{cdir}/{s['rally_id']}.jpg"])
        rep.append(f"vignettes de vérification -> {cdir}/")
    json.dump({"first_server": first_server, "official": official, "rallies": serves},
              open(f"{out}/rallies.json", "w"), indent=1, ensure_ascii=False)
    open(f"{out}/report.txt", "w").write("\n".join(rep))
    print("\n".join(rep))


def read_truth(files):
    tr = []
    for f in files:
        for r in json.load(open(f)):
            if r.get("t_serve") is not None and r.get("server"):
                tr.append((float(r["t_serve"]), "SEL" if r["server"] == "SEL" else "ADV"))
    return sorted(tr)


def evaluate(det, files, tol=4.0):
    tr = read_truth(files)
    used, hit, side_ok, offs = set(), 0, 0, []
    for t, srv in tr:
        c = [(abs(d["t_serve"] - t), j) for j, d in enumerate(det) if j not in used and abs(d["t_serve"] - t) <= tol]
        if c:
            _, j = min(c)
            used.add(j); hit += 1; offs.append(det[j]["t_serve"] - t)
            side_ok += det[j]["server"] == srv
    return [f"ÉVAL vs vérité : {len(tr)} services ; retrouvés {hit} ({100 * hit / max(1, len(tr)):.0f} %), "
            f"bon côté {side_ok}/{hit} (pureté familles {100 * max(side_ok, hit - side_ok) / max(1, hit):.0f} %) ; faux positifs {len(det) - len(used)} ; décalage médian {np.median(offs) if offs else 0:+.1f} s"]


# ------------------------------------------------------------------ entraînement du modèle de sifflet
def train(pairs):
    Xs, ys = [], []
    for out, tfile in pairs:
        _, z = load(out)
        ev = whistles(z)
        tr = [t for t, _ in read_truth(glob.glob(tfile))]
        Xs.append(whistle_features(z, ev))
        ys.append(np.array([any(0 <= t - w <= 8 for t in tr) for w in ev]))
    X, y = np.vstack(Xs), np.concatenate(ys).astype(float)
    mu, sd = X.mean(0), X.std(0) + 1e-9
    A = np.c_[(X - mu) / sd, np.ones(len(X))]
    w = np.zeros(A.shape[1])
    for _ in range(5000):
        w -= 0.1 * A.T @ (1 / (1 + np.exp(-A @ w)) - y) / len(A)
    json.dump({"mu": mu.tolist(), "sd": sd.tolist(), "w": w.tolist(), "trained_on": [p[0] for p in pairs],
               "n": int(len(y))}, open(MODEL, "w"), indent=1)
    print(f"modèle entraîné sur {len(y)} sifflets ({int(y.sum())} de service) -> {MODEL}")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("extract"); e.add_argument("video"); e.add_argument("out"); e.add_argument("--fps", type=int, default=4)
    d = sub.add_parser("detect"); d.add_argument("out"); d.add_argument("--first-server", required=True, choices=["SEL", "ADV"])
    d.add_argument("--official"); d.add_argument("--truth", nargs="*"); d.add_argument("--clips")
    d.add_argument("--label", help="Rxx=SEL|ADV : service vérifié servant à nommer les 2 familles de formation")
    t = sub.add_parser("train"); t.add_argument("pairs", nargs="+", help="OUT TRUTH_GLOB OUT TRUTH_GLOB ...")
    a = ap.parse_args()
    if a.cmd == "extract":
        extract(a.video, a.out, a.fps)
    elif a.cmd == "detect":
        detect(a.out, a.first_server, tuple(map(int, a.official.split("-"))) if a.official else None, a.truth, a.clips, label=a.label)
    else:
        train(list(zip(a.pairs[::2], a.pairs[1::2])))


if __name__ == "__main__":
    main()

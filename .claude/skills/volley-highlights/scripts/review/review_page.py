"""Page locale de vérification : une grille de lecteurs vidéo accélérés, à soumettre au joueur
quand une vérification humaine est INDISPENSABLE (identité d'un joueur, gagnant d'un point,
action à garder). Le joueur coche, choisit ou annote, puis « Copier ma sélection » et recolle.

Usage :
  python -I review_page.py items.json OUT_DIR [--rate 1.5] [--height 360] [--no-cut]
  open OUT_DIR/index.html

items.json :
{
  "title": "Ostwald 0-3 Sélestat — à vérifier",
  "intro": "Une phrase : ce qu'on attend du joueur.",
  "rate": 1.5,                       # vitesse de lecture par défaut (optionnel)
  "items": [
    {"id": "set 1 · 12-8",           # recopié tel quel dans le texte rendu au joueur
     "group": "Set 1 — 25-12",       # titre de section (optionnel)
     "label": "12-8",                # gros titre de la carte
     "sub": "point 23 · on sert",    # sous-titre (optionnel)
     "src": "/abs/video.mp4",        # source ; extrait coupé de start à end (secondes)
     "start": 512.3, "end": 538.0,
     "question": "Qui attaque ?",    # question précise (optionnel)
     "choices": ["27", "28", "autre"],  # réponses en un clic (optionnel ; sinon case à cocher)
     "hint": "ACE (validé)",         # ce que Claude pense déjà (optionnel, carte surlignée)
     "placeholder": "ex. attaque du 27"}
  ]
}
Avec --no-cut, "src" est utilisé tel quel (extrait déjà prêt, chemin relatif à OUT_DIR).
"""
import argparse, html, json, os, re, subprocess

ap = argparse.ArgumentParser()
ap.add_argument("items"); ap.add_argument("out")
ap.add_argument("--rate", type=float); ap.add_argument("--height", type=int, default=360)
ap.add_argument("--no-cut", action="store_true")
a = ap.parse_args()

spec = json.load(open(a.items))
rate = a.rate or spec.get("rate", 1.5)
os.makedirs(f"{a.out}/clips", exist_ok=True)
esc = lambda s: html.escape(str(s), quote=True)

groups, cards = [], {}
for k, it in enumerate(spec["items"]):
    if a.no_cut:
        src = it["src"]
    else:
        cid = re.sub(r"[^A-Za-z0-9_-]+", "_", f"{k:03d}_{it['id']}")[:60]
        src = f"clips/{cid}.mp4"
        dst = f"{a.out}/{src}"
        if not os.path.exists(dst):
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{max(0, it['start']):.2f}",
                            "-t", f"{it['end'] - max(0, it['start']):.2f}", "-i", it["src"],
                            "-vf", f"scale=-2:{a.height}", "-c:v", "libx264", "-preset", "veryfast",
                            "-crf", "27", "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart", dst],
                           check=True)
    g = it.get("group", "")
    if g not in cards: groups.append(g); cards[g] = []
    iid = esc(it["id"])
    if it.get("choices"):
        pick = "".join(f'<label class="ch"><input type="radio" name="c{k}" value="{esc(c)}" data-id="{iid}"> {esc(c)}</label>'
                       for c in it["choices"])
        head = f'<b>{esc(it.get("label", it["id"]))}</b> <span>{esc(it.get("sub", ""))}</span>'
    else:
        pick = ""
        head = (f'<label><input type="checkbox" data-id="{iid}"> <b>{esc(it.get("label", it["id"]))}</b> '
                f'<span>{esc(it.get("sub", ""))}</span></label>')
    q = f'<div class="q">{esc(it["question"])}</div>' if it.get("question") else ""
    hint = f'<div class="kn">{esc(it["hint"])}</div>' if it.get("hint") else ""
    cards[g].append(f'''<div class="card{' known' if it.get('hint') else ''}">{head}{q}
<video src="{esc(src)}" controls preload="none" playsinline></video>{hint}<div class="chs">{pick}</div>
<input class="note" placeholder="{esc(it.get('placeholder', 'un mot si utile'))}" data-for="{iid}"></div>''')

body = "".join((f"<h2>{esc(g)}</h2>" if g else "") + '<div class="grid">' + "".join(cards[g]) + "</div>" for g in groups)
n = len(spec["items"])
page = f'''<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8"><title>{esc(spec.get("title", "Vérification"))}</title><style>
body{{font-family:-apple-system,system-ui,sans-serif;background:#141018;color:#eee;margin:24px}}h1{{margin:0 0 4px}}p{{color:#bbb;max-width:900px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(330px,1fr));gap:14px}}.card{{background:#231b2b;border-radius:10px;padding:10px}}
.card.known{{outline:2px solid #a970ff}}.card label{{display:flex;gap:8px;align-items:center;cursor:pointer}}.card b{{font-size:20px;color:#d9b8ff}}.card span{{color:#999;font-size:13px}}
.q{{margin-top:4px;color:#fff}}.chs{{display:flex;flex-wrap:wrap;gap:6px;margin-top:6px}}.ch{{background:#141018;border:1px solid #444;border-radius:6px;padding:4px 8px}}
video{{width:100%;margin-top:8px;border-radius:6px;background:#000}}.note{{width:100%;box-sizing:border-box;margin-top:6px;background:#141018;color:#eee;border:1px solid #444;border-radius:6px;padding:6px}}
.kn{{color:#a970ff;font-size:13px;margin-top:4px}}#bar{{position:sticky;top:0;background:#141018;padding:10px 0;z-index:2;display:flex;gap:10px;align-items:center}}
button{{background:#a970ff;color:#fff;border:0;border-radius:8px;padding:10px 16px;font-size:15px;cursor:pointer}}#out{{flex:1;color:#bbb;font-size:13px}}</style></head><body>
<h1>{esc(spec.get("title", "Vérification"))}</h1>
<p>{esc(spec.get("intro", ""))} Les extraits se lisent en x{rate:g}. Puis « Copier ma sélection » et colle le texte à Claude.</p>
<div id="bar"><button id="copy">Copier ma sélection</button><span id="out">0 / {n}</span></div>
{body}
<script>
const RATE={rate};
const sel=()=>{{const r=[];
 document.querySelectorAll('input[type=checkbox]:checked').forEach(b=>r.push([b.dataset.id,'']));
 document.querySelectorAll('input[type=radio]:checked').forEach(b=>r.push([b.dataset.id,b.value]));
 document.querySelectorAll('.note').forEach(n=>{{if(n.value&&!r.some(x=>x[0]===n.dataset.for))r.push([n.dataset.for,'']);}});
 return r.map(([id,v])=>{{const n=document.querySelector(`.note[data-for="${{CSS.escape(id)}}"]`).value;
   return id+(v?' = '+v:'')+(n?' : '+n:'');}});}};
const upd=()=>{{document.getElementById('out').textContent=sel().length+' / {n}';}};
document.querySelectorAll('input').forEach(i=>i.addEventListener('input',upd));
document.querySelectorAll('video').forEach(v=>v.addEventListener('play',()=>{{v.playbackRate=RATE;
 document.querySelectorAll('video').forEach(o=>{{if(o!==v)o.pause();}});}}));
document.getElementById('copy').onclick=async()=>{{const t=sel().join('\\n');
 try{{await navigator.clipboard.writeText(t);document.getElementById('out').textContent='Copié ! '+sel().length+' ligne(s)';}}
 catch(e){{prompt('Copie ce texte :',t);}}}};
</script></body></html>'''
open(f"{a.out}/index.html", "w").write(page)
print(f"{n} extraits -> {a.out}/index.html")

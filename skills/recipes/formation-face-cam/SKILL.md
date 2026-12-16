---
name: formation-face-cam
description: >
  Recette de bout en bout pour transformer une captation face caméra (talking
  head) en vidéo de formation verticale "façon TikTok": jump-cuts pour le rythme,
  sous-titres karaoké, titres animés, et schémas animés qui se révèlent au fil de
  la voix. Pipeline `hybrid`, runtime Remotion. Utiliser quand l'utilisateur fournit
  une vidéo parlée et veut une formation dynamique avec titres + schémas.
metadata:
  layer: 2
  pipeline: hybrid
  render_runtime: remotion
---

# Formation face cam — recette réutilisable

## When to Use

L'utilisateur fournit **une vidéo de quelqu'un qui parle face caméra** (formation,
coaching, explication) et veut une version **dynamique verticale** avec sous-titres
karaoké, titres et **schémas qui apparaissent aux moments clés**. C'est une demande
**footage-led** (on monte un footage existant), pipeline `hybrid`.

Construit et validé sur le projet `lacher-prise-entreprise` (source `original-lucas.mp4`,
3:49 → 3:02). Voir ce projet comme exemple de référence complet.

## Principe de design

- **Lucas plein-bleed** par défaut ; il passe en **vignette PiP en haut** uniquement
  pendant un schéma (le schéma occupe le panneau bas). Un seul schéma à la fois.
- **Jump-cuts** = on resserre les silences → condense la durée ET donne le rythme TikTok.
- **Sous-titres karaoké** mot-à-mot, brûlés, en bas.
- **Schémas gated sur la voix** : chaque élément (colonne, nœud, question, sortie)
  n'apparaît, lentement, que **quand la voix le mentionne**. Jamais avant (sinon ça spoile).
- Style `flat-motion-graphics` (accent violet/indigo + rose), thème déjà dans Remotion.

## Prerequisites

| Besoin | Détail |
|---|---|
| Binaires | `ffmpeg` + `ffprobe` dans le PATH (`brew install ffmpeg`) |
| Python | `.venv/bin/python` + `pip install faster-whisper` (transcription locale) |
| Remotion | `remotion-composer/` avec `node_modules` (Node ≥ 18, `npx`) |
| Composition | `remotion-composer/src/LacherPrise.tsx` (+ `src/components/schemas/*`) |
| Schéma artefacts | `schemas/artifacts/*.schema.json` (valider chaque artefact) |
| Scripts | `skills/recipes/formation-face-cam/scripts/0X_*.py` |

Préflight d'abord (cf. `AGENT_GUIDE.md`): `registry.provider_menu_summary()`. Si `ffmpeg`
ou la transcription manquent, les installer AVANT (c'est un blocage dur, le signaler).

## Process

Toutes les commandes se lancent depuis la racine du repo. Variables :
`SRC` = vidéo source, `PROJ` = nom kebab-case du projet. Python = `.venv/bin/python`,
ffmpeg via `PATH="/opt/homebrew/bin:$PATH"` si besoin.

### 0. Workspace + brief/script/scene_plan (stages hybrid)
Crée `projects/<PROJ>/{artifacts,assets/{images,video,audio,music},renders}`, copie la
source en `assets/video/source.mp4`. Produis `brief` → `script` → `scene_plan`
(valider contre `schemas/artifacts/`), avec `render_runtime: "remotion"` (présenter
Remotion vs HyperFrames à l'utilisateur — HARD RULE). **Gate créatif**: faire valider
concept + designs des schémas + palette AVANT de construire.

### 1. Transcription mot-à-mot
```bash
.venv/bin/python skills/recipes/formation-face-cam/scripts/01_transcribe.py "$SRC" "$PROJ"
```
→ `artifacts/source_words.json` + `source_transcript.json`. Lis le transcript pour
repérer la structure et les 3–5 moments qui méritent un schéma.

### 2. Plan de jump-cut (atteindre la durée cible)
```bash
.venv/bin/python skills/recipes/formation-face-cam/scripts/02_cut_plan.py "$SRC" "$PROJ"
# args optionnels: noise_dB(-30) min_sil(0.35) pad(0.07). Ajuste min_sil/pad pour viser la durée.
```
→ `artifacts/cut_plan.json`. Vise `new_duration` ≈ cible (ex. 180s).

### 3. Anchor cut (vidéo resserrée, image+son synchrones)
```bash
.venv/bin/python skills/recipes/formation-face-cam/scripts/03_make_tight.py "$SRC" "$PROJ"
# args optionnels: W H FPS (def 608 864 30). Garde l'aspect natif; Remotion gère le 9:16.
```
→ `assets/video/lucas_tight.mp4`. **VÉRIF OBLIGATOIRE** affichée: `nb_read_frames / FPS ≈ duration`.
⚠️ Ne jamais revenir au filtre `select+setpts` (désync). Voir mémoire [[ffmpeg-jumpcut-trim-concat]].

### 4. Sous-titres karaoké
```bash
.venv/bin/python skills/recipes/formation-face-cam/scripts/04_captions.py "$PROJ"
```
→ `assets/captions.json` (remap sur la même timeline → calé sur la voix).

### 5. Caler les schémas sur la voix
Pour chaque schéma et chaque élément, trouve l'instant exact où la voix le dit :
```bash
.venv/bin/python skills/recipes/formation-face-cam/scripts/05_find_triggers.py "$PROJ" \
  "charge réelle" "charge mentale" "retours négatifs" "centrer sur vos valeurs"
```
Copie `scripts/timeline.template.json` → `projects/<PROJ>/artifacts/timeline.json` et
remplis `schemas[]` (inSeconds/outSeconds + `steps`), `sections[]`, titres.
**`steps` = (instant `new` de la voix) − `inSeconds`** (secondes locales). `inSeconds`
= ~1s avant le 1er élément, pas plus tôt.

### 6. Composants de schémas Remotion (LE travail créatif par vidéo)
Les 4 composants `S1..S4` dans `remotion-composer/src/components/schemas/` sont **un
template à adapter au contenu** :
- `ChargeBalance` (comparaison/balance) · `ViciousCycle` (boucle de nœuds) ·
  `ThoughtFilter` (flux décision) · `MethodSteps` (checklist + swap).
- Pour une AUTRE vidéo : réécris le texte/structure de ces composants pour tes notions
  (ou crée-en de nouveaux et ajoute un `kind` dans `SchemaSwitch` de `LacherPrise.tsx`).
- Règle d'or : chaque composant prend `steps` et **révèle chaque élément via un spring
  lent** `spring({frame: frame - at*fps, fps, config:{damping:22, stiffness:60}})`.
- Mécanique PiP, titres, chips, captions, fond flouté : déjà gérés par `LacherPrise.tsx`
  (rien à toucher en général).

### 7. Props + QA stills + rendu
```bash
.venv/bin/python skills/recipes/formation-face-cam/scripts/06_build_props.py "$PROJ"
cd remotion-composer
# QA RAPIDE (avant le rendu complet) — vérifie le gating à des frames clés :
npx remotion still LacherPrise /tmp/qa_s1early.png --props=lacher_props.json --frame=$((22*30))
# ... un still "tôt" (doit être quasi vide) + un "plein" par schéma.
# RENDU COMPLET (voix, sans musique) :
npx remotion render LacherPrise ../projects/$PROJ/renders/video_voice.mp4 --props=lacher_props.json --concurrency=4
cd ..
```
Inspecte les stills (lis les PNG) : à l'ouverture d'un schéma seul le titre doit être
visible ; les éléments se dessinent quand la voix les nomme.

### 8. Musique + mix
Ordre de préférence (présenter à l'utilisateur, cf. AGENT_GUIDE music plan) :
1. `music_library/` (track fournie) ; 2. génération API `music_gen` (ElevenLabs) /
`suno_music` ; 3. **royalty-free `pixabay_music`** (gratuit, sans clé — fiable).
> Sur le projet de réf, ElevenLabs ET Suno ont renvoyé **401** (clés sans accès Music).
> Fallback utilisé: `pixabay_music`. Toujours charger `.env` via
> `load_dotenv(dotenv_path="<repo>/.env")` (find_dotenv casse en heredoc).
```bash
# exemple pixabay (royalty-free) :
.venv/bin/python -c "from dotenv import load_dotenv; load_dotenv(dotenv_path='$PWD/.env'); \
from tools.tool_registry import registry; registry.discover(); \
print(registry._tools['pixabay_music'].execute({'query':'calm inspiring corporate piano background', \
'min_duration':90,'max_duration':240,'output_path':'projects/$PROJ/assets/music/bed.mp3'}).success)"
# mix sous la voix (volume bas, fondus) :
.venv/bin/python skills/recipes/formation-face-cam/scripts/07_mix_music.py "$PROJ" 0.08
```
→ `renders/final.mp4`. Volume musique conseillé **0.08** (l'utilisateur de réf trouvait
0.15 trop fort).

### 9. Artefacts + checkpoints + QA final
Produis/valide `asset_manifest`, `edit_decisions`, `render_report`, `final_review`
(contre `schemas/artifacts/`), écris les checkpoints via `lib/checkpoint.py`. Vérifie
`final.mp4` au ffprobe (1080×1920, `nb_read_frames/30 ≈ duration`, audio présent) et
extrais 1–2 frames pour confirmer le bout-en-bout.

## Self-Evaluation (avant de livrer)

| Critère | 1–5 |
|---|---|
| Anchor cut synchrone (nb_frames/fps ≈ durée, lèvres calées) | |
| Durée finale ≈ cible demandée | |
| Sous-titres karaoké calés sur la voix, lisibles, hors visage | |
| Chaque schéma apparaît APRÈS l'intro de sa notion (zéro spoil) | |
| Éléments internes révélés au mot prononcé, lentement | |
| PiP propre (Lucas + schéma lisibles), 1 schéma à la fois | |
| Musique présente mais discrète, voix intelligible | |
| Tous les artefacts valident contre leur schéma | |

Vise ≥4 partout. Si un schéma spoile → recale `inSeconds`/`steps` (étape 5) et re-rends.

## Common Pitfalls

- **`select+setpts` pour les jump-cuts** → vidéo comprimée + désync. Utiliser trim+concat (étape 3).
- **Schémas/éléments à offsets fixes depuis le début de fenêtre** → spoil. Toujours gater via `steps` dérivés de la voix (étape 5).
- **Révélations trop rapides** → garder spring lent (damping 22 / stiffness 60).
- **Oublier de re-copier `lucas_tight.mp4` dans `public/`** après un nouveau cut (l'étape 6/`06_build_props.py` le fait).
- **`find_dotenv()` en heredoc** → AssertionError ; passer `dotenv_path` explicite.
- **Croire la registry sur la dispo musique** : `status=available` = clé présente, pas forcément autorisée (401). Tester réellement.
- **`projects/` est gitignored** : les intermédiaires ne sont pas committés (un `git clean -x` les supprime). Les composants Remotion, eux, sont sous `remotion-composer/src/` (versionnés).

## Fichiers clés (template réutilisable)

- Composition : `remotion-composer/src/LacherPrise.tsx` (PiP, titres, chips, captions, fond flouté)
- Schémas : `remotion-composer/src/components/schemas/{ChargeBalance,ViciousCycle,ThoughtFilter,MethodSteps,theme}.tsx`
- Enregistrement : `<Composition id="LacherPrise" .../>` dans `remotion-composer/src/Root.tsx`
- Scripts : `skills/recipes/formation-face-cam/scripts/`
- Projet de référence : `projects/lacher-prise-entreprise/` (tous les artefacts + assets)

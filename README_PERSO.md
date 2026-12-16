# OpenMontage — installation sur un nouveau poste (fork perso)

Ce fork ajoute à OpenMontage les skills volley (`volley-highlights`, `volley-match-stats`),
la composition Remotion `SM3Hype`, la recette `formation-face-cam` et des règles pour Claude
dans `.claude/rules/`. Ce guide dit quoi faire pour retrouver le même résultat sur un autre
ordinateur. L'installation générale d'OpenMontage est dans le [README](README.md#quick-start).

## 1. Comptes (avant tout)

Projet perso : tout se fait avec les comptes personnels, jamais les comptes pro.

```bash
claude auth status          # compte Claude perso (sinon /login dans Claude Code)
gh auth status              # compte actif : TwanoO67
```

## 2. Cloner le fork

```bash
git clone https://github.com/TwanoO67/OpenMontage.git
cd OpenMontage
git remote rename origin fork
git remote add origin https://github.com/calesthio/OpenMontage.git   # upstream, lecture seule
git config --local user.email "<email perso>"                       # pas l'email pro
```

On pousse sur `fork`, jamais sur `origin`. Mise à jour depuis l'upstream :
`git fetch -p origin && git rebase origin/main`.

## 3. Dépendances

Prérequis : Python 3.10+, Node.js (version de `.node-version`), FFmpeg (`brew install ffmpeg`).

```bash
make setup                  # .venv, requirements.txt, npm install dans remotion-composer/, .env
.venv/bin/python -m pip install scipy faster-whisper gdown
```

Les trois paquets ajoutés servent aux skills perso et ne sont pas dans `requirements.txt` :
- `scipy` : recalage audio entre caméras (`sync_audio.py`) ;
- `faster-whisper` : transcription locale (recette formation, moments drôles en GoPro) ;
- `gdown` : lire le dossier Drive des vidéos volley.

L'interpréteur du projet est `.venv/bin/python` : le `python3` système n'a pas les paquets.

## 4. Clés d'API (`.env`)

Le `.env` n'est pas dans git : le recopier depuis l'ancien poste, ou repartir de
`.env.example`. Clés utilisées jusqu'ici :

| Clé | Sert à |
|---|---|
| `PIXABAY_API_KEY` | musique des vidéos hype (gratuit) |
| `ELEVENLABS_API_KEY` + `ELEVENLABS_API_BASE=https://api.eu.residency.elevenlabs.io` | voix ; la clé est à résidence UE (sans la base : 401). L'API Music est refusée en UE |
| `PEXELS_API_KEY`, `UNSPLASH_ACCESS_KEY` | images et vidéos de stock |
| `FAL_KEY`, `GOOGLE_API_KEY`, `OPENAI_API_KEY`, `HF_TOKEN`… | génération d'images et de vidéos, selon les projets |

## 5. Données (hors git)

| Dossier | Contenu | Où le récupérer |
|---|---|---|
| `sources/<projet>/` | rushes originaux (plusieurs dizaines de Go) | dossier Drive volley (un sous-dossier par match) ; les autres projets ne sont pas sauvegardés |
| `projects/<projet>/` | intermédiaires : feuilles de match, détections, props Remotion, musiques | copier depuis l'ancien poste, seulement pour reprendre un ancien projet |

Sans `projects/`, un nouveau match repart de zéro : les skills et les règles suffisent.

## 6. Spécifique au poste de travail pro (à ignorer chez soi)

Derrière le proxy d'entreprise, les appels HTTPS de Python échouent
(`CERTIFICATE_VERIFY_FAILED`). Il faut alors exporter les certificats du trousseau et pointer
dessus :

```bash
security find-certificate -a -p /Library/Keychains/System.keychain \
  /System/Library/Keychains/SystemRootCertificates.keychain > ca.pem
export SSL_CERT_FILE=$PWD/ca.pem REQUESTS_CA_BUNDLE=$PWD/ca.pem
```

Les pages FFVB se lisent alors avec `curl --cacert ca.pem`. Sur un réseau perso, rien de tout ça.

## 7. Ce que Claude retrouve tout seul

Commités dans le dépôt, chargés à chaque session :
- `.claude/rules/volley-sm3-ffvb.md` : scores, feuille de match, championnat et coupe sur le
  site de la FFVB ;
- `.claude/rules/volley-videos.md` : validation des actions et style des vidéos hype ;
- `.claude/rules/workspace-env.md` : comptes, rangement des fichiers, environnement, ffmpeg ;
- les skills `.agents/skills/volley-*` (copies dans `.claude/skills/`) et
  `skills/recipes/formation-face-cam/`.

La mémoire automatique de Claude (`~/.claude/projects/…/memory/`) reste propre à chaque
poste : tout ce qui compte a été recopié dans les règles ci-dessus.

## 8. Vérifier l'installation

```bash
.venv/bin/python -c "import numpy, scipy, faster_whisper, PIL; print('python ok')"
cd remotion-composer && npx tsc --noEmit -p . && cd ..
ffmpeg -version | head -1
```

Puis, dans Claude Code : « liste les skills volley disponibles ».

---
name: volley-highlights
description: Repérer et valider les belles actions (attaques gagnantes, blocks, défenses, balle de match) dans des vidéos amateur de volley filmées au smartphone, puis monter un clip de motivation/hype calé sur la musique (Remotion SM3Hype). Use when the user gives volleyball match footage and wants highlights, a hype/motivation video for their team, or best rallies of a given player (jersey number).
metadata:
  tags: volleyball, sport, highlights, hype, remotion, ffmpeg, footage-analysis
---

# Volley highlights — du match brut au clip de motivation

Méthode éprouvée sur le projet `sm3-debut-saison` : 3 sets de 24 min en HEVC 1080p, filmés au
smartphone depuis le bord du terrain, montés en un clip de 84 s. Le pipeline OpenMontage
`cinematic` sert de cadre : proposition → repérage → montage → rendu.

Ce qu'il faut retenir : **un repérage automatique ou par sous-agent rate souvent la moitié
des actions**. Chaque action doit être vérifiée image par image au niveau du filet, avec les
critères ci-dessous, avant d'entrer dans le montage.

## 0. Avant tout : questions à poser / à vérifier

- **D'abord la FFVB** (règle `.claude/rules/volley-sm3-ffvb.md`) : scores par set, feuille de match électronique (tours au service = gagnant de chaque point), prochains matchs du championnat ET de la coupe, classement. Ne pas les demander au joueur.

- Couleurs du maillot de l'équipe (ex. SM3 Sélestat : noir + violet, « SELESTAT VOLLEY »).
- Score final, adversaire et date du prochain match (pour les textes de fin).
- Joueurs à mettre en avant (numéros de maillot).
- **Ne jamais supposer** que « la caméra filme toujours notre camp ». Les équipes **changent de
  côté à chaque set**. Vérifie sur une image pleine résolution de chaque set où se trouve
  l'équipe (premier plan ou derrière le filet).

- **Économie de tokens, à demander AVANT de filmer ou d'analyser :**
  - la feuille de match ou les scores officiels par set ;
  - l'effectif complet (numéro, prénom, poste) et les rotations de début de set ;
  - un repère sonore pendant le match sur les belles actions (claquement de mains, « top ! » près du téléphone), détectable gratuitement dans le son ;
  - un cadrage qui montre les DEUX camps (un camp hors champ rend les fins de point illisibles et force des relectures).

## 0 bis. Budget tokens — la passe unique (à appliquer par défaut)

Bilan du projet sm3-asvs : environ 37 sous-agents à 110 000-270 000 tokens chacun, soit **environ 6 millions de tokens**, presque tout en lecture d'images.
Le gaspillage principal : **les 118 échanges ont été revus 6 fois** (catalogue, enrichissement, validation des plans, joueurs, stats, corrections).

**Nouvelle règle : une seule passe visuelle par tranche, qui remplit une fiche complète par point.**
Les vidéos (collective, par joueur, bêtisier) et les stats (skill `volley-match-stats`) se dérivent ensuite des fiches, **sans revoir les images**. Seuls les plans retenus pour une vidéo ont droit à une validation ciblée.

Fiche par point (`artifacts/points/set<N>_<tranche>.json`) :
```json
{"rally_id","set","t_serve","t_end","server":"SEL|ADV","server_player","winner","score_after",
 "last_touch","action","blocked_attacker","actors":[{"t","player","action","quality"}],
 "highlight":0-10,"blooper":0-10,"flop":{"player","tip"}|null,
 "clip":[start,end],"peak","zoom_center","zoom","confidence","note"}
```

Leviers, du plus rentable au moins rentable :
1. **Passe unique avec fiche complète** (gain estimé : 60 à 70 %). Jamais de passe « catalogue » séparée, ni d'enrichissement ou d'identification des joueurs séparés.
2. **Pré-traitement local, sans tokens** (gain : 20 à 40 %), avant tout agent. **Script prêt : `scripts/rally_detect.py`** (voir le mode d'emploi plus bas).
   - découpage des échanges : coups de sifflet (`audio_scan.py`), mouvement à l'image, serveur isolé derrière sa ligne de fond. Un signal de pixels suffit : joueur sombre dans la zone de service, comme `sig.py` du projet sm3-asvs ;
   - gagnant de chaque point = qui sert ensuite, puis contrôle du total contre le score officiel. C'était la partie la plus coûteuse ;
   - vignettes pré-découpées par fin d'échange (crop 640 px sur la zone utile, 8 à 12 images), que l'agent lit directement.
3. **Modèle moins cher pour le gros du visionnage.** Agents de passe unique avec `model: "sonnet"` (ou `haiku` pour le seul découpage). **Opus seulement** pour la validation des plans retenus et les cas ambigus.
4. **Images petites et ciblées.** Pas de planches 1 img/s de tout le match pour les agents (environ 1 500 tokens par planche). Des crops de 640 px, peu d'images par vignette, et seulement sur la fin d'échange et le service.
5. **Moins de gaspillage.**
   - Tranches courtes (environ 20 points).
   - Écriture au fil de l'eau.
   - En cas de limite d'usage, reprise par `SendMessage` vers le même agent.
   - Garder le contexte principal léger : déléguer la lecture d'images, ne lire soi-même que des vignettes de contrôle.

Ordre de grandeur visé : **diviser la consommation par 3 à 5** pour le même résultat.

### `rally_detect.py` — mode d'emploi (0 token)

```bash
S=.agents/skills/volley-highlights/scripts/rally_detect.py
# 1. extraction : silhouettes (soustraction de fond, caméra fixe) + son, environ 2-4 min/set, cache features.npz
python $S extract projects/<id>/assets/proxy/set1/proxy.mp4 projects/<id>/artifacts/detect/set1
# 2. détection : services, côté qui sert, gagnant (= qui sert ensuite), score, points douteux
python $S detect projects/<id>/artifacts/detect/set1 --first-server SEL --official 25-14 [--clips SOURCE_1080p.mp4]
#    -> rallies.json, report.txt, verify/Rxx.jpg (vignettes 640 px des seuls points douteux, avec --clips)
# 3. si le score reconstitué est inversé : regarder UNE vignette du « service le plus sûr » indiqué, puis
python $S detect ... --label R31=ADV
# 4. après un match annoté (fiches de points), ré-entraîner le modèle de sifflet :
python $S train detect/set1 "stats/set1_*.json" detect/set2 "stats/set2_*.json"
```

Fonctionnement :
- **Services.** L'arbitre siffle avant chaque service (98 % des services suivent un sifflet de 2 à 4 s). Un modèle logistique (`serve_model.json`, entraîné sur sm3-asvs, 461 sifflets) distingue le sifflet de service du sifflet de fin : après un sifflet de service, les joueurs restent immobiles.
- **Côté qui sert.** La formation des joueurs entre le sifflet et la frappe se range en 2 familles, « nous servons » et « nous réceptionnons » (k-means sur une grille 16x16), qu'on nomme ensuite. Pureté des familles : 96 à 100 %.

Résultats sur sm3-asvs (chaque set testé avec un modèle entraîné sur les 2 autres) :

| Set | Services retrouvés | Bon côté (familles bien nommées) | Fausses alertes |
|---|---|---|---|
| 1 | 85 % | 100 % | 3 |
| 2 | 83 % | 100 % | 8 |
| 3 | 68 % | 96 % | 13 |

Limites et parades :
- **Fausses alertes.** Sifflets pendant les temps morts, ou échauffement. Elles sont élaguées au total officiel (`--official`) et listées dans `to_verify`.
- **Services manquants.** Un « échange » de plus de 60 s est marqué « point manquant ? ».
- **Règles du jeu utiles (confirmées par le joueur).**
  - Le serveur a **au plus 8 s après le sifflet** de l'arbitre pour frapper. La fenêtre « sifflet → service » est donc de 0 à 8 s, et le script la respecte.
  - Un échange peut durer **plus de 30 s**, jusqu'à environ 50 s, auxquelles s'ajoute la préparation du service suivant. 50 s entre deux services n'est donc pas un indice de point manquant.
  - Un point peut être donné **sans échange** : faute de rotation ou de position au service, sanction. Si le total reste inférieur au score officiel après vérification, note « point non localisé » au lieu d'inventer un échange.
- **Faux services typiques (vérifiés par le joueur sur sm3-asvs).** Un joueur qui ramène ou renvoie le ballon au serveur adverse (à la main ou au pied) entre deux points. Avant d'ajouter un point d'après le script, fais confirmer par une image ou par le joueur. Le joueur peut regarder lui-même un extrait découpé par ffmpeg : 0 token.
- **Nommage inversé des familles.** Ça arrive si le 1er service détecté est une fausse alerte. Une seule image suffit à corriger, avec `--label`.
- **Usage.** C'est un BROUILLON de découpage et de score. La passe unique Sonnet part de `rallies.json` et ne vérifie visuellement que les points `to_verify` et les fins d'échange (pour le dernier toucher).


## 1. Préparer les sources (par set)

```bash
# Rotation : le téléphone écrit parfois un mauvais drapeau (ex. -90 → image en portrait)
ffprobe -v error -select_streams v -show_entries stream=width,height:stream_side_data=rotation -of json SET.mp4
# Extraire 1 image pleine résolution et regarder : équipe au premier plan ? image droite ?
ffmpeg -v error -ss 300 -i SET.mp4 -frames:v 1 -vf scale=1280:-2 check.jpg
```

- Si l'image redressée par ffmpeg est en portrait alors que la scène est en paysage, ajoute
  `transpose=1` en tête de **toutes** les chaînes `-vf` de ce set : proxy, extraits, crops.
- Proxy, planches contact et audio : `scripts/proxy_sheets.sh SET.mp4 projects/<id>/assets/proxy/setN [transpose=1]`.
  Compte environ 5 à 10 min par set de 3 Go. Lance les sets en parallèle, en arrière-plan.
- Repère d'une planche : tuile ligne r, colonne c de `sheet_NNN` ⇒ `t = (NNN-1)*30 + r*6 + c`.

## 2. Indexer les candidats

1. **Audio** : `python -I scripts/audio_scan.py audio16k.wav feat.npy` donne
   - les coups de sifflet (énergie tonale 2 à 4,5 kHz) : début et fin d'échange ;
   - les pics sonores (cris, applaudissements) : point marqué.
   **La célébration tombe 0 à 2 s après l'attaque décisive, pas 5 à 8 s.** Cherche donc
   l'action entre T−3 et T+1 autour d'un pic.
2. **Planches à 1 img/s** : repère les échanges, les sauts au filet, les plongeons et les
   regroupements violets (célébrations). Le début de la vidéo est souvent l'échauffement :
   le vrai match commence quand le score défile.
3. **Pour un joueur précis**, le numéro n'est lisible qu'en plein cadre 1080p, de dos,
   pendant l'élan. Ne pas cropper le côté gauche : la caméra suit souvent le passeur et
   l'attaquant est au bord.

## 3. Valider chaque action (règle d'or)

`python scripts/net_crop.py clip.mp4 <t_peak> out.jpg [--x0 0.1] [--vf transpose=1]`
produit 16 images à 10 img/s, croppées sur le filet, de t−0,6 s à t+1 s.

| Type | Valide si… | Rejeté si… |
|---|---|---|
| **ATTAQUE** | contact visible de notre attaquant, le ballon **passe de l'autre côté et ne revient pas directement** | le ballon n'est pas touché ; il finit dans le filet ; il traverse à peine et revient ; c'est **l'adversaire** qui attaque ; c'est une **passe** du passeur au filet (saut sans frappe) |
| **BLOCK** | le contre **arrête** le ballon, qui retombe **directement chez l'adversaire** | le ballon est touché mais continue sa route ; on ne voit pas où il retombe |
| **DÉFENSE** | plongeon ou manchette spectaculaire **et** relance visible, clip ≥ 2 mesures | clip trop court pour comprendre ; défenseurs qui ne bougent pas |
| **Balle de match** | réception → attaque → geste de l'arbitre → célébration, en 3 mesures | — |

Pièges rencontrés :
- Le `peak` d'un sous-agent est parfois l'instant où **le ballon touche le sol**, pas le
  contact. Recale-le sur la frappe (ralenti et flash doivent tomber sur le contact).
- « Célébration ⇒ point gagné » est une **inférence**. Elle ne suffit pas pour étiqueter
  ATTAQUE ou BLOCK.
- Deux entrées avec le même `start` écrasent le même fichier extrait : donne-leur des
  `start` distincts.
- Mieux vaut 3 actions sûres que 8 douteuses. L'utilisateur, qui connaît le match, repère
  immédiatement une attaque dans le filet.

## 3 bis. Vérification par le joueur : page de revue (en dernier recours)

**Par défaut, Claude analyse lui-même** et ne sollicite le joueur qu'au minimum. Le joueur ne
vérifie que ce que l'analyse n'a pas pu trancher : identité douteuse, gagnant d'un point non
calé, action ambiguë au filet. Pas de « coche les actions que tu veux garder » sur tout le match.

Chaîne d'analyse, sans le joueur :
1. **Point par point officiel** depuis la feuille de match FFVB (règle `.claude/rules/volley-sm3-ffvb.md`) :
   recopier dans `service_boxes.json` les cases des tours au service, **notre formation de
   départ** (postes I à VI) et nos remplacements (poste, entrant, score), puis
   `python -I scripts/review/fdme_seq.py service_boxes.json artifacts/points/sequence_fdme.json`.
   Le score final imprimé de chaque set doit être celui de la feuille. Le PDF se lit avec
   l'outil Read : la grille des postes y est lisible.
   La formation donne **le serveur de chaque point et les 6 joueurs sur le terrain**, sans
   regarder la vidéo. Un point gagné sur notre service sans échange est un ace de ce serveur ;
   plusieurs points d'affilée sur le même tour sont tous servis par lui.
2. **Services détectés** : `rally_detect.py` (section 0 bis) sur le plan large.
3. **Calage** : `python -I scripts/review/align.py align.json artifacts/points/aligned.json`
   (offset par set vers une timeline commune, services ajoutés à la main dans `extra`).
   Il gère les services manqués, les fausses alertes et les familles « qui sert » inversées.
   Synchroniser une 2e caméra avec `scripts/sync_audio.py`.
4. **Validation image** de chaque action candidate (section 3), par Claude.

Quand une vérification est **indispensable**, la présenter avec la page de revue, jamais en
liste de timecodes ni en bobine :
```bash
# items.json depuis les points calés : "only" = les seuls points à trancher, avec question/choix
python -I scripts/review/points_to_review.py cfg.json items.json
# ou écrire items.json à la main (tout extrait vidéo : identité d'un joueur, plan à choisir...)
python -I scripts/review/review_page.py items.json projects/<id>/review/   # puis: open .../index.html
```
- Une carte par question, avec son extrait (du service au service suivant, 26 s max), lu en
  **x1,5**, un seul lecteur à la fois.
- Une **question précise** et des **choix en un clic** (`choices`) plutôt qu'une note libre.
  Mettre dans `hint` ce que Claude pense déjà.
- **Ne jamais demander ce que la feuille dit déjà.** `points_to_review.py` pose par défaut :
  - notre point sur notre service : « Ace du n°X ? Sinon, qui marque ? » ;
  - notre point : « Qui marque ? », avec les 6 joueurs sur le terrain et « faute adverse » ;
  - point adverse : « Qui touche le ballon en dernier ? » (règle du dernier toucher, comme
    `volley-match-stats` : un ballon touché qui ne repasse pas le filet est perdu par ce joueur).
- Test sur sm3-ostwald : on a demandé « qui marque » sur 3 points, alors que la feuille
  donnait le serveur (n°5, deux aces) et le gagnant du 3e (l'adversaire). Avec la formation,
  2 des 3 questions se réduisent à une confirmation.
- Le joueur répond, clique « Copier ma sélection » et recolle des lignes
  `set 1 · 12-8 = 27 : note`.
- La note décrit **le contenu de l'extrait**, pas forcément le point du score affiché : le
  calage peut être décalé d'un point. Pour monter, reprendre la fenêtre exacte de l'extrait,
  puis y localiser l'action décrite.
- Formats des fichiers d'entrée : docstring en tête de chaque script.

## 4. Sous-agents (analyse parallèle par set)

> **Économie de tokens.** Applique d'abord la section « 0 bis » : une passe unique remplit les fiches de point, sur Sonnet, avec des tranches d'environ 20 points. Les consignes ci-dessous s'appliquent à cette passe et à la validation des plans retenus, qui tourne sur Opus.

Un sous-agent par set, lancé en arrière-plan. Son prompt doit contenir :
- les couleurs des deux équipes **et** le côté de chaque équipe **pour ce set**, ou bien la
  consigne de le vérifier ;
- la rotation éventuelle (`transpose=1`) ;
- les chemins du proxy, des planches et de la source, la formule des tuiles, les
  sifflets et pics sonores du set ;
- les critères **stricts** de la section 3 (et les temps déjà utilisés ou rejetés) ;
- le format de sortie JSON
  `{start,end,peak,type,won_by_selestat,quality,zoom_center,desc}`, écrit dans un fichier ;
- une limite de temps (« ≤ 20 min, 3 à 6 entrées sûres »).

Ensuite, **revérifie toi-même** les actions retenues avec `net_crop.py` avant le montage.
En cas de limite d'API, relance l'agent avec `SendMessage` sur un périmètre resserré, sans en
créer un nouveau.

## 5. Musique et structure

- **Pixabay** (`pixabay_music`), gratuit. Derrière le proxy d'entreprise, il faut un bundle
  CA : `security find-certificate -a -p /Library/Keychains/System.keychain /System/Library/Keychains/SystemRootCertificates.keychain > ca.pem`
  puis `SSL_CERT_FILE` et `REQUESTS_CA_BUNDLE`. La musique ElevenLabs est indisponible avec
  une clé EU (403).
- Télécharge 3 candidats, puis `python -I scripts/beats.py track.mp3` pour obtenir le BPM,
  la phase et l'énergie par mesure. Choisis un morceau avec une intro calme, du drive et
  une **vraie fin**. Raccourcis-le en coupant **sur une barre de mesure** (une partie A,
  puis une reprise vers la fin).
- Structure de 84 s qui a fonctionné (1 mesure = 2,26 s à 106 BPM) :
  - **mesures 0 à 4** : intro en titres (« Tout l'été, on l'a attendu » → « Premier match. Premier test. » → nom de l'équipe), sur une célébration ralentie et assombrie ;
  - **mesures 4 à 12** : set 1 ; **12 à 22** : set 2 ; puis un focus sur un joueur (« N°27 · INARRÊTABLE. ») ; puis le set 3 ;
  - **balle de match** sur 3 mesures, puis « 3 – 0 / VICTOIRE » sur l'accolade ;
  - « Et ce n'est qu'un début. », puis la fin : « Ce soir 20h / SM3 vs ASVS », « Même faim. Même équipe. », « Allez Sélestat ! » ;
  - action phare = **2 mesures** avec ralenti (0,3x pendant 1,3 s, le contact à 1,6 s) ; enchaînement rapide = **1 mesure** ;
  - messages inspirants en surimpression (`stamp`), en haut de l'image, 1 mesure, sur le début d'un clip, jamais sur l'impact.

## 6. Montage Remotion (`remotion-composer/src/SM3Hype.tsx`)

Composition `SM3Hype` (1920x1080, 30 img/s), déjà enregistrée dans `Root.tsx`. Elle gère :
- un ralenti en 3 sous-séquences, avec `trimBefore` et `playbackRate` ;
- un zoom vers `zoomCx` et `zoomCy` ;
- une secousse et un flash à l'impact ;
- des bandes noires pendant le ralenti ;
- l'étalonnage violet ;
- l'étiquette d'action (`label`, libre, ex. « BALLE DE MATCH ») et le repère de set (`setTag`) ;
- les titres `intro`, `stamp`, `score` et `outro` ;
- la musique découpée en parties.

Zoom : environ 1,35 quand l'action est au premier plan, 1,5 à 1,6 quand elle est derrière le
filet.

1. Extraire les clips : `python -I scripts/extract_clips.py <set> SET.mp4 highlights_setN.json <subdir> [transpose=1]`.
   Les fichiers doivent être sous `remotion-composer/public/`. **Remotion refuse les `file://`**,
   musique comprise : copie-la dans `public/`.
2. Écrire `plan.json` (voir `plan_example.json`).
   - Les entrées `{set,start,bar,bars,...}` lisent `highlights_setN.json`. On peut y
     surcharger `peak`, `zc` et `label`.
   - Les entrées `{bar,bars,raw:{src,srcFrom,...}}` servent aux clips retravaillés à la main.
3. Générer les props :
   `HL_DIR=<dir des highlights> HL_BPM=106 HL_PHASE=0.29 HL_CUT_BAR=28 HL_RESUME_BAR=38 HL_MUSIC_END=106.7 HL_MUSIC=sm3/music.mp3 python scripts/build_props.py plan.json remotion-composer/sm3_props.json`.
4. Vérifier des images fixes (`npx remotion still ... --frame=N --scale=0.5`), puis faire le rendu :
   `npx remotion render src/index.tsx SM3Hype out.mp4 --props=sm3_props.json --codec=h264 --crf=18 --concurrency=6`.
5. Livrables :
   - normaliser le son : `-af loudnorm=I=-14:TP=-1.5:LRA=11`, avec la vidéo en `-c:v copy` ;
   - produire une version WhatsApp d'environ 40 Mo : `-crf 24 -maxrate 4M -bufsize 8M`.
6. Contrôler le rendu :
   - une planche de toute la vidéo à 0,5 img/s ;
   - des tuiles à 5 img/s autour de chaque impact, pour vérifier que l'étiquette tombe bien sur une vraie frappe.

## 7. Itérations utilisateur

L'utilisateur relit avec des timecodes (« à 40 s le block n'arrête pas le ballon »).
Retrouve le clip correspondant avec `bar(k) = B0 + k*BAR`. Garde intacte la partie qu'il
valide (« très bien jusqu'à 38 s »), et ne remplace que les plans signalés, par des actions
**revalidées** selon la section 3.

## 8. Vidéos par joueur (leçons du projet sm3-asvs)

- **Effectif d'abord.** Le serveur, isolé derrière sa ligne de fond, est le meilleur moment pour lire un numéro. L'ordre de service, qui se répète à chaque tour de rotation, permet ensuite de recouper.
- **Signes distinctifs.** Note pour chaque joueur la barbe, le bandeau, les chaussures, les manches. Méfie-toi des sosies, comme le 5 et le 7 au même look.
- **Lectures de loin.** Un « 22 » est souvent un 28, un « 17 » souvent un 27.
- **Revérifier l'identité de CHAQUE plan,** y compris ceux repris d'une validation antérieure. Une validation de la vidéo collective ne vaut pas pour l'identité du joueur : une balle de set attribuée au 27 était du 28.
- **Un flop accusé à tort est pire qu'un flop manquant.** Rejette le flop au moindre doute : sur Guigz, 2 flops sur 2 étaient faux.
- **Format feel good.** Environ 2/3 de positifs et 1/3 de flops. Section « À TRAVAILLER » avec un conseil court (≤ 32 caractères pour tenir sur une ligne). La meilleure action à la fin.
  Builder : `scripts/examples/build_player_sm3-asvs.py` (copie du projet sm3-asvs, chemins et données en dur à adapter), avec les plans validés dans `shots/player_<n>.json` (champ `video_label` pour forcer l'étiquette) et les prénoms dans `players/names.json`.
- **Peu d'actions (≤ 2) :**
  - pas de « LE MEILLEUR POUR LA FIN » ;
  - plans dans l'ordre chronologique et plus longs (5 unités, 7 pour le dernier, avec 2,8 s de contexte avant le geste) ;
  - intro sur une célébration d'équipe.
  C'est géré automatiquement par `build_player.py`.
- **Vocabulaire technique :** ne nomme le geste que si tu l'as vu. Par exemple, « réception à 10 doigts » (touche haute) n'est pas une « manchette ». En cas de doute, mets un label générique (« RÉCEPTION »).

## 9. Leçons du projet sm3-frat-after-movie (2 caméras, salle extérieure)

- **Rotation** : `transpose=1` n'est pas universel. Sur IMG_0002 (drapeau -90), c'est `transpose=2` qui redressait l'image. Teste les deux sur une image.
- **`rally_detect.py` dans une autre salle** : les services restent trouvés à environ 80 %, mais le vainqueur des points est faux (scores 15-30 et 9-33 pour 21-25). Il faut nommer les familles avec `--label` sur une image, puis traiter le score comme non fiable. Sers-t'en seulement pour découper les échanges.
- **Planches 320 px d'un plan large au téléphone** : les agents Sonnet n'y valident presque rien (0 à 2 actions par set, environ 150 000 tokens chacun).
- **GoPro au poteau du filet** (grand angle, joueurs grands à l'image), à privilégier pour repérer et valider.
  - Recalage sur le téléphone avec `scripts/sync_audio.py A.wav B.wav` (corrélation de l'enveloppe 1,5-5 kHz). Pic environ 8 fois au-dessus du bruit.
  - Chapitres GoPro : n'utilise pas `-f concat -ss` pour extraire (lent, erreurs HEVC). Calcule le chapitre et l'offset local à partir des durées cumulées.
- **Règle de validation efficace avec la GoPro** : frappe ou contre visible au filet, ballon qui ne revient pas, PUIS regroupement ou bras levés de notre équipe dans les 2 à 6 s (bande de 6 s à 2 i/s). Si l'échange continue, ce n'est pas le point final.
- **`net_crop.py`** coupe le haut de l'image. Il ne convient pas aux caméras basses où le filet est en bas du cadre.

## 10. Leçons du projet sm3-haguenau-coupe (iPhone dans l'axe du filet + GoPro au poteau, 4 sets, nuit en autonomie)

Méthode qui a marché, de bout en bout sans le joueur (scripts dans `projects/sm3-haguenau-coupe/artifacts/`) :
1. **Bornes des sets = sessions GoPro.** La GoPro est relancée à chaque pause : sa session k = le set k. Les heures de la feuille (« Début/Fin ») et les grands silences de sifflets sont moins fiables : un découpage du set 4 décalé de 3 min a fait perdre ses 6 premiers points.
2. **Sifflets : prendre l'audio de la GoPro** (près de l'arbitre), seuil au 98e percentile : ~2 sifflets par point. Sur l'iPhone, la moitié manquait.
3. **Les agents ne savent PAS dire qui gagne un point** sur ces plans (encore confirmé : 4 agents Sonnet, ~600 k tokens, 80 à 90 % de « SEL ») : les deux équipes se regroupent après chaque point. Ne leur demande pas le gagnant.
4. **Ce qu'ils savent faire** sur une planche « intervalle entier » (16 images GoPro réparties du service au service suivant + 8 iPhone, `make_strips2.py`, ~1 000 tokens) : repérer les **temps morts**, les **fins de set**, les intervalles qui contiennent **deux échanges** (service manqué par la détection) et les célébrations fortes.
5. **Recalage par comptage** (`align3.py`) : chaque intervalle contient 0, 1, 2 ou 3 échanges ; programmation dynamique contrainte par le total officiel et surtout par les **temps morts de la feuille** (on sait après quel point chacun a eu lieu). Les 13 temps morts du match sont tombés juste.
6. **Choix des actions** : classer nos points gagnés par les cris du public (iPhone, 300-2500 Hz, max dans la fenêtre du point), puis **valider soi-même** (Opus) une planche par candidat, 18 GoPro + 6 iPhone de -9 s à +1,5 s du pic (`make_check.py`, ~1 800 tokens). Environ 1 candidat sur 3 est un temps mort ou un échange illisible ; les bons sont de longs échanges, des attaques, des défenses qui finissent sur notre regroupement.
7. **Avant d'écrire un score sur un accéléré**, compter soi-même les fins d'échange entre le début de l'accéléré et l'ancre (temps mort, fin de set) sur les planches « intervalle entier » : au set 4, l'accéléré commençait un point trop tard (« 19-19 » affiché à 20-19).
- `public/<dossier>` de Remotion : un dossier PAR projet (`sm3hagc`, pas `sm3hag` déjà pris par un autre match), sinon des extraits d'un autre match sont réutilisés sans bruit.
- Chapitre GoPro pas encore sur le Drive : extraire depuis le `.LRV` (768x432) en attendant, et le signaler.

# Poste de travail OpenMontage (projet perso)

## Comptes

Projet personnel : avant tout commit, push, PR ou appel `gh`, vérifier que Claude
(`claude auth status`), `gh` (`gh auth status`, compte `TwanoO67`) et git
(`git config user.email`) utilisent le compte **perso**, pas le compte professionnel.
- Email git faux : le corriger au niveau du dépôt (`git config --local user.email …`), jamais
  dans le `~/.gitconfig` global, et le signaler.
- Compte Claude ou `gh` pro : s'arrêter et demander de changer de compte.
- Push sur le fork `TwanoO67/OpenMontage` (remote `fork`), jamais sur `origin` (upstream).
- Ne jamais pousser ce qui documente des outils internes de l'employeur (ex. animaniac, gardé
  dans la branche locale `local/animaniac`) : le fork est public.

## Rangement des fichiers

- Originaux (rushes, photos) **uniquement** dans `sources/<projet>/` (ignoré par git), avec un
  manifeste `sources/<projet>/SOURCES.md`. Jamais dans `projects/`.
- Les vidéos volley/SM3 sont sauvegardées sur un dossier Drive public (un sous-dossier par
  match ; demander le lien au joueur). Avant de supprimer un original local, lister ce dossier
  (`gdown.download_folder(id=..., skip_download=True)`) et ne supprimer que ce qui y figure.
  Les autres projets n'y sont pas sauvegardés.
- Intermédiaires réutilisables (timings, transcriptions, musique, scripts, snapshots de props
  Remotion) dans `projects/<projet>/` (`assets/`, `artifacts/`, props dans
  `artifacts/remotion_props/`). Jamais de props JSON à la racine de `remotion-composer/`.
- Fichiers temporaires (clips dans `remotion-composer/public/<x>/`, proxys, planches, images de
  contrôle, rendus remplacés, extraits wav) : proposer de les supprimer après validation. Le
  disque s'est rempli à 83 % (~90 Go libérés au dernier ménage).

## Environnement

- Interpréteur du projet : `.venv/bin/python` (le `python3` système n'a ni `requests` ni PIL).
- ffmpeg n'a pas `drawtext` : incruster du texte via une image PNG (PIL) en overlay.
- Derrière un proxy d'entreprise, `CERTIFICATE_VERIFY_FAILED` : exporter les certificats du
  trousseau (`security find-certificate -a -p /Library/Keychains/System.keychain
  /System/Library/Keychains/SystemRootCertificates.keychain > ca.pem`) et pointer
  `REQUESTS_CA_BUNDLE` / `SSL_CERT_FILE` dessus. Inutile hors proxy.
- Clé ElevenLabs à résidence UE : `ELEVENLABS_API_BASE=https://api.eu.residency.elevenlabs.io`
  (sinon 401). L'API Music répond 403 en UE : prendre la musique sur Pixabay (gratuit).

## ffmpeg : jump-cuts

Pour retirer des silences, utiliser `trim`/`atrim` + `concat` (entrées entrelacées
`[v0][a0][v1][a1]…concat=n=N:v=1:a=1`), **pas** `select=…,setpts=N/FRAME_RATE/TB`. Sur une
source à 120 img/s, `setpts` comprime l'image (182 s → 45 s) pendant que l'audio garde sa durée.
Ajouter `fps=30,scale=…` après le `concat`, `-r 30` en sortie, et vérifier avec
`ffprobe -count_frames` que nb_frames / fps ≈ durée audio.

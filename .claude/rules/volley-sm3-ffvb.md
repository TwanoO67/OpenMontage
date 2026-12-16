# Projets volley SM3 Sélestat : source officielle = FFVB

Pour tout projet qui parle de volley SM3 (Sélestat, maillots noir et violet), vérifier sur le site de la FFVB, avant de demander au joueur et avant d'écrire un texte à l'écran :

- **Scores** du match, set par set ;
- **Dates, heures et salles** des prochains matchs ;
- **Feuille de match électronique** du match ;
- **État du championnat et de la coupe** : classement et calendrier.

## Pages

Le bundle CA est obligatoire derrière le proxy : `curl --cacert ca.pem`, avec `ca.pem` exporté depuis le trousseau système. Les pages sont en latin1 : `iconv -f latin1 -t utf8`.

- **Championnat**, Masculin Honneur, poule `MHO` : `https://www.ffvbbeach.org/ffvbapp/resu/vbspo_calendrier.php?saison=2026/2027&codent=PTAL67&poule=MHO&calend=COMPLET`
  - Classement en tête de page, puis tous les matchs avec le score par set, la salle et l'arbitre.
- **Coupe**, poule `CPM` : même URL avec `poule=CPM`.
- **Feuille de match électronique** (PDF) : `https://www.ffvbbeach.org/ffvbapp/resu/ffvolley_fdme.php?saison=2026/2027&codent=PTAL67&codmatch=<CODE>`
  - `<CODE>` est le code du match dans le calendrier, par exemple `MHOA033`.
  - La feuille donne la formation de départ, les **tours au service**, les temps morts, les heures de début et de fin de set, et les noms des joueurs.
  - **Point par point** : rejouer les tours au service, en partant de l'équipe marquée `S` sur la ligne du set, pour savoir qui gagne chaque échange. Script : `projects/sm3-ostwald/artifacts/review/fdme_seq.py`.
  - C'est bien plus fiable que la détection à l'image ou au son. Sur sm3-ostwald, les sous-agents n'ont pas su attribuer les points.

## Règles

- Copier la feuille dans `projects/<id>/artifacts/feuille_de_match.pdf`.
- Les textes de fin (prochain match, compétition, salle) viennent des calendriers de la saison en cours, **championnat ET coupe**. Ne jamais supposer qu'un seul match suit.
- Changer `saison=` à chaque nouvelle saison. Si une poule a changé de code, la retrouver depuis `vbspo_home.php?saison=...&codent=PTAL67`.

## Sélection des actions : page de revue des points gagnés

Le joueur a validé cette technique le 14/12/2026 : à utiliser à la place des bobines de candidats ou des sous-agents.

1. **Reconstituer les points.** Rejouer la séquence point par point depuis la feuille de match (`fdme_seq.py`).
2. **Caler sur la vidéo.**
   - Découper les services avec `rally_detect.py` sur l'iPhone, en plan large.
   - Aligner la séquence officielle sur ces services par programmation dynamique (`align.py`) : services manqués ou en trop, étiquettes de famille.
   - Synchroniser la GoPro sur l'iPhone par corrélation des sifflets (`sync2.py`).
3. **Générer la page locale.**
   - `points_page.py` produit `projects/<id>/review_points/index.html`.
   - Elle liste **uniquement nos points gagnés**, rangés par set et **par score**, chacun avec son extrait GoPro (du service au service suivant, lu en x1,5).
   - Chaque point a une case à cocher et une note, et le bouton « Copier ma sélection » rend le texte à recoller.
   - L'ouvrir avec `open`.
4. **Exploiter la réponse.** Le joueur décrit l'action dans la note (« attaque du 28 », « garde le service c'est un ace »).
   - La note décrit **le contenu de l'extrait**, pas forcément le point du score affiché : le calage peut être décalé d'un point.
   - Pour monter, reprendre la fenêtre exacte de l'extrait, puis y localiser l'action décrite.

Scripts de référence : `projects/sm3-ostwald/artifacts/review/`.

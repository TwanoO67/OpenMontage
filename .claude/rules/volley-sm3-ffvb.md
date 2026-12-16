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
  - **Point par point** : rejouer les tours au service, en partant de l'équipe marquée `S` sur la ligne du set, pour savoir qui gagne chaque échange. Script : `fdme_seq.py` du skill `volley-highlights` (`scripts/review/`).
  - C'est bien plus fiable que la détection à l'image ou au son. Sur sm3-ostwald, les sous-agents n'ont pas su attribuer les points.

## Règles

- **Numéros de la feuille parfois faux** (sm3-haguenau-coupe : Guigz, n°27, mal inscrit, numéros décalés). Le score point par point reste fiable (cases de service, temps morts), mais pas les serveurs ni les joueurs sur le terrain reconstitués depuis la formation. Ne jamais écrire un nom à l'écran sans l'avoir vérifié à l'image (maillot lisible au premier plan) ou obtenu du joueur.
- Copier la feuille dans `projects/<id>/artifacts/feuille_de_match.pdf`.
- Les textes de fin (prochain match, compétition, salle) viennent des calendriers de la saison en cours, **championnat ET coupe**. Ne jamais supposer qu'un seul match suit.
- Changer `saison=` à chaque nouvelle saison. Si une poule a changé de code, la retrouver depuis `vbspo_home.php?saison=...&codent=PTAL67`.

## Sélection des actions

- **Claude analyse d'abord lui-même**, avec la feuille de match comme vérité du score : séquence point par point (`fdme_seq.py`), calage sur les services détectés (`align.py`), puis validation image de chaque action.
- Il sollicite le joueur **le moins possible**, seulement pour ce que l'analyse n'a pas pu trancher.
- Quand une vérification est indispensable, il la présente avec la **page de revue** : un extrait par question, lu en x1,5, avec choix en un clic et bouton « Copier ma sélection » (`review_page.py`).

Méthode et scripts : skill `volley-highlights`, section « 3 bis » et `scripts/review/`.

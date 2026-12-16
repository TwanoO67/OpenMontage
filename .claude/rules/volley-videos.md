# Vidéos volley SM3 Sélestat : style et validation

Préférences du joueur (équipe SM3, maillots noir et violet) pour toute vidéo de match ou
d'after-movie. Méthode technique : skill `volley-highlights` ; scores et feuille de match :
`volley-sm3-ffvb.md`.

## Validation des actions

- Le joueur connaît le match : il repère tout de suite une « attaque » où la balle n'est pas
  touchée, finit dans le filet, un block qui n'arrête rien ou une attaque adverse prise pour la
  nôtre. Une célébration ne suffit pas pour étiqueter une action.
- Chaque action est validée à l'image (crops au filet à 10 img/s, ou bande de 6 s à 2 img/s
  avec la GoPro) avant d'entrer dans le montage. Vérifier le côté de chaque équipe et la
  rotation de l'image à chaque set.
- **Claude analyse lui-même et sollicite le joueur au minimum.** Quand une vérification est
  indispensable, elle passe par la page de revue (skill `volley-highlights`, section 3 bis),
  jamais par une liste de timecodes ni une bobine numérotée.
- Sous-agents sur un plan large au téléphone : coûteux et peu fiables (sm3-haguenau : 5 agents,
  ~920k tokens, presque rien validé ; sm3-ostwald : 3 agents n'ont pas su attribuer les
  points). Préférer les scripts locaux (feuille de match, sifflets, pics de cris du public) et
  la validation ciblée des seuls plans retenus.
- Pics de cris du public (300-2500 Hz, énergie soutenue vs médiane sur 60 s) : l'action est
  1 à 3 s avant le pic, le regroupement 0 à 2 s après.
- Recherche d'un joueur précis sur un plan large : les numéros ne sont lisibles qu'au premier
  plan. Si l'analyse ne trouve rien, demander des timecodes approximatifs au joueur plutôt que
  de lancer des agents.

## Style des vidéos hype (composition `SM3Hype`)

- **Pas d'étiquettes d'action** (« ATTAQUE », « BLOCK »…) et **pas de ralenti** : plus
  dynamique. Clips sans `label`, sans fenêtre `slowAt` (ou `slowDur` 0.01 / `slowRate` 1 pour
  garder le flash d'impact), pas de `baseRate` < 1. Demander avant d'en réintroduire.
  Accéléré jusqu'à x1,3 autorisé.
- Textes à l'écran (stamps, intro, score, outro) : **jamais de point final**. Assez de temps
  pour les lire (~1 mesure par ligne courte, 3+ mesures pour 2-3 lignes). Stamps multi-lignes
  possibles (tableau `lines`).
- **Aucun titre plein écran sur une action en cours** : les placer sur un plan d'ouverture sans
  jeu, sur les regroupements après la balle au sol ou sur les célébrations.
- **Échange gagnant visible en entier** : de la construction à la balle au sol, plus une courte
  réaction. Si la GoPro au poteau rate l'arrivée de la balle, prendre le plan large du
  téléphone. Vérifier sur des planches d'images que le point gagnant se voit.
- Durée visée ~2:20 max : couper le début des points, garder la fin. Musique rock énergique
  continue, sans pause (Pixabay, ex. « Action Sport Rock »).
- Raconter les temps morts et les remontées : stamp du score avant (« MENÉS 18-20 »), accéléré
  x6-x10 des points, puis stamp « 4 POINTS D'AFFILÉE » sur un temps mort. Vérifier de quel temps
  mort viennent les plans du coach avant d'écrire le texte.

## Sorties, GoPro embarquée (kayak, after-movie)

- Moments drôles (batailles d'eau, chavirages) : la moitié se passe hors champ, seul le son les
  prouve. Transcrire d'abord (Whisper `small` fr local sur les proxys LRV), puis vérifier sur
  des planches à 1 img/s et étiqueter honnêtement confirmé / partiel / audio seul.
- Monter avec la phrase prononcée en sous-titre bas et la musique baissée (props `caption` /
  `ducks` de `SM3Hype`). Les pics de volume sont inutiles (vent, eau).

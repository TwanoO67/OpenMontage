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

## Quoi montrer (retours du joueur, sm3-haguenau-coupe)

- **Set gagné** : nos belles actions, en phase de remontada comme pendant les séries d'avance.
- **Set perdu** : les passages à faible écart ou ceux où l'on menait. Montrer ce qui explique les
  points perdus et ce qu'on a tenté pour inverser la tendance. Un set perdu réduit au seul score
  final ne se comprend pas.
- **Coaching** : temps morts, changements en cours de set, changement de composition entre les
  sets. Regarder sur la feuille si la tendance a changé ensuite (service repris tout de suite,
  remontada) et le raconter : stamp du score qui explique le temps mort, puis effet.
- Une série au service se raconte en sous-titre bas (`caption` du plan) : durée et évolution du
  score. Nommer le serveur seulement s'il est vérifié à l'image.
- Ouverture : pas de plan de joueurs qui attendent ou préparent un service sans qu'on voie la
  suite. Un point sans attaque de notre part (réception seule) n'est pas une belle action.
- Deux actions consécutives du même joueur dans un set : en remplacer une par celle d'un autre.

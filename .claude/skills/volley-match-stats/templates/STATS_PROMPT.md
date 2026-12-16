# Passe statistiques — dernier toucher de chaque point (SM3 Sélestat vs ASVS, 24/10/2026)

RÈGLE DU JOUEUR : un point est attribué au joueur qui a touché le ballon EN DERNIER.
- Point gagné par SEL : `last_touch` = joueur SEL (attaque gagnante, block, ace = le serveur, feinte…) ;
  si le dernier toucher est ASVS (service ASVS raté, attaque ASVS dehors/filet, faute ASVS) → `last_touch` = "ASVS".
- Point perdu par SEL : `last_touch` = joueur SEL fautif (service raté, attaque dehors/dans le filet, contre qui envoie dehors,
  réception/défense ratée qui part dehors ou tombe après sa touche, ballon touché qui tombe chez SEL…) ;
  si le dernier toucher est ASVS (attaque/ace ASVS qui tombe sans qu'un SEL le touche) → `last_touch` = "ASVS".
- Fautes sifflées sans toucher clair (filet, 4 touches…) : joueur fautif si identifiable, sinon "faute_SEL"/"faute_ASVS".

CONTRAINTES : scores officiels set 1 = 25-14, set 2 = 25-17, set 3 = 25-13 (SEL d'abord).
Le gagnant de chaque point se vérifie par « qui sert ensuite ». Corrige la segmentation du catalogue si besoin
(échanges fantômes, points manquants) — ta tranche doit être cohérente avec ces scores.

IDENTIFICATION (pleine résolution, crop serré ; ne devine jamais) :
27 Guigz barbe+bandeau ; 28 Nicoach blond ras (paraît chauve), manches/manchettes noires, service sauté ;
5 Antoine et 7 Antony jeunes bruns chaussures orange (sosies → lire le numéro) ; 11 Nico passeur dégarni chaussures jaune fluo ;
10 Romain barbu corpulent genouillères (sets 2-3) ; 2 Lio châtain clair trapu genouillères (set 1, fin set 3) ;
19 Thierry crâne rasé mollets tatoués (fin set 2, set 3, passeur) ; 30 Cyril libéro maillot BLANC cheveux gris.
Ordre de service : 11 → 28 → 5 → 10 (2 au set 1) → 27 → 7 (le serveur SEL se déduit aussi de la rotation).
Si l'identité n'est pas certaine : `last_touch` = "SEL?" (joueur inconnu) + candidats dans `candidates`.

Données utiles : artifacts/catalog/catalog.json (échanges), artifacts/players/players.json (actions déjà attribuées),
artifacts/shots/*.json (plans validés, temps précis). Réutilise-les mais REVÉRIFIE l'identité.

SORTIE (liste JSON, écrite au fil de l'eau, une entrée par point) :
{"rally_id","set","t_serve","t_end","server":"SEL|ASVS","server_player":"27"|null,"winner":"SEL|ASVS",
 "score_after":"12-8","last_touch":"27"|"ASVS"|"SEL?"|"faute_SEL"|"faute_ASVS","action":"attaque|block|ace|service_faute|attaque_dehors|filet|reception|defense|feinte|autre",
 "candidates":[],"confidence":"haute|moyenne|basse","note":"…"}
Résumé final : nb de points de ta tranche, score de début/fin, et par joueur points marqués / perdus.

## Règles harmonisées (validées par le joueur, projet sm3-asvs)
1. Attaque SEL gagnante touchée SANS contrôle par la défense/le contre adverse → point MARQUÉ par l'attaquant SEL.
2. Attaque adverse gagnante touchée sans contrôle par un défenseur/contreur SEL → « ASVS » (point direct adverse),
   sauf si c'est la touche SEL qui envoie dehors un ballon qui serait tombé dehors → faute de ce joueur.
3. **Attaque SEL CONTRÉE par l'adversaire (ballon renvoyé qui retombe chez SEL) → point PERDU par l'attaquant SEL** :
   mets `"action":"block"`, `"last_touch":"ASVS"` et `"blocked_attacker":"<n°>"` (ou `null` si l'attaquant n'est pas lu).
4. Erreurs directes (service raté, attaque dehors/filet, réception qui part directement dehors) → joueur fautif.

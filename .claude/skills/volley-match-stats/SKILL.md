---
name: volley-match-stats
description: Statistiques de match et de set au volley à partir des vidéos (plan large) — points marqués / perdus par joueur selon la règle du « dernier toucher » (attaque contrée = point perdu par l'attaquant), score reconstitué point par point et contrôlé contre les scores officiels. Use when the user wants match stats, set stats, points won/lost per player, serve errors, or a per-player scoring table from volleyball footage.
metadata:
  tags: volleyball, sport, stats, analytics, footage-analysis
---

# Volley match stats — points marqués / perdus par joueur

Méthode éprouvée sur `projects/sm3-asvs` : 3 sets de 18 à 25 min, plan large fixe en hauteur, 118 points.
Résultat : sets 1 et 2 recalés exactement sur les scores officiels, et 87 % des points attribués à un joueur ou à l'adversaire.
À utiliser avec le skill `volley-highlights` pour la préparation des sources : rotation, côtés, proxys.

## Règle de comptage (validée par le joueur)

Un point est attribué au joueur de NOTRE équipe qui a touché le ballon **en dernier** :

| Situation | Attribution |
|---|---|
| Attaque / block / ace de notre joueur gagnant | **marqué** par ce joueur |
| Notre attaque gagnante touchée **sans contrôle** par l'adversaire | **marqué** par l'attaquant |
| **Notre attaque contrée** par l'adversaire (le ballon retombe chez nous) | **perdu** par l'attaquant (`attaque_contrée`) |
| Erreur directe (service raté, attaque dehors ou dans le filet, réception qui part dehors) | **perdu** par le fautif |
| Faute adverse (service raté, attaque dehors, filet, 4 touches…) | « dernier toucher adverse », point gagné non attribué |
| Attaque ou ace adverse, même touché sans contrôle par l'un des nôtres | « dernier toucher adverse », point perdu non attribué |
| Faute sifflée sans fautif lisible | `faute_SEL` / `faute_ASVS` |
| Identité non lisible | `SEL?` + `candidates` (ne jamais deviner) |

**Variantes :** si le joueur veut une autre convention, change la règle 3 dans `templates/STATS_PROMPT.md` ou retire `blocked_attacks.json`, puis recompte.

## Pipeline

1. **Prérequis.** Scores officiels par set dans `artifacts/catalog/match_meta.json` (voir `templates/match_meta.example.json`). Demande-les au joueur : c'est le garde-fou principal. Prénoms dans `artifacts/players/names.json`. Effectif avec signes distinctifs et **ordre de service** : voir la section 8 de `volley-highlights`.
2. **Découpage en tranches.** Une demi-set par agent, soit environ 20 points et 30-35 min d'agent. Au-delà, les agents ne finissent pas. Donne à chaque tranche :
   - les bornes en secondes ;
   - le score de début ou de fin attendu (compter à rebours depuis le score officiel pour la 2e moitié) ;
   - les temps morts connus ;
   - les erreurs connues du catalogue ;
   - le côté de notre équipe et le fichier source ;
   - la consigne `templates/STATS_PROMPT.md`, copiée dans `artifacts/stats/`.
3. **Gagnant de chaque point = qui sert ensuite.** C'est la seule source fiable. Les regroupements d'équipe ne prouvent rien : les deux équipes se regroupent après chaque point. Vérifie le serveur de chaque échange (notre serveur est isolé derrière sa ligne de fond) et la **rotation**, qui doit tourner sans trou.
4. **Dernier toucher.** Pour chaque fin d'échange, extraire en pleine résolution à 10 img/s, avec un crop sur la zone de fin. Identité recoupée : numéro lu ou signe distinctif suivi en continu.
5. **Agrégation.** `python artifacts/stats/stats.py` (copie de `scripts/stats.py`) produit `points.json` et `STATS.md`, avec un tableau par set et pour le match, et la mention ✅ ou ⚠️ face au score officiel.
6. **Passe de résolution.** Elle cible :
   - les sets en ⚠️ : un point manque ou est en trop, en général à une jonction de tranches, sur un échange fantôme, sur deux échanges fusionnés à tort, ou pendant un temps mort mal lu ;
   - les `SEL?`.
   Un agent par set à problème ; il corrige directement le fichier de sa tranche.
7. **Attaques contrées.** Liste explicite dans `artifacts/stats/blocked_attacks.json`, au format `{rally_id: "n°" | null}`. Les agents peuvent aussi poser `"blocked_attacker"` sur le point. Avec `null`, le point compte « non identifié » : on ne devine jamais un attaquant.

## Budget tokens

Les stats doivent sortir de la **passe unique** décrite dans `volley-highlights` (section « 0 bis ») :
la fiche de chaque point contient déjà `winner`, `server_player`, `last_touch`, `action`, `blocked_attacker`.
**Ne jamais relancer une passe visuelle dédiée aux stats** si les fiches existent : convertis-les vers `artifacts/stats/set<N>_*.json` (même champs) et lance `stats.py`.

- **Gagnants sans tokens.** Ils viennent du pré-traitement local (serveur détecté + « qui sert ensuite ») et sont contrôlés contre les scores officiels. Les agents ne regardent que les **fins d'échange**, pour lire le dernier toucher.
- **Passe de résolution.** Elle tourne sur Sonnet, uniquement sur les `SEL?` et les sets en ⚠️, avec des vignettes de 640 px.
- **Ordre de grandeur sur sm3-asvs.** La méthode multi-passes a coûté 6 agents de stats et 3 de résolution, chacun entre 140 000 et 240 000 tokens. Avec des fiches complètes, ce poste tombe presque à zéro.

## Pièges rencontrés

- **Le catalogue d'échanges de 1re passe est faux à environ 10 %.** On y trouve des échanges fantômes (un ballon ramassé, une remise en jeu), des échanges fusionnés ou coupés, des gagnants déduits de « célébrations », et des `t_serve` placés 1,5 à 2,5 s trop tard. La passe stats doit le corriger, pas le recopier.
- **Jonctions de tranches.** Le score de fin de la tranche A doit être égal au score de début de la tranche B. Sinon, un point manque près de la jonction.
- **Actions reprises d'autres fichiers** (players.json, plans validés). **Revérifie l'identité.** Plusieurs attributions antérieures étaient fausses : balle de set du 28 attribuée au 27, block inexistant, attaque adverse prise pour la nôtre.
- **Camp adverse hors champ** (selon le cadrage) : la fin d'échange est souvent illisible. Dans ce cas, mets `SEL?` ou `ASVS` en confiance basse plutôt que d'inventer.
- **Limites d'usage.** Fais écrire les agents au fil de l'eau. Pour reprendre, utilise `SendMessage` vers le même agent ; ne relance pas un nouvel agent.

- **Total inférieur au score officiel après vérification.** Un point peut avoir été donné sans échange (faute de rotation ou de position, sanction). Garde l'écart signalé (⚠️) avec une note dans `match_meta.json` plutôt que d'inventer un point. Sur sm3-asvs, il manque ainsi 1 point d'ASVS au set 3, et 3 extraits vérifiés par le joueur n'en contenaient pas.

## Restitution au joueur

- Commence par la fiabilité : quels sets tombent juste sur le score officiel, combien de points restent non identifiés.
- Donne le tableau du match, avec les colonnes joueur, marqués, perdus, solde et détail.
- Donne le tableau par set au format « marqués / perdus ».
- Termine par 3 enseignements factuels, par exemple « 10 des 16 points perdus attribués sont des services ratés ».
- Rappelle les choix de règle et propose de les changer.

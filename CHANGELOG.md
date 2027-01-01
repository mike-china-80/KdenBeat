# Changelog

Toutes les évolutions notables de montage_beat sont notées ici.

## [1.2.0]

### Ajouté
- Fenêtre lanceur « Lancer un montage » ouverte par défaut quand `python auto_beat.py` est lancé **sans aucun argument** : dossier (texte + « Parcourir… »), musique (texte + « Parcourir… »), « Reprendre un projet existant », tirage « Aléatoire » avec « Graine » optionnelle, « Aperçu avant écriture » cochée par défaut, boutons « Lancer » / « Annuler ». Tout argument explicite conserve le comportement CLI de la 1.1.1 ; sans affichage ni `tkinter`, repli sur le run CLI par défaut avec une notice anglaise (jamais le code 3 dans ce cas).
- Option `-r`/`--resume PROJECT` : reprise en **lecture seule** d'un projet `.kdenlive` existant — plans `(index, début, durée)`, statuts gardé/exclu et musique restaurés, coupes et transitions recalculées ; l'aperçu s'ouvre pré-rempli quand il est actif ; Confirmer écrit une **nouvelle** version `_vNN`, le projet source n'est jamais modifié. Projet illisible ou invalide : message anglais, code 0 sans aperçu / 2 avec aperçu, rien d'écrit, aucune trace.
- Nouveaux modules : `launcher_ui.py` (tkinter, chargé seulement sans argument) et `project_io.py` (bibliothèque standard seule, parseur de reprise).
- Spécification : [version 1.2.0](docs/spec-v1.2.0.md) (delta sur la 1.1.1 ; AC-13 amendé pour lister aussi `-r/--resume`).

### Modifié
- `python auto_beat.py --help` liste désormais exactement `-h`, `-d/--dir`, `-m/--music`, `-o/--output`, `--seed`, `-p/--preview` et `-r/--resume` — une seule option ajoutée, aucune retirée.
- Sécurité de la reprise : rejet fail-closed de tout DOCTYPE/ENTITY avec plafond de taille, ressources relues validées (chemin absolu, existant, extension média, aucun scheme), `-protocol_whitelist file,pipe` sur chaque `-i` ffmpeg, composants de chemin dérivés du XML réduits au basename, sortie de reprise cantonnée au dossier des vidéos choisi sauf `-o` complet explicite.

## [1.1.1]

### Corrigé
- Interruption (Ctrl+C) pendant l'analyse parallèle des vidéos : les tâches en attente sont annulées, le pool s'arrête sans attendre (`shutdown(wait=False, cancel_futures=True)`), aucun fichier projet n'est écrit, un message anglais est affiché et le script se termine avec le code **130** (précédemment, l'arrêt pouvait rester bloqué dans `shutdown(wait=True)`).
- Écriture du projet rendue atomique (fichier temporaire dans le même dossier, puis remplacement) : une interruption pendant l'écriture ne laisse aucun fichier `.kdenlive` incomplet. Un projet existant n'est toujours jamais écrasé.
- La longueur des clips est bornée à la durée de la vidéo source dans le projet écrit (seul le début était borné auparavant).

### Ajouté
- Aperçu (`--preview`) : bouton **Lire**/**Arrêter** par plan, qui joue exactement l'extrait `[entrée, entrée + durée]` avec `ffplay` (ou, à défaut, une copie temporaire lue par le lecteur du système) ; **Lecture indisponible** si aucun lecteur n'existe. Fonctionne aussi sur un plan exclu, une seule lecture à la fois, et le son est celui de la vidéo source (pas celui de la musique).
- Aperçu : boutons **−** et **+** autour de la durée de chaque plan pour allonger/réduire le plan par pas de 0,5 s (minimum 0,5 s) ; **Remplacer** re-borne la durée sur la nouvelle source, **Garder** après **Exclure** et **Tout régénérer** réinitialisent les durées.
- Spécification : [version 1.1.1](docs/spec-v1.1.1.md) (delta sur la 1.1.0).

### Modifié
- Teardown de l'aperçu sans blocage : vignettes chargées par sondage (jamais d'attente bloquante sur le fil de l'interface), arrêt des lecteurs, `shutdown(wait=False, cancel_futures=True)` puis suppression du dossier temporaire, y compris sur Ctrl+C pendant l'aperçu.
- Python ≥ 3.9 requis (`cancel_futures`) ; une boucle d'annulation de secours garde le code 3.8 fonctionnel.

## [1.1.0]

### Ajouté
- Option `-p`/`--preview` de `auto_beat.py` : fenêtre d'aperçu (tkinter) des plans sélectionnés, avec Garder, Exclure, Remplacer, Tout régénérer, Confirmer et Annuler. Rien n'est écrit avant la confirmation.
- Option `--seed` de `auto_beat.py` : graine entière qui rend la sélection des plans reproductible. Sans graine, le tirage reste aléatoire.
- Module `preview_ui.py`, chargé seulement avec `--preview`.
- Spécifications : [version actuelle 1.0.0](docs/spec-v1.0.0-current.md) et [version 1.1.0](docs/spec-v1.1.0.md).

### Modifié
- Le pipeline de `auto_beat.py` est séparé en étapes réutilisables par l'aperçu. Sans `--preview` ni `--seed`, le comportement est celui de la 1.0.0.
- Avec `--preview`, les erreurs d'entrée douces sortent avec le code 2 ; l'absence d'affichage ou de `tkinter` donne le code 3.

## [1.0.0]

Version de référence : `auto_beat.py` (montage automatique sur le rythme, projets `.kdenlive` versionnés) et `retag_date.py`. Voir [docs/spec-v1.0.0-current.md](docs/spec-v1.0.0-current.md).

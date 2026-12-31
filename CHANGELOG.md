# Changelog

Toutes les évolutions notables de montage_beat sont notées ici.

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

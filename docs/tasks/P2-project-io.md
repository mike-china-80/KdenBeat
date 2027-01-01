# Tâche P2-project-io : parseur de reprise `.kdenlive` en lecture seule

## Ce qui a changé

- Nouveau module [project_io.py](../../../project_io.py), bibliothèque standard seule (aucun import tkinter) :
  - `load_project(path) -> ProjectState` : parseur par attributs, racine `mlt`, `kdenlive:docproperties.version == "1.1"` seul accepté ; tout DOCTYPE/ENTITY est rejeté fail-closed avec un plafond de taille sur le fichier lu (SEC-1) ; lève `ProjectLoadError` avec un message anglais.
  - `shots_from_project(project, catalog, cuts, fps)` : restaure les plans `(index, début, durée)` en rapprochant chaque ressource du catalogue par chemin normalisé (casefold, repli sur le basename avec avertissement) ; les emplacements vides deviennent `None`, une longueur d'entrée différente du slot devient un override 3-uplet.
  - Sécurité (SEC-2, SEC-4) : chaque ressource relue est validée (chemin absolu, existant, extension média, aucun scheme — `scheme:` n'est jamais décodé) et tout composant de chemin dérivé du XML est réduit à son basename (`xml_basename`).

## Comment essayer

```bash
python -m pytest tests/test_project_io.py -q
```

## Evidence

- `tests/test_project_io.py` : **21 passed in 0.47s** (mesuré dans le worktree de la tâche, Python 3.14).
- Aller-retour `write_project` → `load_project` → entrées identiques (slots exclus `None` et overrides de durée compris) ; XML malformé/étranger, billion-laughs/entité externe, clipname avec traversal et ressources mortes rejetés avec des erreurs codées propres.

## Limitations connues

- Seul le format de document « 1.1 » est accepté ; les projets d'autres versions sont rejetés par `ProjectLoadError` (comportement voulu, E9 en amont).
- Les coupes et transitions ne sont jamais relues du XML : elles sont recalculées par le pipeline (MD-4).

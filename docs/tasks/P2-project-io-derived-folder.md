# Tâche P2-project-io-derived-folder : dossier par défaut dérivé du projet

## Ce qui a changé

- [project_io.py](../../../project_io.py) : nouvelle fonction pure, bibliothèque standard seule, `default_folder(state) -> str` (SEC-6, MD-11) : parent commun (`os.path.commonpath`) des `ProjectState.videos` validés SEC-2, vérifié `realpath` + `isdir` ; repli sur `dirname(project.path)` quand la dérivation échoue de façon sûre ; `ProjectLoadError` fail-closed si les vidéos sont vides, couvrent plusieurs racines ou contiennent `..`.
- Aucun changement au contrat D4 ni au parseur existant : aller-retour `write_project` → `load_project` inchangé (slots exclus `None` et overrides 3-uplets compris), source de reprise toujours octet par octet identique (AC-20).

## Comment essayer

```bash
python -m pytest tests/test_project_io.py -q
```

## Evidence

- `tests/test_project_io.py` : **28 passed in 0.37s** (mesuré dans le worktree de la tâche, Python 3.14.4, pytest 9.2.0, SHA `d43b339fba51e3b6f998a4a2418e9d5d106265d1`).
- Suite complète : **213 passed in 1.89s** sur le même SHA.
- Cas couverts : parent commun, vidéo unique, racines disjointes / `..` → repli, vidéos vides → `ProjectLoadError` fail-closed, pureté (aucun import tkinter), tests d'aller-retour et SEC existants toujours verts.

## Limitations connues

- La dérivation est best-effort : un dossier dérivé absent ou sans vidéo utilisable ne bloque pas la reprise elle-même, elle est signalée en amont (E9) et dans le lanceur (états L11/L12).

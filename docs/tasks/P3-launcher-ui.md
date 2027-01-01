# Tâche P3-launcher-ui : fenêtre lanceur par défaut

## Ce qui a changé

- Nouveau module [launcher_ui.py](../../../launcher_ui.py), importé à la demande (tkinter uniquement) : `display_available()`, dataclass `LauncherConfig`, `show_launcher(defaults=None) -> LauncherConfig | None`.
- Cinq groupes de champs + « Lancer » / « Annuler » (D13) : dossier (texte + « Parcourir… »), musique (texte + « Parcourir… », navigation ou saisie libre), « Reprendre un projet existant » (sélecteur `.kdenlive`), tirage « Aléatoire » (défaut) avec « Graine » entière optionnelle, « Aperçu avant écriture » **cochée par défaut**.
- États L0–L10 et raisons de désactivation C-R1..C-R8 affichés par le texte (jamais par la seule couleur) ; ordre de tabulation sur 12 slots ; Escape / fermeture de la fenêtre = Annuler (code 0, rien d'écrit) ; aucune action de pipeline avant « Lancer » ; interface non bloquante (polling `after`), teardown `shutdown(wait=False, cancel_futures=True)`.

## Comment essayer

```bash
python -m pytest tests/test_launcher_ui.py -q
```

## Evidence

- `tests/test_launcher_ui.py` : **52 passed in 0.35s** (mesuré dans le worktree de la tâche, Python 3.14) — tk/ttk/filedialog mockés, pattern `make_window`.
- Recensement des contrôles (5 groupes + Lancer/Annuler, 12 slots de tabulation) avec test planté associé qui le rend rouge ; gestionnaires Parcourir, validation de la graine, valeurs par défaut (aperçu coché), paramètres de « Lancer », Annuler → `None`.

## Limitations connues

- La fenêtre nécessite un affichage et `tkinter` ; sinon le repli E10 s'applique côté `auto_beat.py` (hors périmètre de ce module).

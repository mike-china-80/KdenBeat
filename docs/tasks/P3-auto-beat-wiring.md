# Tâche P3-auto-beat-wiring : sentinelle -d, prologue reprise d'abord, mode fill, slack des transitions, correctif B-2

## Ce qui a changé

- [auto_beat.py](../../../auto_beat.py) :
  - `-d/--dir` passe à une sentinelle `default=None` avec texte d'aide explicite et `metavar="DIR"` inchangé : `parser.get_default("dir") is None` (AC-22) et le census `--help` reste exactement sept options (AC-13/AC-18) ; sans `-r`, `None` retombe sur `WORKING_FOLDER` (E10 préservé).
  - Prologue reprise d'abord : quand `folder is None` avec `-r`, `load_project` s'exécute avant toute vérification de dossier (E9 prioritaire), puis dérivation SEC-6 via `project_io.default_folder`, puis les contrôles `isdir`/glob existants ; rien n'est écrit en cas d'échec.
  - Callback `regenerate` : nouveau mode `fill` (D15/F9) qui ne tire que les slots exclus (`None`), plans gardés et overrides untouched, avec règle d'arrêt déterministe (couverture atteinte → « Complété », sinon première passe remplissant zéro slot → « Trou restant ») ; best-effort, jamais garanti.
  - `choose_transitions`/`write_project` : chaque transition peut glisser dans sa bande de slack (± la moitié de sa durée, bornée aux plans adjacents) ; les positions des plans restent exactement sur la grille de beats (D10 inchangé).
  - Correctif B-2 (SEC-5 amendé) : `output_path_for` rejette un `-o` relatif qui se résout hors du dossier choisi **ou dérivé** (containment `commonpath`, avant toute création de dossier) ; `-o` absolu accepté.

## Comment essayer

```bash
python -m pytest tests/test_auto_beat.py -q
python auto_beat.py --help
```

## Evidence

- `tests/test_auto_beat.py` : **63 passed in 0.88s** (mesuré dans le worktree de la tâche, Python 3.14.4, pytest 9.2.0, SHA `d43b339fba51e3b6f998a4a2418e9d5d106265d1`).
- Suite complète : **213 passed in 1.89s** sur le même SHA.
- `--help` réel : exactement `-h, -d/--dir, -m/--music, -o/--output, --seed, -p/--preview, -r/--resume` ; `get_default("dir") is None` vérifié ; `import auto_beat` n'importe pas tkinter.
- Tests P3-1..P3-9 verts : sentinelle, census sept options, reprise sans `-d` de bout en bout (source octet par octet identique, code 0), variantes E9 (priorité sans `-d`), matrice de codes 0/1/2/3/130, E10, mode fill sur les seuls `None`, XML mix dans la slack avec grille intacte, `test_regression_B2_relative_output_o_contained` (`-o ../escape` rejeté, sous-dossier accepté, absolu accepté).

## Limitations connues

- Le remplissage reste best-effort : si la sélection gardée couvre déjà toute la chanson, aucun tirage n'a lieu (pas de sur-remplissage, pas de faux « Trou restant »).

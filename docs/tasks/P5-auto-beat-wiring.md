# Tâche P5-auto-beat-wiring : dispatch CLI, option resume, câblage

## Ce qui a changé

- [auto_beat.py](../../../auto_beat.py) :
  - `main()` ouvre le lanceur **uniquement** si `len(sys.argv) == 1` (chargement paresseux via `load_launcher()`, miroir de `load_preview()`) ; tout argument conserve le CLI v1.1.1 (D11) ; sans affichage, notice anglaise `No display available: falling back to the default CLI run.` puis run CLI par défaut (E10, jamais le code 3 dans ce cas).
  - Nouvelle option `-r`/`--resume PROJECT`, seule option ajoutée (MD-6, AC-13 amendé) : `generate_kdenlive(..., resume=None)` charge le projet via `project_io` en lecture seule, recalcule coupes et transitions (MD-4), alimente `show_preview` pré-rempli quand l'aperçu est actif, et écrit une **nouvelle** version `_vNN` via `output_path_for` (jamais d'écrasement, écriture atomique inchangée) ; projet invalide → E9 (message anglais, code 0 sans aperçu / 2 avec aperçu, rien d'écrit, pas de trace).
  - Sécurité (MD-9) : `-protocol_whitelist file,pipe` sur chaque `-i` ffmpeg.
  - Codes de sortie 0/1/2/3/130 conservés.

## Comment essayer

```bash
python -m pytest -q
python auto_beat.py -h
```

## Evidence

- Suite complète : **168 passed in 1.78s** ; `tests/test_auto_beat.py` seul : **48 passed in 0.86s** (mesuré dans le worktree de la tâche, Python 3.14).
- `python auto_beat.py -h` liste exactement `-h, -d/--dir, -m/--music, -o/--output, --seed, -p/--preview, -r/--resume` (recensement mesuré sur la sortie réelle) ; `--seed abc` et une option inconnue → code 2 ; sans argument → marqueur lanceur, avec argument → lanceur jamais appelé ; `import auto_beat` n'importe pas tkinter (sous-process avec PYTHONPATH dédiée) ; reprise → nouveau `_vNN` avec entrées V1 identiques et source octet par octet identique ; verrous de régression (130, écriture atomique, chemins E) toujours verts.

## Limitations connues

- Le repli sans affichage (E10) exécute le run CLI par défaut de la 1.1.1, qui peut échouer sur une machine sans les rushs par défaut : c'est le choix prudent enregistré (MD-3), réversible sur décision opérateur.

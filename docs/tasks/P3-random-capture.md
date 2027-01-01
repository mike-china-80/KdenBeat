# Tâche P3-random-capture : repli de capture aléatoire

## Ce qui a changé

- [auto_beat.py](../../../auto_beat.py), fonction `pick_shot` (D20, MD-21) : quand aucun moment d'action utilisable ne tient dans la tranche, le repli tire désormais le début du plan par **`random.uniform`** dans la fenêtre faisable de la tranche (début de tranche, borné par la fin du plan précédent, jusqu'à fin de tranche moins `MIN_DURATION`), ramené sur la vidéo couvrant la tranche et borné aux limites de la source (`0 ≤ début`, `début + durée ≤ durée source`). Le tirage passe par le module `random` seul, donc reproductible avec `--seed` (D3) ; le chemin `allow_fallback=False` du mode `fill` (D15) est inchangé et garde son repli déterministe. `write_project` conserve son clamp `max(0, …)` sur le début comme seconde ligne de défense (réservation ITSO R-1).
- [tests/test_auto_beat.py](../../../tests/test_auto_beat.py) : 5 nouveaux tests (voir Evidence).

## Comment essayer

```bash
python -m pytest tests/test_auto_beat.py -q
python -m pytest tests/ -q
```

## Evidence

- `tests/test_auto_beat.py` : **68 passed in 0.65s** (mesuré dans ce worktree, Python 3.14.4).
- Suite complète : **235 passed in 1.87s** sur le même état de l'arbre.
- AC-32 → `test_p3_ac32_fallback_is_uniform_draw_in_bounds_on_covering_video`, `test_p3_ac32_compute_shots_fallbacks_stay_in_bounds_across_seeds` ; AC-33 → `test_p3_ac33_same_seed_reproduces_fallback_draws`, `test_p3_ac33_fill_mode_fallback_path_unchanged_returns_none`, `test_p3_ac33_write_project_before_extended_triplet_clamps_in_at_zero`. Les tests D15 (mode fill) et le test de régression positionnel SEC-3 à plante jumelle restent verts.

## Limitations connues

- Le tirage principal reste un `random.choice` parmi les moments d'action ; seul le repli sans candidat est uniformisé (réservation Q2 : rouvrir si l'opérateur veut des tirages fully uniformes sur toute la tranche).
- Distribution du repli uniforme sur la fenêtre faisable, pas sur toute la vidéo couvrante.

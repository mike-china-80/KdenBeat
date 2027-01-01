# Tâche P4-resume-roundtrip : les plans étendus en Avant survivent à la reprise

## Ce qui a changé

- [project_io.py](../../../project_io.py) : **aucun changement de code** — le parseur de reprise lit déjà les triplets `(index, début, durée)` tels quels ; un triplet étendu en Avant (début reculé, durée augmentée, fin fixe) round-trip à l'identique, borné à une frame près.
- [tests/test_project_io.py](../../../tests/test_project_io.py) : 4 nouveaux tests de round-trip (voir Evidence).

## Comment essayer

```bash
python -m pytest tests/test_project_io.py -q
python -m pytest tests/ -q
```

## Evidence

- `tests/test_project_io.py` : **32 passed in 0.31s** (mesuré dans ce worktree, Python 3.14.4).
- Suite complète : **235 passed in 1.87s** sur le même état de l'arbre.
- AC-31/AC-33 → `test_round_trip_before_extended_triplet` (triplet étendu Avant round-trip dans la tolérance d'une frame, source inchangé octet par octet), `test_round_trip_before_extended_clamped_at_zero`, `test_round_trip_before_triplet_with_negative_start_clamps_to_zero`, `test_round_trip_before_extension_never_overlaps_a_kept_slot`.

## Limitations connues

- La direction d'allongement elle-même n'est pas persistée (D19) : la reprise rouvre en Après, seuls le début et la durée étendus sont restaurés.

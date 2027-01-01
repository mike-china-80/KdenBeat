# Tâche P2-preview-direction : sélecteur Avant/Après dans l'aperçu

## Ce qui a changé

- [preview_ui.py](../../../preview_ui.py) :
  - **Sélecteur de direction par carte** (D18, MD-19) : deux boutons `Avant` / `Après` placés après le `+` du cluster de redimensionnement, défaut **Après** ; l'option active porte le marqueur texte `✓ Avant` / `✓ Après` (D16/WCAG 1.4.1, jamais la seule couleur), avec infobulle explicite ; sélecteur désactivé sur un plan exclu (état visible par le texte).
  - Ordre de tabulation porté de 7 à **9 stops** par carte : `Garder → Exclure → Remplacer → Lire → − → durée → + → Avant → Après`.
  - **Sémantique de mutation** (D19, MD-20, F6 amendé) : `+ Après` → début fixe, durée +0,5 s ; `+ Avant` → fin fixe (`début + durée`), début −0,5 s et durée +0,5 s ; clamp à `début == 0` avec marqueur `(début)` et absorption du pas partiel dans la durée (aucun clic ignoré) ; `−` rogne toujours la fin.
  - **Plafonds dépendants de la direction** (AC-30) : `max_duration` vaut `min(slot_max, source_max)` en Après et `min(slot_max, source_max, durée + début)` en Avant ; invariant `début + durée ≤ durée source − 0,5 s` ; aucun chevauchement d'un plan gardé.
  - La vignette est rechargée après une extension Avant (`-ss` = nouveau début, AC-UI-13) — réutilise le site `extract_thumbnail` de SEC-3, aucun nouveau site `-i`.
  - **Réinitialisations** (AC-31) : direction → Après et début tiré restauré sur « Garder » après « Exclure », « Remplacer », « Tout régénérer » ; une reprise ouvre toujours en Après ; `Confirmer` émet le triplet `(index, début, durée)` déplacé après extension Avant — le contrat D4 est inchangé, aucune direction persistée.
- [tests/test_preview_ui.py](../../../tests/test_preview_ui.py) : 13 nouveaux tests (voir Evidence).

## Comment essayer

```bash
python -m pytest tests/test_preview_ui.py -q
python -m pytest tests/ -q
```

## Evidence

- `tests/test_preview_ui.py` : **74 passed in 1.00s** (mesuré dans ce worktree, Python 3.14.4) — tk mocké, pattern `make_window`.
- Suite complète : **235 passed in 1.87s** sur le même état de l'arbre.
- AC-28 → `test_direction_selector_default_apres_with_text_markers`, `test_set_direction_avant_marks_active_option_by_text`, `test_direction_selector_disabled_with_text_on_excluded_shot`, `test_direction_buttons_have_explicit_tooltip_text` ; AC-29 → `test_lengthen_apres_keeps_start_and_grows_duration`, `test_lengthen_avant_keeps_end_and_moves_start_back`, `test_lengthen_avant_clamps_at_zero_absorbing_partial_step_and_marks_debut`, `test_minus_always_trims_the_end_even_in_avant_mode` ; AC-30 → `test_avant_cap_is_min_slot_max_and_headroom_no_kept_overlap` ; AC-31 → `test_confirm_emits_shifted_triplet_after_avant_extension`, `test_direction_and_drawn_start_reset_on_keep_replace_regenerate`, `test_resumed_preview_opens_in_apres_direction` ; AC-UI-13 → `test_thumbnail_reloaded_with_new_start_after_avant_extension`. Les tests `test_resize_*` existants et le test de régression positionnel SEC-3 à plante jumelle (`test_regression_B1_whitelist_at_every_ffmpeg_i_site`) restent verts.

## Limitations connues

- L'état de direction n'est volontairement pas persisté : une reprise de projet rouvre en Après (réservation Q9, acceptée).
- Rendu réel non testé en tête de bureau (tk mocké) — à valider lors d'une session `--preview` manuelle.

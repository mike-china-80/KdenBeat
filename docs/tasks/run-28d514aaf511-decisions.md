
## Questions to the Project Lead: plan

- Question: Which reading of 'preview between selection and montage preview'?
  Answer: A read-only progress window 'Préparation du montage' shown for preview runs with a display (analyst Q1, reversible; the content-preview alternatives are deferred to v1.5.2).
- Question: Name of the keyword that carries the excluded excerpts: rejected (architect) or avoid (developer)?
  Answer: rejected, because the architect's recommendation always wins (team_lead rule 1).
- Question: Should the exclusion persist across 'Tout régénérer' and across sessions?
  Answer: No: per slot, window session only, cleared by 'Tout régénérer' as today (analyst EX-4, architect D-A4); reopen if the operator wants a global ban.
- Question: Does the progress window offer Cancel, and which exit code?
  Answer: Yes; same path as KeyboardInterrupt, exit code 130, no project written (analyst Q3, architect D-B5, ux_analyst).
- Question: Synchronous steps freeze the progress window: worker thread or accept?
  Answer: Accept the freeze, show the step label before each step and record reservation R-A (architect D-B4 wins over the developer's worker-thread suggestion).

## Decisions and reservations — run 28d514aaf511 (dev, P5-docs-version)

- **D-1** « Preview between selection and montage » = read-only progress window « Préparation du montage ». Open question for the operator: (a) detected action moments per video, or (b) raw timeline before the draw → v1.5.2.
- **D-2** Shown only for a preview run with a display; CLI and headless runs unchanged.
- **D-3** Cancel offered (button, Escape, Enter, close): `KeyboardInterrupt` path, exit 130, no project written.
- **D-4** Exclusion scope: per slot, window session only; « Tout régénérer » clears it.
- **D-5** If nothing else fits the slot stays excluded, message « Trou restant »; MD-27 closes the gap at write time; no fallback to a rejected excerpt.
- **D-6** `replace` and `keep` on an empty slot also honour `rejected`.
- **D-7** `combine_music`, `analyze_beats`, `choose_transitions` stay synchronous; the window freezes (R-A).
- **D-8** The second headless phase (add a song) reuses the same progress helper.
- **D-9** `VERSION` → `v1.5.1`, CHANGELOG `[1.5.1]`, docs in French.
- **R-1** Manual trial with a display on real footage (Windows). Owner: operator. Reopen: before tagging `v1.5.1`.
- **R-A** Window freezes during synchronous steps. Owner: developer. Reopen: if the operator reports the window looks hung.
- **R-2..R-5** Inherited unchanged from v1.5.0 (CVE-2025-52194 soundfile, CVE-2026-135290 OpenCV, Windows `.venv` run, verbatim pytest output).
- **Evidence (P5):** `python -m pytest tests -q` → `306 passed in 3.58s` (Python 3.14.4, Linux bench). `auto_beat.py -v` not run (no `cv2` here). The AC-53/AC-54-fail-on-v1.5.0 proof was not run: Not Tested.

- **Full-suite gate.** the full suite is red on the integrated branch (shard 1, shard 2, shard 3, shard 4, shard 5). Phase dev.

- **Full-suite gate.** the full suite is red on the integrated branch (shard 1, shard 2, shard 3, shard 4, shard 5). Phase dev.

- **Full-suite gate.** the full suite is red on the integrated branch (shard 1, shard 2, shard 3, shard 4, shard 5). Phase dev.

## Reservation accepted by the console: review

Accepted in dev with reservations after 2 returns:
Exclusion fix and its tests are sound and 306 tests pass here. Three defects remain that implement can fix: (1) a cancel during a synchronous stage is ignored and the preview still opens (return 130 after the finally block); (2) the add-music pass has no progress window, contradicting D40 and AC-57, so implement it or amend the spec; (3) the decisions file has the 'Full-suite gate' bullet three times, so collapse it and commit. Reservations (dev): the red shard output was not reproduced, progress_ui was not tested on a real display, and vulnerability feeds were not consulted. Plan mode blocked all edits and commits.

- **Full-suite gate.** the full suite is red on the integrated branch (shard 1, shard 2, shard 3, shard 4, shard 5). Phase dev.

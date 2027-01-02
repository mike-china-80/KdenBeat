# Plan of run 28d514aaf511

Written by the orchestration console from the `plan` step (passed), phase dev.

## Request

v1.5.1

l'exclusion ne fonctionne plus !! corriges

je veux un preview de ce qu'il se passe entre la selection et le preview du montage

## Plan

# Plan v1.5.1 for montage_beat: exclusion fix and preparation window

## Summary

- **Item 1, exclusion:** "Exclure" does nothing visible because the fill redraws the excerpt that was just excluded. The plan makes the fill honour the excluded excerpts, adds a new status line for the three outcomes, and moves that line out of the button bar.
- **Item 2, preview between selection and montage:** a new read-only window, "Préparation du montage", shows progress while the app analyses the music and videos between the launcher and the preview window. I read "preview" as progress, not a content preview. The operator may want something else (see decision D-1).
- **Not verified:** nothing has been run or edited. Plan mode is active and python is not used, so the root cause comes from reading the code and the developer's check, not from a failing test.
- **Not written:** `docs/tasks/run-28d514aaf511-decisions.md` and the commit the step asks for. Plan mode forbids both. Task T5 writes and commits the decisions file.

## Reconnaissance

Project `/mnt/c/DEV/montage_beat`, branch `task/v1.5.1`, based on `b931e72` (v1.5.0). The files are French-language docs plus `auto_beat.py`, `preview_ui.py`, `launcher_ui.py` and `project_io.py`. There is no `spec/` pair and no blob pin in this project, so the AcpGenerator spec-gate rules do not apply. The governing spec is `docs/spec-v1.5.0.md`, and a delta `docs/spec-v1.5.1.md` will be added.

**Spec clauses touched** (`docs/spec-v1.5.0.md`):
- D35 / MD-26 / F15 / AC-50: no absorption at the third exclusion, and the fill runs on every exclusion.
- D15 / F9: fill mode.
- D36 / MD-27 / AC-51: zero `<blank>` on V1.
- D11 / D13: launcher, and CLI fallback when there is no display.
- SEC-3: `-protocol_whitelist` before every `-i`.
- SEC-8 / SEC-9: version-read grep guard.

**Root cause of item 1** (developer and architect agree):
- `PreviewWindow.exclude()` (`preview_ui.py` ~l.1036) adds `self.shots[index]` to `self.rejected[index]`, sets `kept[index]=False`, then calls `fill_excluded()` (~l.1049).
- `fill_excluded()` calls `self.regenerate(current, mode="fill")`. The callback (`auto_beat.py` ~l.730) calls `fill_shots` (l.260), which calls `pick_shot(..., allow_fallback=False)` (l.191).
- `pick_shot` ends with a `random.choice` over the slice's action moments. `rejected` is never passed in, so the excluded excerpt is often the only candidate and comes back at once.
- `fill_excluded()` then sets `kept[i]=True`, so the card looks unchanged.
- `rejected` is honoured only in `draw_between` (~l.824).
- Secondary cause: `exclude()` stores `self.shots[index]`, which may be a 3-tuple or a moved start. The key must be the normalised pair `(video, start)`, plus `(video, drawn[index])`.
- Ruled out: the early return at l.1060 (it is correct behaviour), MD-27 (it only runs at Confirm), and the random state.

**Item 2 facts:**
- `generate_kdenlive` (`auto_beat.py` l.608-768) is headless between `launcher_ui.show_launcher` and `show_preview`. It runs `combine_music`, `analyze_beats` (l.683), a `ThreadPoolExecutor` over `find_action_moments` with `future.result()` in submission order (l.691-708), and `choose_transitions` (l.716).
- A second headless pass happens when `show_preview` returns a string (add a song): `combine_music`, `analyze_beats`, `choose_transitions` (l.747-758).
- `load_preview()` / `load_launcher()` (l.586-606) are the lazy-import pattern to copy.
- `test_import_auto_beat_never_imports_tkinter` must still pass.

**Tests to know:**
- `tests/test_auto_beat.py`, `test_p3_regenerate_callback_freezes_fill_signature` (~l.917), must pass unchanged.
- The `generate_kdenlive(preview=True)` tests are at about l.204, 214, 231, 756, 790, 876, 929 and 1002. They must patch `load_progress` to `None`, because tkinter is a MagicMock there and `display_available()` would otherwise be truthy.
- `test_generate_interrupt_returns_130...` (l.268) pins `shutdown == [((), {"wait": False, "cancel_futures": True})]`.
- `tests/test_preview_ui.py`: `make_window` (l.46) and the `regen(current=None, mode="all")` stubs (l.615-664, l.1040-1066) need the new keyword.
- `test_reexclude_refilled_slot_repeatedly_never_absorbs` (l.1055+) changes deliberately.
- No test pins the string `1.5.0`. `VERSION` is read at runtime (`auto_beat.read_version`).

## Roles consulted

| Role | Input |
|---|---|
| analyst | EX-1..EX-5 and PR-1..PR-7 with acceptance criteria and edge cases. Opened three questions on item 2, answered in D-1 to D-3. |
| architect | D-A1..D-A4 and D-B1..D-B7. Uses the keyword `rejected`. Wins over the developer's name `avoid` (team_lead rule 1). |
| ux_analyst | Flow contract: states X0..X3 and exact French strings, the four-step progress window, cancel behaviour, and the error and empty states. |
| ui_designer | `fill_status` moved to its own wrapping line; window layout, census and assertions for the progress window. |
| developer | Confirmed the root cause, the exact edits, the task split and the tests that change. |
| tester | AC list, a regression test that fails on v1.5.0, a seeded-determinism check, an ordering test, the evidence to record, and what cannot be tested headlessly. |
| documentalist | Doc file list, owners, and the decisions-file entries. |
| itso | **No impact.** No new subprocess, no new input, no dependency and no ffmpeg `-i`. The SEC-3 and SEC-8/9 guards are kept as regression checks. Reopen if `progress_ui.py` ever spawns a process. |
| dba_dwh_specialist | **No impact.** No data or pipeline storage. |
| spec_specialist | **No impact on `spec/`.** The project has no pinned pair. The delta `docs/spec-v1.5.1.md` is written by the documentalist in T5. |

**Conflict resolved:** the keyword is `rejected` (architect), not `avoid` (developer).

## Decisions

Each operator-facing question was settled in dev by the prudent reversible option.

- **D-1. Meaning of "preview between selection and montage".** A read-only progress window "Préparation du montage". Reason: it is the only reading that changes no output and can be removed by deleting one call. Question for the operator: did you want instead (a) the detected action moments per video, or (b) the raw timeline before the draw? That would be v1.5.2.
- **D-2. When it appears.** Only for a preview run with a display. The CLI and headless runs keep the console prints unchanged.
- **D-3. Cancel.** Offered, and it takes the same path as `KeyboardInterrupt`: return 130 and "Analysis interrupted: no project written." The window close button and Escape behave the same. Escape and Enter both cancel, following the UI designer.
- **D-4. Scope of the exclusion.** Per slot, in the window session only. It is not saved in the project and not kept across "Tout régénérer", which clears it as today. Reopen if the operator wants "this excerpt never again, anywhere".
- **D-5. Nothing else fits.** The slot stays excluded. The message gives "Trou restant", and MD-27 coverage still closes the gap at write time. There is no fallback to a rejected excerpt.
- **D-6. `replace` and `keep` on an empty slot.** They also honour `rejected` via `reroll_shot(..., rejected=None)`. The change is cheap and gives a consistent rule.
- **D-7. Blocking stages.** `combine_music`, `analyze_beats` and `choose_transitions` run on the main thread, so the window is frozen during them. It shows the step label, drawn once before each step. This is recorded as a reservation (R-A below). The developer suggested a worker thread for `analyze_beats`; the architect accepts the freeze, and the architect wins.
- **D-8. Second headless phase** (add a song). The same progress helper is reused, because it is cheap once the helper exists.
- **D-9. Version.** `VERSION` becomes `v1.5.1`. CHANGELOG entry `[1.5.1]`. Project docs stay in French, as they are today.

Reservations for the decisions file:
- **R-1:** manual trial with a display on real footage, Windows machine. Owner: operator. Reopen: before tagging `v1.5.1`.
- **R-A:** the window freezes during the synchronous steps. Owner: developer. Reopen: if the operator reports the window looks hung.
- **R-2 to R-5:** inherited unchanged from v1.5.0 (CVE-2025-52194 soundfile and CVE-2026-135290 OpenCV dev reservations, Windows `.venv` run, verbatim pytest output).

## Lessons from earlier reviews

Each class applies to this request. The rule and the check apply from the first increment.

| Class of error | Rule | Acceptance check |
|---|---|---|
| Unmeasured or contradictory test claims (runs 87c7178fd4ce, 54c9b6d78d59, e3e23116f488) | Quote only measured `python -m pytest tests -q` output. If python is unavailable, write "Not Tested" and do not state a count. | `docs/tasks/v1.5.1.md` holds verbatim output with the command and interpreter, and the notes and decisions file do not contradict it. |
| Missing tests for UI, CLI and error paths (e3e23116f488) | Every new behaviour gets a named test. | AC-01..AC-26 below map to test names, listed in the task note. |
| Security guards missed at a site (fbe6815d36d6) | New code adds no `-i` site. The SEC-3, SEC-5, SEC-8 and SEC-9 tests must stay green. | Existing whitelist and grep-guard tests pass, and `progress_ui.py` contains no `subprocess`. |
| Wrong recorded cause or stale note (run 86e31290bc59) | Fix the root cause the code shows, and record the cause actually measured. | The task note states the `rejected` cause and AC-01 fails on v1.5.0. |
| Pool and teardown races (e3e23116f488) | `shutdown(wait=False, cancel_futures=True)` stays. Close the progress window in `finally` before `show_preview`. | AC-23 and AC-25. |
| Spec or docs claiming what is absent (run 670925b03f80) | Docs describe only delivered behaviour, and every AC names a test. | Documentalist cross-check before the commit. |
| Committed personal data (run 86e31290bc59, 804a21a90a58) | No home paths or user names in committed notes. | Grep on the new docs for `/home/`, `C:\Users` and e-mail addresses. |
| Read-only reviews that skip evidence (runs 87c7178fd4ce, 670925b03f80) | The implement step runs the suite and records the result, and the review step does not invent results. | Task note evidence section. |

## Tasks and ownership

```acp-tasks
[
  {"id": "P1-rejected-contract", "depends_on": [], "files": ["auto_beat.py", "tests/test_auto_beat.py"]},
  {"id": "P2-exclusion-ui", "depends_on": [], "files": ["preview_ui.py", "tests/test_preview_ui.py"]},
  {"id": "P3-progress-window", "depends_on": [], "files": ["progress_ui.py", "tests/test_progress_ui.py"]},
  {"id": "P4-progress-wiring", "depends_on": ["P1-rejected-contract", "P3-progress-window"], "files": ["auto_beat.py", "tests/test_auto_beat.py"]},
  {"id": "P5-docs-version", "depends_on": ["P1-rejected-contract", "P2-exclusion-ui", "P4-progress-wiring"], "files": ["VERSION", "CHANGELOG.md", "README.md", "docs/spec-v1.5.1.md", "docs/tasks/v1.5.1.md", "docs/releases/v1.5.1.md", "docs/tasks/run-28d514aaf511-decisions.md"]}
]
```

### Shared files that force serial work

- `auto_beat.py` and `tests/test_auto_beat.py`: P1 then P4 (P4 depends on P1).
- `VERSION`, `CHANGELOG.md`, `README.md` and the docs: P5 only, last, so it does not collide with the code tasks.
- P1, P2 and P3 own disjoint files and may run in parallel. P2 only needs the keyword contract `rejected=None` that P1 defines, stated in the P2 stubs.

### P1-rejected-contract: honour the excluded excerpts in the fill (auto_beat.py)

- `pick_shot(..., allow_fallback=True, rejected=None)`: drop candidates where `(idx, t) in rejected`. Return `None` when none remain and `allow_fallback` is False. The fallback branch is unchanged.
- `reroll_shot(..., rejected=None)` forwards it.
- `fill_shots(catalog, durations, shots, song_duration, rejected=None)`: `rejected` is a per-slot list of sets, tolerant of `None` and of a short list. It passes `rejected[index]` to `pick_shot`.
- `regenerate(current=None, mode="all", rejected=None)`: forwards `rejected` in the fill branch only.
- With `rejected` empty, no extra `random` call is made, so the output for a given `--seed` stays identical.
- Acceptance checks (tester):
  - AC-01 `test_regression_exclusion_single_candidate_not_redrawn`: one video, one action moment, `fill_shots(..., rejected=[{(0, 1.0)}])` returns `[None]`. It raises `TypeError` on v1.5.0.
  - AC-02: 200 draws with 3 candidates, one rejected, never returns the rejected one.
  - AC-03: all candidates rejected, no fallback, returns `None`.
  - AC-04: all rejected, with fallback, still returns a tuple.
  - AC-05: `reroll_shot` honours `rejected`, and without it gives the v1.5.0 result.
  - AC-06: the fill branch of the regenerate closure forwards `rejected`, and `mode="all"` accepts the keyword.
  - AC-12: `test_p3_regenerate_callback_freezes_fill_signature` passes unchanged. The `!= current or True` tautology at ~l.936 is fixed.
  - AC-14 and AC-14b: same seed, same result with `rejected` empty or `None`, and byte-identical `.kdenlive` on two runs. Compare against a v1.5.0 golden file if a worktree is available.

### P2-exclusion-ui: exclusion feedback (preview_ui.py)

- `exclude()` also adds `(video, drawn[index])`, normalised to a 2-tuple.
- `fill_excluded()` calls `regenerate(current, mode="fill", rejected=self.rejected)`. It also skips any filled slot whose shot is in `self.rejected[index]`, as a guard against a naive callback.
- Three French status strings as module constants, replacing the previous `fill_status` text:
  - replaced: `Plan {n} exclu : remplacé par {fichier} (entrée {t}).`
  - nothing else fits: `Plan {n} exclu : aucun autre plan disponible pour cet emplacement. Trou restant : {hole:.1f} s — ajoutez des rushs ou gardez des plans plus longs.`
  - song already covered: `Plan {n} exclu : la sélection couvre déjà toute la chanson ({song:.1f} s), aucun remplacement nécessaire.`
- `fill_status` moves to its own full-width line above the action bar, with `justify="left"`, `anchor="w"` and `wraplength = max(240, window width − 24)`, updated on `<Configure>`. It stays non-focusable, so `tab_order` is unchanged.
- The clearing rule in `refresh_all` (~l.565) also handles the new "Plan … exclu" texts, so a stale message never survives the next message.
- Docstrings in `show_preview` are updated.
- Acceptance checks:
  - AC-01b `test_exclusion_single_candidate_stays_excluded`: the stub calls the real `fill_shots`. After `exclude(0)`, `kept[0]` is False and `shots[0]` is None. It fails by assertion on v1.5.0.
  - AC-07: `rejected[i]` holds both `(video, start)` and `(video, drawn[i])` after a moved shot.
  - AC-08: the stub receives `rejected is window.rejected` with `mode="fill"`.
  - AC-09: one exact-text test for each of the three strings. The "already covered" case makes zero `regenerate` calls.
  - AC-10: `test_reexclude_refilled_slot_repeatedly_never_absorbs` is rewritten deliberately, with a reason in its docstring. Four exclusions grow `rejected[0]` to four entries and `absorb` is never called. A second case, where the only alternative is rejected, leaves the slot excluded.
  - AC-11: every `regen(current=None, mode="all")` stub accepts `rejected=None`.
  - AC-13: "Tout régénérer" still resets `rejected`.
  - UI: the parent of `fill_status` is not the action bar, and `wraplength` is as specified.

### P3-progress-window: new module progress_ui.py

- Class `ProgressWindow`: `set_stage(label)`, `set_progress(done, total, detail)`, `pump()`, `close()` and a `cancelled` flag. `pump()` never blocks. `close()` and `pump()` after close do not raise. A `TclError` is treated as cancel.
- Layout, per the UI designer:
  - Title "Préparation du montage", not resizable, centred, width 480 px.
  - One label with the sentence "Le montage se prépare : la fenêtre d'aperçu s'ouvrira automatiquement."
  - One step label "Étape k/4 — …", with file names shortened in the middle at 60 characters.
  - A determinate progress bar and the counter "{n} sur {m} vidéos analysées", shown only in the video step. When `m == 0`, they are hidden.
  - An "Annuler" button with initial focus.
- Cancel: the button, Escape, Enter and `WM_DELETE_WINDOW` all call `cancel`. The button becomes disabled, with the text "Annulation en cours — fin de l'analyse en cours…". A second call does nothing. Tab order holds only the Cancel button. The window makes no subprocess call and imports no `auto_beat`.
- Acceptance checks:
  - AC-20: API and boundaries, including double `close()` and `pump()` after `close()`.
  - Census: 1 button, and the bar only in the video step.
  - The title is exact, and `resizable() == (False, False)`.
  - The cancel states and the idempotence.
  - The sentence text is exact.
  - No Tk instance when there is no display.

### P4-progress-wiring: generate_kdenlive and the loader (auto_beat.py)

- `load_progress()`, a lazy loader copied from `load_preview()`. It returns `None` on `ImportError` or with no display. `auto_beat` never imports tkinter at import time.
- In `generate_kdenlive`, with `preview` and a progress window available:
  - The window opens before `analyze_beats`, with the music and beat stages labelled before each blocking call.
  - The future loop becomes a small helper, for example `_collect(futures, videos, progress)`, using `future.result(timeout=0.05)`. On `TimeoutError` it calls `pump()` and checks `cancelled`, and the log order and `analyses.append` order are unchanged. Use `concurrent.futures.TimeoutError`.
  - Cancel raises into the existing interruption path: cancel futures, print "Analysis interrupted: no project written.", return 130. `main()`'s `os._exit(130)` stays valid.
  - `progress.close()` runs in a `finally` and is complete before `show_preview` creates its own `tk.Tk`.
  - The add-a-song pass (l.747-758) reuses the same helper.
- Without progress, behaviour and console output are unchanged.
- Version text: do not put `read_version` or `APP_VERSION` on a line that also contains "subprocess" or "command" (SEC-8/9). The window title does not show the version.
- Tests:
  - An autouse fixture or helper patches `load_progress` to `None` in every preview test.
  - AC-21: `auto_beat` import does not pull in `progress_ui` or tkinter, and `load_progress()` returns `None` on `ImportError`.
  - AC-22: the 2×2 matrix of preview and display.
  - AC-23: cancel gives 130, `shutdown(wait=False, cancel_futures=True)`, the message, and no file written. It matches the `KeyboardInterrupt` run.
  - AC-24: `pump` is called on timeouts and the result equals the no-progress path.
  - AC-25: a shared mock records `close` before `show_preview`, on the normal, cancel and exception paths.
  - AC-26: a grep or test confirms `load_progress` is patched in every preview test.

### P5-docs-version: documents and version (documentalist, last)

- `VERSION` to `v1.5.1`. `CHANGELOG.md` `[1.5.1]` with Corrigé (exclusion), Ajouté (window), Modifié. README: `-v` lines and the current-version line that point to 1.5.1, the exclusion description, and the new window before the preview.
- `docs/spec-v1.5.1.md`: a delta on 1.5.0.
  - D37: `rejected` is honoured by the fill, amending D35.
  - D38: the progress window.
  - D39: shown only with a display.
  - D40: order, lifetime and cancel.
  - AC-53..AC-57 and MD-28..MD-30.
  - An explicit statement that D15 and D35 are amended, not rewritten.
- `docs/tasks/v1.5.1.md` (user-visible changes, how to try, verbatim measured evidence, AC-to-test table, limitations) and `docs/releases/v1.5.1.md`.
- `docs/tasks/run-28d514aaf511-decisions.md`: the decisions D-1..D-9 and the reservations R-1, R-A and R-2..R-5, and the commit on the task branch with the Claude trailer.
- Acceptance: the version string is identical in `VERSION`, `-v` output and the CHANGELOG, and the docs contain no personal data.

## Verification

1. `python -m pytest tests -q` on the task branch. Record the verbatim output and the interpreter. If python cannot run, record "Not Tested". Diff the failure list against the v1.5.0 baseline, 260 passed on the Linux bench, with the Windows `.venv` failures per `docs/tasks/v1.5.0.md`.
2. Prove AC-01 and AC-01b fail on v1.5.0 by running just those tests in a worktree of `b931e72` and keeping the red output.
3. `python auto_beat.py -v` prints `montage_beat v1.5.1`. `--help` still lists 8 options.
4. Manual trial (R-1): on a machine with a display and real footage, confirm that:
   - The preparation window appears, updates and cancels without writing a project.
   - It is gone before the preview opens.
   - Excluding a shot with one candidate leaves the visible "Trou restant" hole with the message.
5. ITSO and tester review the same synchronized commit SHA.

## Not verifiable headlessly

Real Tk rendering and event-loop responsiveness, the freeze during synchronous steps, and Windows-only behaviour. These are carried by reservation R-1.

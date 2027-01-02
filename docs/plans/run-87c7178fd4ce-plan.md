# Plan of run 87c7178fd4ce

Written by the orchestration console from the `plan-review` step (passed), phase dev.

## Request

1.5.0

on verifie que tout est bien délivré et je rechech 1.4.1 

je veux un about qui donnes la version et en commande ligne -v 

je veux que 3 exclusions sucessive ne fassent plus ce comportement étrange qui reinit les exclusions

je voudrais lors de l'eclusion d'une partie de vidéo que le temps soit réalloué a d'autre capture pour garder le temps total sur la durée de la chanson mais qu'il n'y ai jamais de trou dans la vidéo générée.

## Plan

I'll start by reading the draft plan and the console AGENTS.md, then the role files I need.Now let me read the Project Lead profile and the UX/UI role profiles I need to verify against the task scope.I have the draft plan and the role profiles. Now let me verify the plan's reconnaissance claims against the actual project, and check the subagent tooling for consulting the Project Lead.Let me verify the plan's key reconnaissance claims against the actual source files.The Project Lead review came back APPROVE-WITH-RESERVATIONS with two small corrections (harmonize R-1's owner, add R-3 for the Windows-only suite) and confirmation that the UX Analyst and UI Designer consultations are correctly in scope. I verified the reconnaissance anchors myself against the tree (`VERSION`=v1.4.1 unread by code, `MAX_EXCLUSIONS=3`/`ABSORBED` at preview_ui.py:40-41, absorb-at-3 in `exclude()` :1033-1043, counter resets :230/:845/:1027/:1123, `<blank>` at auto_beat.py:434, `TAB_SLOTS=12`, no About anywhere). Here is the complete revised plan.

---

# Plan — montage_beat v1.5.0 (run 87c7178fd4ce, branch `task/v1.5.0`, phase dev, plan-review revised)

## Request (verbatim, operator)

1.5.0

on verifie que tout est bien délivré et je rechech 1.4.1

je veux un about qui donnes la version et en commande ligne -v

je veux que 3 exclusions sucessive ne fassent plus ce comportement étrange qui reinit les exclusions

je voudrais lors de l'eclusion d'une partie de vidéo que le temps soit réalloué a d'autre capture pour garder le temps total sur la durée de la chanson mais qu'il n'y ai jamais de trou dans la vidéo générée.

## 1. Reconnaissance

Governing specs (project docs, French, delta pattern):
- `docs/spec-v1.4.0.md` — governing spec: §2 `auto_beat.py` (2.8 decisions D1–D20, 2.9 flux F1–F10, 2.11 AC-1..AC-33, 2.13 MD-1..MD-22, 2.14 SEC-1..SEC-7), §3 `retag_date.py`.
- `docs/spec-v1.4.1.md` — v1.4.1 delta: §2–§3 (D21–D32, F11–F13), §4 AC-34..AC-47 (all "à vérifier"), §5 known points (incl. 3 failing tests: `tests/test_auto_beat.py:258`, `tests/test_project_io.py:61`, `tests/test_project_io.py:316`; no automated tests for D21–D32), §6 unchecked delivery-verification checklist. Baseline pins at HEAD `8cd79dd`: spec-v1.4.0.md sha256 `0fa033d6…` / 114 lines; spec-v1.4.1.md sha256 `895fac61…` / 97 lines.

Files/functions the request touches (anchors re-verified read-only during plan-review):
- `auto_beat.py` — `build_parser()` (:724–752, seven pinned options, census comment AC-13/AC-18 at :727–729), `main()` bare-run launcher rule (:760–766), `write_project()` (:313 docstring contract; `None` slot → `<blank>` at :434; D2 `allowed` loop :397–400), `combine_music()` (:502–528), `output_path_for()` SEC-5 guard (:276–300). `VERSION` file = `v1.4.1`, read by nothing.
- `preview_ui.py` — `PreviewWindow.exclude()` (:1033–1043) with `MAX_EXCLUSIONS=3`/`ABSORBED` (:40–41) and `absorb()` (:774); counter `self.exclusions` resets at init :230, `keep()` :1027, `fill_hole()` :845, `_regenerate_all_now()` :1123; `fill_excluded()` (:1051); `ask_confirm()`/`HOLES_QUESTION` D31/AC-46 (:1129–1139); `slot_max()` D2 (:617), `source_max()` (:626); action bar `build_actions()` (:353–374).
- `launcher_ui.py` — actions frame (:310–321), `TAB_SLOTS=12` (:37), `tab_order` (:313–316), `census_ok()` (:225). No About anywhere; no menu.
- `project_io.py` — resume path (`load_project`, `shots_from_project` :243–281, 3-tuple overrides) — read-only, expected untouched.
- Tests: `tests/test_auto_beat.py` (census test :531, write_project tests :378/:392, CLI subprocess harness `run_cli_script` :525–529), `tests/test_preview_ui.py` (headless mocked-tk pattern :9–16, exclusion tests), `tests/test_launcher_ui.py` (census :324, tab order :336, :344), `tests/test_project_io.py`. Baseline: 232 passed / 3 failed (v1.4.1 release note); suite runs only in the Windows `.venv` (`.\\.venv\\Scripts\\python.exe -m pytest tests\\ -q`) — not runnable in this sandbox (reservation R-3).

Request-to-task mapping: (1) recheck v1.4.1 → P5; (2) About + `-v` → P1/P2; (3) 3 successive exclusions no longer reset → P3; (4) exclusion reallocation with zero gap → P4.

## 2. Lessons from earlier reviews

| Class of error (record) | Rule adopted for v1.5.0 | Acceptance check from the first increment |
|---|---|---|
| Unstructured step result (run 670925b03f80 validate: 3× "Vibe did not return a structured result") | Every step output ends with one parseable `OUTCOME:` JSON line | Plan-review parses the OUTCOME line of each step; P1 onward must emit it |
| Declared-but-unmeasured evidence ("suite red" with no output; VERIFY note vs "not run") | Only measured `pytest -q` output counts; counts recorded verbatim | P5 recheck records the actual measured run; no test count asserted without it |
| Spec moved without re-pin; docs claiming commits absent from the tree (D2/D3, run 670925b03f80) | Blob-pin discipline: before/after sha256 + line count of any touched spec file in the task note; every doc claim verified against the tree | DOC-8 pin block in `docs/tasks/v1.5.0.md`; no cited commit unless present in `git log` |
| Security regressions at ffmpeg `-i` sites / output-path escape (B-1/B-2, run fbe6815d36d6) | SEC-3 whitelist adjacency and SEC-5 guard covered by regression tests at every site, including new code | 6-site `-protocol_whitelist` adjacency test + SEC-5 test pass in every suite run |
| New criteria delivered without automated tests (spec-v1.4.1 §5/§6: no tests for D21–D32) | Every new AC-48+ gets ≥1 automated test in the same increment | Tester's AC→test-name mapping listed in P5 |
| Implementation claimed but absent from the tree (D1, run 670925b03f80) | Anchors verified in the reviewed commit before any "done" claim | Review greps for `read_version`, `-v/--version`, About button, zero-`<blank>` pass |

## 3. Scope, decisions and ownership

Material decisions (dev rule 10 — most prudent reversible option, recorded for the decisions file):
- **MD-23** `VERSION` is the single source of truth, read at runtime via `read_version()` from a `__file__`-derived path, validated `^v\\d+\\.\\d+\\.\\d+$`, fallback `\"unknown\"` (SEC-8/SEC-9: never in a command context, path never user-influenced).
- **MD-24** `-v`/`--version` = argparse `action=\"version\"`, one stdout line `montage_beat v1.5.0`, exit 0, short-circuits all other args; bare-run launcher rule untouched; option census amended 7 → 8; CLI help text stays English (one language per surface, ui_designer F1).
- **MD-25** About = `À propos` button (`messagebox.showinfo`, title `À propos de montage_beat`, body `montage_beat\\nVersion : vX.Y.Z`) appended after Annuler in **both** launcher and preview action bars; launcher `TAB_SLOTS` 12 → 13; tab orders extended by append only.
- **MD-26** the 3rd-exclusion absorb (D24/AC-38) and the `exclusions` counters are **removed**: `exclude()` = mark excluded + `fill_excluded()` reallocation; 1 click, 0 decisions, exactly one status message; `ABSORBED` deleted.
- **MD-27** never a gap: `write_project` emits zero `<blank>` on V1 whenever ≥1 shot is kept (previous placed clip extends over excluded slots, clamped to source frames; a leading excluded slot stretches the first kept clip back to position 0; frame math via `sec_to_frames` differences). `ask_confirm` loses the "write with holes" choice: with a remaining hole > 0.05 s it shows a 2-choice dialog (Combler puis écrire / Annuler, default Annuler); if coverage is impossible (footage shorter than song), the `Couverture impossible : …` message is shown and Confirmer is blocked — reservation R-1.

Reservations carried (dev, non-blocking per rule 10):
- **R-1** manual Kdenlive trial of the no-gap reallocation on real rushs — owner: **operator on the Windows dev box**; reopen: manual trial on real rushs before the v1.5.0 tag.
- **R-2** libsndfile CVE-2025-52194 via soundfile 0.14.0 (High, not in KEV; blocking in prod only, SEC-10) — owner: developer; reopen at next requirements bump.
- **R-3** the pytest suite is runnable only in the Windows `.venv`, not in this sandbox — owner: tester/documentalist; reopen: first measured Windows `.venv` run recorded verbatim as evidence in `docs/tasks/v1.5.0.md`.

Task order: one serial implementation lane P1 → P2 → P3 → P4 → P5 (shared files, §5), each task with its own tests in the same commits.

### P1-version-cli — version plumbing and `-v` CLI flag
Owner: developer. Files: `auto_beat.py`, `tests/test_auto_beat.py`.
- Add `VERSION_PATH`, `read_version(path=None)`, `APP_VERSION`; add `-v`/`--version` (`action=\"version\"`, `version=f\"montage_beat {APP_VERSION}\"`) as the last argument in `build_parser()`; amend the AC-13/AC-18 census comment to eight options.
- Acceptance checks: `python auto_beat.py -v` and `--version` → exit 0, exactly one stdout line equal to `montage_beat ` + stripped `VERSION` content, empty stderr, no window, nothing written, works with `-v -d … -m …` combined; `--help` lists exactly 8 options; `VERSION` missing/invalid → `montage_beat unknown`; census test `test_auto_beat.py:531` amended to eight options; `test_import_auto_beat_never_imports_tkinter` still passes; version string never appears in any subprocess argv (SEC-8/9 grep guard test).

### P2-about-gui — « À propos » in launcher and preview
Owner: developer. Depends on P1-version-cli. Files: `launcher_ui.py`, `preview_ui.py`, `tests/test_launcher_ui.py`, `tests/test_preview_ui.py`.
- Add `ABOUT` button after Annuler in both action bars; lazy `import auto_beat` inside the handler; `messagebox.showinfo(ABOUT_TITLE, f\"montage_beat\\nVersion : {auto_beat.read_version()}\", parent=...)`; `TAB_SLOTS` 12→13, tab_order append.
- Acceptance checks: launcher census tests amended (`button_texts` +1, 13-slot tab order, planted-dead-control still turns red); preview action-bar About test; mocked `showinfo` called once with the exact title/body containing the `VERSION` string; About click stops playback in preview; no existing string/layout/tab slot changed.

### P3-no-absorb-reset — 3 successive exclusions no longer absorb/reset
Owner: developer. Depends on P2-about-gui (shares `preview_ui.py`). Files: `preview_ui.py`, `tests/test_preview_ui.py`.
- Delete `MAX_EXCLUSIONS`, `ABSORBED`, the absorb-at-3 branch in `exclude()`, and the `self.exclusions` counter (init :230, resets :1027/:845/:1123). `exclude()` = stop playback, `rejected.add`, `kept=False`, `fill_excluded()`, `refresh_all()`. `absorb()`/`release()` stay for the `SHORT_SLOT` paths.
- Acceptance checks: excluding the same slot 3× (and 4×) leaves it excluded, never fires absorb/`ABSORBED`, `exclusions` attribute gone, `fill_excluded` runs each time; new regression tests pin this (AC-38/D24 amended — previously unpinned); incidental `exclude()` tests re-run green.

### P4-no-gap-reallocation — reallocation on exclusion, zero `<blank>` in the written project
Owner: developer. Depends on P1-version-cli, P3-no-absorb-reset. Files: `auto_beat.py`, `preview_ui.py`, `tests/test_auto_beat.py`, `tests/test_preview_ui.py`, `tests/test_project_io.py`.
- `write_project`: covering pass before playlist emission — each excluded slot's interval is covered by extending the previous placed clip (clamped to source frames) or, for a leading excluded run, stretching the first kept clip to position 0; zero `<blank>` in playlist2/playlist3 whenever ≥1 kept shot; frame-level contiguity (`pos[i+1] == pos[i] + len[i]`), no overlap (AC-44), no 1-frame hole (AC-47); total kept coverage == song duration within `HOLE_TOLERANCE` 0.05 s.
- `ask_confirm`: 2-choice dialog (`askokcancel`, title `Trous dans le montage`, default Annuler), "écrire avec les trous" branch removed; impossible coverage → `Couverture impossible : {hole:.1f} s restent sans plan — ajoutez des rushs utilisables.` and Confirmer blocked.
- Acceptance checks (tester's table): `None` slots → zero `<blank>`; middle/leading excluded slots covered; amended tests :378/:392; resume round-trip of a reallocated project is lossless (AC-42, `project_io` untouched, new round-trip test); same `--seed` twice → byte-identical project; full suite green except the 3 known pre-existing failures, which keep their own disposition.
- Security regression checks in the same commits: 6-site whitelist adjacency, SEC-5 escape test, no `shell=True`/`eval` in the diff.

### P5-v141-recheck-docs — v1.4.1 recheck, spec and version documentation
Owner: documentalist (with tester evidence). Depends on P1–P4. Files: `VERSION`, `CHANGELOG.md`, `README.md`, `docs/spec-v1.4.1.md`, `docs/spec-v1.5.0.md`, `docs/tasks/v1.5.0.md`, `docs/releases/v1.5.0.md`.
- Execute the `docs/spec-v1.4.1.md` §6 checklist with recorded evidence: measured baseline `pytest -q` output on `8cd79dd` (verbatim), disposition of the 3 failing tests, AC-34..AC-47 test mapping, ITSO ffmpeg-join audit filed as evidence (clean), §5 points 1–3 arbitration; tick or reserve each §6 item with owner + reopen condition.
- Write `docs/spec-v1.5.0.md` (French delta pattern, D33+/AC-48+, amends AC-13/AC-18, D13, D24/D31, AC-38/AC-46), `docs/tasks/v1.5.0.md` (5 sections + blob-pin block with before/after sha256+line counts of the spec pair), `docs/releases/v1.5.0.md`, `CHANGELOG.md` `## [1.5.0]`, README `-v`/About (French), `VERSION` = `v1.5.0`.
- Acceptance checks (DOC-1..DOC-9): all artifacts exist, cross-links resolve, version string identical across `VERSION` / `-v` / About / spec title / CHANGELOG / release note, pin block present, §6 has no silently unchecked item, census amendments consistent.

## 4. Specialist contributions (dev phase: only touched roles consulted; Project Lead review of this plan: APPROVE-WITH-RESERVATIONS)

- **analyst**: approve-with-reservations; backlog US-0..US-5 with Gherkin criteria; blocking findings BF-1..BF-4 (version surface, census conflict, absorb contradiction, reallocation fallback); open questions Q1–Q7 — resolved per §3.
- **architect**: approve-with-reservations; MD-23..MD-27, AC-48..AC-52, D4 contract amendment, file-by-file ownership — adopted in §3.
- **itso**: APPROVE-WITH-RESERVATIONS; SEC-3 PASS at all six `-i` sites, SEC-5/SEC-1 intact, `combine_music` join audit CLEAN (v1.4.1 §6 item can be ticked with this evidence); new SEC-8/SEC-9 pinned; SEC-10 libsndfile CVE-2025-52194 carried as dev reservation R-2.
- **developer**: feasible; code shapes, edge cases, risk points (census brittleness, frame-grid rounding, headless mocks, baseline drift); validation only on the Windows `.venv` (R-3).
- **tester**: 15-row Given/When/Then acceptance table (adopted into §3), headless pattern, recheck evidence plan, risks (rounding, determinism, AC-44/AC-47).
- **documentalist**: DOC-1..DOC-9 artifact requirements and pin baseline — adopted in P5.
- **ux_analyst** (consulted first, own wave — request touches GUI dialogs, CLI presentation and preview exclusion interactions, so the role is in scope): flow contract T-A/T-B with cited current flows, state inventories, wording rules, friction log (F-A1..F-A4, F-B1..F-B5), acceptance criteria. Recorded contribution matches the task scope.
- **ui_designer** (consulted after, consuming the UX flow contract — also in scope for the same reason): `showinfo` dialog spec with exact literals, placement/tab orders, CLI usage block at 80–200 columns, English CLI help (F1), impossible-coverage literal (F2), WCAG checklist all pass, "must NOT change" list. Recorded contribution matches the task scope and is consistent with the UX contract and MD-24/MD-25.
- **dba_dwh_specialist**: no impact — montage_beat has no database, warehouse or data pipeline; its data is local video/audio files and `.kdenlive` XML; no subagent spawned per dev-phase rule.
- **spec_specialist / operator_delegate**: not in the touched-role list for this dev run; request framing was done from reconnaissance (§1); no operator decision is required (dev rule 10).
- **team_lead** (plan-review consultation, read-only): APPROVE-WITH-RESERVATIONS; confirmed R-OG-81.1/81.2 structure, reconnaissance anchors, UX/UI scope fit, and reconciliation under the Strict Decision Rules; requested two corrections applied in this revision (R-1 owner harmonized to "operator on the Windows dev box"; R-3 added for the Windows-only suite).
- **Required-role gaps**: none blocking. Reservations: R-1, R-2, R-3.

## 5. Shared files that force serial work

- `auto_beat.py` — owned by P1-version-cli and P4-no-gap-reallocation.
- `preview_ui.py` — owned by P2-about-gui, P3-no-absorb-reset and P4-no-gap-reallocation.
- `tests/test_auto_beat.py` — owned by P1-version-cli and P4-no-gap-reallocation.
- `tests/test_preview_ui.py` — owned by P2-about-gui, P3-no-absorb-reset and P4-no-gap-reallocation.

Hence the single serial lane P1 → P2 → P3 → P4 → P5; no two implementation tasks run in parallel.

```acp-tasks
[
  {"id": "P1-version-cli", "depends_on": [], "files": ["auto_beat.py", "tests/test_auto_beat.py"]},
  {"id": "P2-about-gui", "depends_on": ["P1-version-cli"], "files": ["launcher_ui.py", "preview_ui.py", "tests/test_launcher_ui.py", "tests/test_preview_ui.py"]},
  {"id": "P3-no-absorb-reset", "depends_on": ["P2-about-gui"], "files": ["preview_ui.py", "tests/test_preview_ui.py"]},
  {"id": "P4-no-gap-reallocation", "depends_on": ["P1-version-cli", "P3-no-absorb-reset"], "files": ["auto_beat.py", "preview_ui.py", "tests/test_auto_beat.py", "tests/test_preview_ui.py", "tests/test_project_io.py"]},
  {"id": "P5-v141-recheck-docs", "depends_on": ["P1-version-cli", "P2-about-gui", "P3-no-absorb-reset", "P4-no-gap-reallocation"], "files": ["VERSION", "CHANGELOG.md", "README.md", "docs/spec-v1.4.1.md", "docs/spec-v1.5.0.md", "docs/tasks/v1.5.0.md", "docs/releases/v1.5.0.md"]}
]
```

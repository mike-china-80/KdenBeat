# Plan of run 800f3a7f7020

Written by the orchestration console from the `plan` step (passed), phase dev.

## Request

je veux avoir un plus long aussi dans le panneau de preview, que le temps de capture soit beacoup plus aléatoire 

qu on puisse choisir quand on alonge si c'est avant le début (actuel) ou après la fin (actuelle)

## Plan

I'll start by reading the console AGENTS.md and the role files, then explore the montage_beat project to understand what the request touches.Shell is denied; I'll use read_file for directory listings. Let me explore the project structure.Now let me explore the montage_beat project files to understand the capture/preview logic.Now let me read auto_beat.py, the core script where capture time (start) is chosen.I have the core picture. Now let me read the role profiles I'll need for consultations, and look at the docs/tests structure.Let me check the test files to understand existing coverage of resize/pick_shot, using the sandbox file tools.I have a full picture of the codebase now. Let me set up the task list and check available agent configs before launching consultation waves.Only a generic `explore` config exists, so I'll use generic subagents with role instructions as required. Launching wave 1: analyst, ux_analyst, and spec_specialist in parallel.Wave 1 spawned. Waiting for the three consultations.Analyst report received. Waiting for the ux_analyst and spec_specialist reports.UX Analyst report received. Waiting for the spec_specialist.Wave 1 complete. Launching wave 2: ui_designer (consuming the UX flow contract), architect, and developer in parallel.Developer report received. Waiting for ui_designer and architect.Wave 2 complete. Launching wave 3: tester, documentalist, and itso in parallel.Tester report received. Waiting for documentalist and itso.All consultations are in. Before drafting the plan, I'll route the compiled open questions through the Project Lead (team_lead) subagent for rule-10 prudent resolutions, as required.All consultations are complete and the team_lead has resolved the open questions under dev rule 10. I now have everything needed to write the plan.# Plan — montage_beat run 800f3a7f7020 (phase dev, read-only plan step)

Operator request (verbatim): « je veux avoir un plus long aussi dans le panneau de preview, que le temps de capture soit beacoup plus aléatoire ; qu'on puisse choisir quand on allonge si c'est avant le début (actuel) ou après la fin (actuelle) »

## Reconnaissance

**Governing spec clauses** (all under `/mnt/c/DEV/montage_beat/`):
- `docs/spec-v1.3.0.md` §2.8 « Décisions de conception (D1–D17) » — D2-lineage slot rule and D4 shots contract (operative text in `docs/spec-v1.1.1.md` §2.8 D10 and `docs/spec-v1.2.0.md` §2.8 D12/F8; code comments citing "D2/D4" resolve differently in the published tables — cite by heading, never bare D-ID), D15 (fill mode), D16 (text marker, never color alone), D17 (beat grid); §2.9 F6 (resize flow), F9 (fill); §2.11 AC-15/AC-16, AC-UI-1..8; §2.13 MD-1..MD-18; §2.14 SEC-1..SEC-7 (SEC-3 five whitelisted `-i` sites, SEC-5 output containment).
- `docs/spec-v1.1.0.md` §2.7 item 4 — `pick_shot` draw among action moments + deterministic slice-start fallback; `--seed` reproducibility via the `random` module only.
- `README.md` §3.B « Aperçu des plans » — user-facing mirror of `−`/`+` resize.

**Files and functions the request touches:**
- `preview_ui.py` — `PreviewWindow`: `build_card` (resize cluster, 7-stop authored tab order D5), `resize`/`lengthen`/`shrink`, `slot_max`, `source_max`, `max_duration`, `clamp_duration`, `update_resize_controls` (`(min)`/`(max)`/`(exclu)` text markers), `refresh_card` (Entrée/Sortie), `load_thumbnails` (`-ss` = start), `confirm` (D4 3-tuples). Constants `RESIZE_STEP=0.5`, `MIN_DURATION=0.5`.
- `auto_beat.py` — `pick_shot` (single funnel for `compute_shots`, `reroll_shot`, `fill_shots`), `write_project` (already clamps `start = max(0, min(start, frames−length))` and length to source).
- `project_io.py` — `shots_from_project` (resume round-trip of 3-tuples; expected no change).
- Tests: `tests/test_preview_ui.py` (56 test fns), `tests/test_auto_beat.py` (63), `tests/test_project_io.py` (28), `tests/test_launcher_ui.py` (42) — 189 baseline, mocked-tkinter pattern in preview tests.
- Version state: `VERSION` = v1.3.0; `CHANGELOG.md` top entry [1.3.0].

**Facts later steps must not re-derive:** lengthening today keeps `shots[index]=(video,start)` fixed and grows `durations[index]` — the extension always goes AFTER the excerpt end; max = `min(slot_max, source_max)` with `slot_max` = own slot + following EXCLUDED slots only, `source_max` = video duration − start − 0.5 s. The `pick_shot` no-fit fallback is deterministic (slice start). A BEFORE extension (start ↓, duration ↑, end fixed) is representable in the unchanged D4 3-tuple. `launcher_ui.py` is untouched by this request.

## Lessons from earlier reviews

- **Unstructured step result** (run 670925b03f80 validate, 3 identical failures « Vibe did not return a structured result »): rule — every step answer ends with one parseable `OUTCOME: {...}` line, no fences after it. Acceptance check from increment P1 onward: the final line of every step message is valid JSON after the `OUTCOME: ` prefix.
- **Missing plan declarations** (R-OG-81.2): rule — a multi-increment plan declares exactly one `acp-tasks` block and a « Shared files that force serial work » section. Acceptance check: this plan contains exactly one fenced `acp-tasks` block below and the named section; plan-review greps for both.
- **Unsubstantiated test claims** (run fbe6815d36d6 B-3 « suite red » with no output; run 54c9b6d7d59 contradictory test records): rule — test counts are only ever measured by running the suite, never estimated. Acceptance check: P2–P4 each end with a measured `python -m pytest tests/ -q` run in `.venv` whose counts are reported verbatim.
- **Docs citing commits/blobs not in the tree** (run 670925b03f80 D3 phantom re-pin commit): rule — never cite a commit, SHA or blob unless verified present in the tree first. Acceptance check: any commit/blob cited in a task note is verified with git in the same step that writes it.
- **Security-invariant regressions at touched ffmpeg call sites** (run fbe6815d36d6 B-1/B-2): rule — SEC-3 positional paired-plant tests must stay green from the first increment that edits `preview_ui.py` or `auto_beat.py`. Acceptance check: P2 and P3 both re-run `test_regression_B1_whitelist_immediately_before_every_i_at_all_five_sites` and `test_ffmpeg_i_always_carries_protocol_whitelist` and report the measured result.
- **Acceptance criteria without test evidence** (run e3e23116f488): rule — every new AC has at least one automated test in the owning test file before the increment is declared done. Acceptance check: AC-28..AC-33 each map to a named test in P2/P3/P4.

## Consultations summary (roles)

- **analyst**: backlog US-1..US-6 (MoSCoW), Gherkin ACs, 9 open questions; confirmed current direction is AFTER and the D4 contract needs no shape change.
- **spec_specialist** (framing): v1.4.0 delta over `docs/spec-v1.3.0.md`; affected components table; flagged the D-ID anchoring discrepancy.
- **ux_analyst**: counted current resize flow (1 click / 7 tab stops / 0 decisions), friction log FX-1..FX-5, proposed per-card Avant/Après selector (9 stops/card) and issued the flow contract.
- **ui_designer** (consumed the flow contract): exact widget spec — two `ttk.Button`s after `+`, labels `Avant`/`Après` with active `✓ Avant`/`✓ Après`, exact tooltips, `(début)` marker, 9-stop tab order, copy deck; verdict: flow contract holds, no changes.
- **architect**: D4 contract sound for BEFORE; direction state must be per-card and direction-aware `max_duration`; reset semantics on keep/replace/regenerate; `pick_shot` is the single funnel; proposed ADR D18/D19/D20; all reversible.
- **developer**: feasibility confirmed, low risk; concrete change estimate (~preview_ui.py bulk, ~10 lines in `pick_shot`, no change to `write_project`/`project_io`); task split; risks (stale `source_max` after start mutation, thumbnail staleness, D16 regression).
- **tester**: full test plan per file (+9–11 preview, +4–6 auto_beat, +1–2 project_io), UI census duty with paired plant, headless limits declared (real rendering Not Tested), command `python -m pytest tests/ -q`.
- **documentalist**: documentation deliverables with single-writer ownership; decisions register `docs/tasks/run-800f3a7f7020-decisions.md`; no secrets/PII.
- **itso**: APPROVE WITH RESERVATIONS — no new argv/`-i`, list-argv only, `-ss` bounded ≥ 0, SEC-1..7 unchanged; reservations R-1 (clamp start ≥ 0 in preview before `-ss`), R-2 (random-module-only draws), R-3 (vulnerability-intelligence feeds re-run at prod gate).
- **team_lead**: resolved all 10 open questions under rule 10 (dev) with most prudent reversible options — decisions below.
- **dba_dwh_specialist**: no impact — no database, warehouse or pipeline in this project; the `.kdenlive` XML is the only persistence file and its format is unchanged.
- **operator_delegate**: not consulted — no operator decision required; all questions auto-resolved under dev rule 10.

## Decisions (material, auto-resolved under team_lead rule 10)

1. « Plus long » = keep the cap `min(slot_max, source_max)`; longer excerpts come from the new BEFORE direction using headroom `start ≥ 0` (never crosses a kept slot).
2. Capture randomness = keep `random.choice` among action moments; the no-fit fallback becomes a `random.uniform` draw in the feasible slice window; all draws via `random` (seed-reproducible); fill mode `allow_fallback=False` untouched.
3. Direction UI = per-card Avant/Après two-button selector after `+`, default **Après**, `✓` text marker, `(début)` marker at `start == 0`, 9-stop tab order per card.
4. `−` always trims the end; direction applies to `+` only.
5. BEFORE clamps at `start == 0` (partial step absorbed into duration); `write_project`'s `max(0,…)` remains second line of defense (ITSO R-1).
6. Direction resets to Après (drawn start restored) on Garder-after-Exclure, Remplacer, Tout régénérer; resume opens Après; D4 3-tuple unchanged, no persisted direction.
7. Version target **v1.4.0**.

**Required-role gaps for review:** none — every role the request touches was consulted; dba_dwh_specialist recorded no-impact. Open reservations (owner, reopen condition): Q1 scope (analyst; reopen if operator wants crossing kept slots), Q2 distribution (analyst; reopen if operator wants fully uniform draws), Q9 no direction persistence (spec_specialist), Q10 version label provisional (team_lead), real-display rendering Not Tested headless (tester; reopen at a manual `--preview` session).

## Implementation tasks

```acp-tasks
[
  {"id": "P1-spec-gate", "depends_on": [], "files": ["docs/spec-v1.4.0.md"]},
  {"id": "P2-preview-direction", "depends_on": ["P1-spec-gate"], "files": ["preview_ui.py", "tests/test_preview_ui.py"]},
  {"id": "P3-random-capture", "depends_on": ["P1-spec-gate"], "files": ["auto_beat.py", "tests/test_auto_beat.py"]},
  {"id": "P4-resume-roundtrip", "depends_on": ["P2-preview-direction"], "files": ["project_io.py", "tests/test_project_io.py"]},
  {"id": "P5-docs-version", "depends_on": ["P2-preview-direction", "P3-random-capture", "P4-resume-roundtrip"], "files": ["README.md", "CHANGELOG.md", "VERSION", "docs/tasks/P2-preview-direction.md", "docs/tasks/P3-random-capture.md", "docs/tasks/P4-resume-roundtrip.md", "docs/tasks/run-800f3a7f7020-decisions.md", "docs/releases/v1.4.0.md"]}
]
```

### P1-spec-gate — the spec delta v1.4.0
Owner: spec_specialist. Writes `docs/spec-v1.4.0.md` (delta over v1.3.0): D18 (per-card Avant/Après direction selector, default Après, ✓ text marker, `(début)` at start==0, 9-stop tab order), D19 (BEFORE rides the unchanged D4 3-tuple), D20 (pick_shot fallback becomes a random-module uniform draw, seed-reproducible, `allow_fallback=False` unchanged), F10, AC-28..AC-33, MD-19+ incl. target v1.4.0, all citations by heading. Acceptance: spec gate passes; AC numbering extends AC-27 without renumbering.

### P2-preview-direction — the Avant/Après selector in the preview
Owner: developer. Owns `preview_ui.py` + `tests/test_preview_ui.py`. Implements per-card direction state (default Après), direction-aware `max_duration`/`clamp_duration` (Avant cap = `min(slot_max, duration + start)`; end invariant `start+duration ≤ source−0.5`), BEFORE mutates `shots[index]` start, `(début)` marker, thumbnail reload after BEFORE, reset to Après + drawn-start restore on keep/replace/regenerate, tab order 7→9, card census update. Acceptance (AC-28..AC-31, AC-UI-9..14): new tests for selector default/markers, BEFORE/AFTER mutation semantics, clamp at 0 with `(début)`, direction-aware caps, confirm() emits shifted 3-tuple, excluded disables selector, tab census 9 stops with paired plant; all existing `test_resize_*` green; SEC-3 paired-plant tests green; measured suite run reported.

### P3-random-capture — much more random capture start
Owner: developer. Owns `auto_beat.py` + `tests/test_auto_beat.py`. In `pick_shot`, the no-fit fallback becomes `random.uniform` over the feasible slice window mapped onto the covering video and clamped to source bounds; `allow_fallback=False` path untouched. Acceptance (AC-32/AC-33): fallback in-bounds over many draws, same-seed reproducibility, D15 fill tests stay green, `write_project` with BEFORE-extended 3-tuple clamps `in ≥ 0` with no overlap; SEC-3 tests green; measured suite run reported.

### P4-resume-roundtrip — BEFORE-extended shots survive resume
Owner: developer. Owns `project_io.py` (expected no code change) + `tests/test_project_io.py`. Acceptance (AC-31/AC-33): round-trip of a BEFORE-extended 3-tuple within one-frame tolerance, source byte-identical; measured suite run reported.

### P5-docs-version — documentation and version
Owner: documentalist (spec already landed in P1; task notes authored by each developer, reviewed by documentalist). Amends `README.md` « Aperçu des plans », writes `CHANGELOG.md` [1.4.0], sets `VERSION` v1.4.0, task notes, decisions register `docs/tasks/run-800f3a7f7020-decisions.md`, release doc `docs/releases/v1.4.0.md`. Acceptance: register agrees with run state; no secrets/PII; citations verified against the tree.

## Shared files that force serial work

None — every file above is owned by exactly one task, so P2 and P3 may run in parallel (disjoint files: `preview_ui.py`/`tests/test_preview_ui.py` vs `auto_beat.py`/`tests/test_auto_beat.py`). Serialization is by `depends_on` only: P4 waits for P2 (BEFORE contract semantics), P5 waits for P2–P4.

Read-only plan step: no project file was modified, created, deleted or committed in this step, so there is nothing to commit.

# Plan of run 800f3a7f7020

Written by the orchestration console from the `plan-review` step (passed), phase dev.

## Request

je veux avoir un plus long aussi dans le panneau de preview, que le temps de capture soit beacoup plus aléatoire 

qu on puisse choisir quand on alonge si c'est avant le début (actuel) ou après la fin (actuelle)

## Plan

Now let me verify the reconnaissance against the actual project files.The Project Lead review is complete: approve with reservations, reconnaissance confirmed against the code, UX/UI contributions confirmed in scope, R-OG-81.2 declaration compliant. No repo files were modified in this read-only step, so there is nothing to commit. Here is the complete revised plan.

---

# Plan — montage_beat run 800f3a7f7020 (phase dev, plan-review revised)

Operator request (verbatim): « je veux avoir un plus long aussi dans le panneau de preview, que le temps de capture soit beacoup plus aléatoire ; qu'on puisse choisir quand on allonge si c'est avant le début (actuel) ou après la fin (actuelle) »

## Reconnaissance

**Governing spec clauses** (all under `/mnt/c/DEV/montage_beat/`):
- `docs/spec-v1.3.0.md` §2.8 « Décisions de conception » — decision rows D1–D11 are inherited from v1.2.0 (v1.3.0:55); the operative D4-lineage texts are `docs/spec-v1.1.1.md` §2.8 D10 (resize = duration override, never a cut move) and `docs/spec-v1.2.0.md` §2.8 D12 (« (index, début, durée) » 3-tuple). Cite by heading, never bare D-ID: there is no literal `D4` row in v1.3.0. Same for §2.9 F6 (inherited from v1.1.1) and §2.11 AC-15/AC-16 (AC-1..AC-21 remain valid). D15 (fill mode), D16 (text marker, never color alone), D17 (beat grid); §2.14 SEC-1..SEC-7 (SEC-3: five whitelisted `-i` sites — 3 in `preview_ui.py` `extract_thumbnail`/`playback_command`/`write_excerpt`, 2 in `auto_beat.py` `read_keyframes`/`creation_date`; SEC-5 output containment).
- `docs/spec-v1.1.0.md` §2.7 item 4 — `pick_shot` draw among action moments + deterministic slice-start fallback; `--seed` reproducibility via the `random` module only.
- `README.md` (~line 100, §3 between subsections B and C) « Aperçu des plans (`--preview`) » — user-facing mirror of `−`/`+`.

**Files and functions the request touches** (verified at preview_ui.py / auto_beat.py / project_io.py):
- `preview_ui.py` — `PreviewWindow`: `build_card` (:253, resize cluster, 7-stop authored tab order), `resize`/`lengthen`/`shrink` (:519–530, mutate `durations[index]` only → extension always AFTER the excerpt end), `slot_max` (:497, own slot + following EXCLUDED slots only), `source_max` (:506, `duration − start − 0.5`), `max_duration = min(slot_max, source_max)` (:513–515), `clamp_duration` (:516), `update_resize_controls` (`(min)`/`(max)`/`(exclu)` text markers, :432), `refresh_card` (Entrée/Sortie), `load_thumbnails` (`-ss` = start), `confirm` (D4 3-tuples, :626). Constants `RESIZE_STEP=0.5`, `MIN_DURATION=0.5` (:36–37).
- `auto_beat.py` — `pick_shot` (:162, single funnel for `compute_shots`/`reroll_shot`/`fill_shots`; no-fit fallback at :193–197 is deterministic slice start), `write_project` clamps `start = max(0, min(start, frames−length))` and length to source.
- `project_io.py` — `shots_from_project` (:265–281, resume round-trip of 3-tuples; expected no change).
- Tests: `tests/test_preview_ui.py` (56), `tests/test_auto_beat.py` (63), `tests/test_project_io.py` (28), `tests/test_launcher_ui.py` (42) — 189 baseline, mocked-tkinter pattern in preview tests.
- Version state: `VERSION` = v1.3.0; `CHANGELOG.md` top entry `[1.3.0]`.

**Facts later steps must not re-derive:** lengthening today keeps `shots[index]=(video,start)` fixed and grows `durations[index]`; max = `min(slot_max, source_max)`. The `pick_shot` no-fit fallback is deterministic. A BEFORE extension (start ↓, duration ↑, end fixed) is representable in the unchanged D4 3-tuple. `launcher_ui.py` is untouched.

## Lessons from earlier reviews

- **Unstructured step result** (run 670925b03f80 validate, 3 identical failures « Vibe did not return a structured result »): rule — every step answer ends with one parseable `OUTCOME: {...}` line, no fences after it. Acceptance check from P1 onward: the final line of every step message is valid JSON after the `OUTCOME: ` prefix.
- **Missing plan declarations** (R-OG-81.2): rule — a multi-increment plan declares exactly one `acp-tasks` block and a « Shared files that force serial work » section. Acceptance check: this plan contains exactly one fenced `acp-tasks` block below and the named section; plan-review greps for both.
- **Unsubstantiated test claims** (run fbe6815d36d6 B-3; run 54c9b6d7d59 contradictory records): rule — test counts are only ever measured by running the suite. Acceptance check: P2–P4 each end with a measured `python -m pytest tests/ -q` run whose counts are reported verbatim.
- **Docs citing commits/blobs not in the tree** (run 670925b03f80 D3 phantom re-pin commit): rule — never cite a commit, SHA or blob unless verified present in the tree in the same step that writes it.
- **Security-invariant regressions at touched ffmpeg call sites** (run fbe6815d36d6 B-1/B-2): rule — SEC-3 paired-plant tests stay green from the first increment editing `preview_ui.py` or `auto_beat.py`. Acceptance check: P2 and P3 re-run the five-site `-protocol_whitelist` tests and report the measured result.
- **Acceptance criteria without test evidence** (run e3e23116f488): rule — every new AC has at least one automated test in the owning test file before the increment is done. Acceptance check: AC-28..AC-33 each map to a named test in P2/P3/P4.

## Consultations summary (roles) — plan-review checks

Plan-review consulted the **Project Lead (team_lead)** in read-only mode (subagent `team_lead_review`, verdict **APPROVE WITH RESERVATIONS**); every reconnaissance claim was re-verified against the code with file:line evidence, the decisions file reconciles 1:1 with the plan's Decisions, and the R-OG-81.2 declaration was found compliant. Earlier recorded specialist input is reused, not re-run:

- **analyst**: backlog US-1..US-6 (MoSCoW), Gherkin ACs, 9 open questions; confirmed current direction is AFTER and the D4 contract needs no shape change.
- **spec_specialist**: v1.4.0 delta framing over `docs/spec-v1.3.0.md`; flagged the D-ID anchoring discrepancy (cite by heading).
- **ux_analyst**: IN SCOPE — confirmed at plan-review: the preview panel is a tkinter UI the operator directly manipulates, so the flow role is mandatory (AGENTS.md planning rule). Contribution: counted current resize flow (1 click / 7 tab stops / 0 decisions), friction log FX-1..FX-5, per-card Avant/Après selector proposal (9 stops/card), flow contract issued.
- **ui_designer**: IN SCOPE — confirmed at plan-review for the same reason; consulted after the ux_analyst, consuming its flow contract. Contribution: two `ttk.Button`s after `+`, labels `Avant`/`Après` with active `✓ Avant`/`✓ Après` text marker (D16/WCAG 1.4.1), `(début)` marker, tooltips, 9-stop tab order, copy deck; verdict: flow contract holds.
- **architect**: D4 contract sound for BEFORE; per-card direction state, direction-aware `max_duration`; reset semantics; ADR D18/D19/D20; all reversible.
- **developer**: feasibility confirmed, low risk; ~preview_ui.py bulk + ~10 lines in `pick_shot`; no change to `write_project`/`project_io`; risks (stale `source_max`, thumbnail staleness, D16 regression).
- **tester**: per-file test plan (+9–11 preview, +4–6 auto_beat, +1–2 project_io), UI census with paired plant, headless limits (real rendering Not Tested), command `python -m pytest tests/ -q`.
- **documentalist**: docs deliverables, single-writer ownership, decisions register; no secrets/PII.
- **itso**: APPROVE WITH RESERVATIONS — no new argv/`-i`, list-argv only, `-ss` bounded ≥ 0, SEC-1..7 unchanged; R-1 clamp start ≥ 0 in preview, R-2 random-module-only draws, R-3 vuln-feed re-run at prod gate.
- **team_lead** (plan-review, this step): APPROVE WITH RESERVATIONS; resolved all 10 open questions under dev rule 10 (decisions file); two cosmetic citation imprecisions fixed in this revision (README §3.B → README ~:100; inherited F6/AC-15/AC-16 rows noted as inherited).
- **dba_dwh_specialist**: no impact — no database, warehouse or pipeline; the `.kdenlive` XML is the only persistence file and its format is unchanged.
- **operator_delegate**: no impact — not consulted; no operator decision required, all questions auto-resolved under dev rule 10.

## Decisions (material, auto-resolved under team_lead rule 10; binding answers in `docs/tasks/run-800f3a7f7020-decisions.md`)

1. « Plus long » = keep the cap `min(slot_max, source_max)`; longer excerpts come from the new BEFORE direction using headroom `start ≥ 0` (never crosses a kept slot).
2. Capture randomness = keep `random.choice` among action moments; the no-fit fallback becomes a `random.uniform` draw in the feasible slice window; all draws via `random` (seed-reproducible); fill mode `allow_fallback=False` untouched.
3. Direction UI = per-card Avant/Après two-button selector after `+`, default **Après**, `✓` text marker, `(début)` marker at `start == 0`, 9-stop tab order per card.
4. `−` always trims the end; direction applies to `+` only.
5. BEFORE clamps at `start == 0` (partial step absorbed into duration); `write_project`'s `max(0,…)` remains second line of defense (ITSO R-1).
6. Direction resets to Après (drawn start restored) on Garder-after-Exclure, Remplacer, Tout régénérer; resume opens Après; D4 3-tuple unchanged, no persisted direction.
7. Version target **v1.4.0** (provisional until the operator confirms).

**Required-role gaps:** none — every role the request touches was consulted; dba_dwh_specialist and operator_delegate recorded no-impact with reasons. Open reservations (owner, reopen condition): Q1 scope (analyst; reopen if operator wants crossing kept slots), Q2 distribution (analyst; reopen if operator wants fully uniform draws), Q9 no direction persistence (spec_specialist), Q10 version label provisional (team_lead), real-display rendering Not Tested headless (tester; reopen at a manual `--preview` session).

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
Owner: spec_specialist. Writes `docs/spec-v1.4.0.md` (delta over v1.3.0): D18 (per-card Avant/Après direction selector, default Après, ✓ text marker, `(début)` at start==0, 9-stop tab order), D19 (BEFORE rides the unchanged D4 3-tuple), D20 (pick_shot fallback becomes a random-module uniform draw, seed-reproducible, `allow_fallback=False` unchanged), F10, AC-28..AC-33, MD-19+ incl. target v1.4.0. All citations by heading (per the D-ID discrepancy), including the README « Aperçu des plans (`--preview`) » (~:100) and the inherited F6/AC-15/AC-16 rows. Acceptance: spec gate passes; AC numbering extends AC-27 without renumbering.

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

Read-only plan-review step: no project file was modified, created, deleted or committed in this step, so there is nothing to commit.

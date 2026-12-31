# Plan of run e3e23116f488

Written by the orchestration console from the `plan-review` step (passed), phase dev.

## Request

je voudrais ajouter un preview des scénes selectioné dans une interface que je te laisse choissir et pouvoir lancer selectionner la commande de l'interface aussi.

Commence par écrire les spec actuelle et ensuite fait les évoluée pour la version 1.1.0

## Plan

I've read the draft plan and the recorded decisions. Now I'll verify the plan's factual claims against the code and run the R-OG-81.2 validation, then consult the Project Lead.Code facts check out against the plan's Reconnaissance (choose_shots call at line 253, `random.choice` at 165, `"x"` mode at 338, `> 3.0` filter at 371, `main()` at 379-388). Now I'll validate R-OG-81.2 programmatically and check the delegation tooling.The section regex truncated IDs at dots. Re-checking with a corrected pattern:R-OG-81.2 passes on the draft (one block, valid JSON, keys correct, six id-headed sections 1:1, shared file named). Now I'll dispatch the Project Lead consultation as a subagent.The Project Lead returned READY with ok=true, R-OG-81.2 passing on every clause, and both UX/UI contributions matching scope. The working tree is clean (read-only step, nothing to commit — the plan and decisions are already recorded in commits cc720bf/9c26302). Here is the complete revised plan, which the console saves as the run's plan file.

# Plan — montage_beat v1.1.0: scene preview interface + CLI launch command (revised after plan-review, run e3e23116f488)

Project: `montage_beat`, branch `task/v1.1.0`. Phase: plan-review (read-only — no project file was created, modified, deleted or committed in this run; the console saves this message as the run's plan file).

## Request

Operator request (verbatim, French): « je voudrais ajouter un preview des scénes selectioné dans une interface que je te laisse choissir et pouvoir lancer selectionner la commande de l'interface aussi. Commence par écrire les spec actuelle et ensuite fait les évoluée pour la version 1.1.0 »

Increments delivered by this plan, one after another, none deferred or excluded: (1) current specs written first, (2) evolved v1.1.0 specs, (3) scene preview in a chosen interface, (4) launch command for that interface.

## Review outcome of this step

This run reused the recorded specialist input in `docs/tasks/run-e3e23116f488-decisions.md` and ran one fresh consultation: `team_lead` (role pair conveyed: agent claude, model sonnet) as a generic subagent given its role ID, scoped assignment, and the exact console paths `/mnt/c/DEV/AcpGenerator/AGENTS.md` and `/mnt/c/DEV/AcpGenerator/agents/team_lead.md` to read before acting. Those console paths were again unreadable (approval-callback denial, reproduced by the subagent this run), so role rules came from the run brief. The orchestration step also re-ran the R-OG-81.2 validation programmatically itself.

Checks performed and results:

| Check | Result |
|---|---|
| R-OG-81.2 task declaration | **PASS all clauses**, confirmed twice this run (orchestration step + team_lead subagent): exactly one fenced `acp-tasks` block; valid JSON; `id`/`depends_on`/`files` on all six tasks, no `owns`; all deps resolve; six id-headed prose sections 1:1 with the tasks; "Shared files that force serial work" names `auto_beat.py`; reject condition not triggered |
| team_lead readiness verdict (this run) | **ok=true, READY, zero remaining blocking items**; D1 reconciled to tkinter; ux_analyst and ui_designer contributions MATCH the task scope; all Reconnaissance line refs re-verified exact; findings F-1 (residual transcript in the old on-disk draft, stripped in this message), F-2 (console role files unreadable, environmental), F-3 (historical "injective" wording in one decisions entry — record imprecision; the plan's total-surjective mapping is correct) dispositioned |
| UX Analyst contribution vs task scope | **MATCH** — preview of the `choose_shots` result (F1–F4), `-p/--preview` launch command, specs-first ordering, evolved v1.1.0 specs cover all four request elements; advisories dispositioned by D2/D3/AC-S3 |
| UI Designer contribution vs task scope | **MATCH** — wireframe, labels, thumbnails, AC-1..AC-10, E1–E7/exit codes in scope and consistent with D1/D2/D5/D7 and the code; `len(shots)==len(cuts)-1` holds exactly |
| Factual claims vs code | Re-verified this run against `auto_beat.py` (391 lines) and `README.md` (118 lines, French): `def choose_shots` (line 140/141), `random.choice` (165), `choose_shots` call inside `write_project` (253), shots build with `len(shots)==len(cuts)-1` (250-259), `kdenlive:docproperties.version = "1.1"` (326 — document format version, unrelated to software v1.1.0), `open(..., "x")` (338), `duration > 3.0` catalog filter (371), `main()` argparse (379-388) — all exact |
| Lessons section | Present: four applicable error classes, each with rule + acceptance check (AC-T2, AC-T1, AC-S1/S2/S3) |
| Read-only conformance | team_lead report confirms no file created, modified, deleted or committed; working tree clean |

## Reconnaissance

Spec clauses and sources (no later step should re-explore):

- `README.md` (French, de-facto user spec): §1 Kdenlive install on Windows 11, §2 GPU/AI config, §3 « Préparation & Utilisation de `auto_beat.py` » (parameter table `-d/--dir`, `-m/--music`, `-o/--output`, defaults, versioned outputs `montage_ski_beat_vXX.kdenlive`, relative `-o` anchored at `--dir`, never overwrite), §4 import/render in Kdenlive, warning never to export MP4s into the rush folder.
- `auto_beat.py` (391 lines) — functions the request touches: `main()` (argparse `-d/-m/-o`, lines 379-388), `generate_kdenlive()` (glob top-level `*.MP4`/`*.mp4`, sort via `chronological_key`/`creation_date`/`gopro_sort_key`, `analyze_beats`, ThreadPoolExecutor `find_action_moments`/`read_keyframes`, catalog = videos > 3 s at line 371), `choose_transitions`, `choose_shots` (def ~line 140, unseeded `random.choice` at line 165, called **inside** `write_project` at line 253), `output_path_for`/`next_output_path` (versioning, never overwrite, `open(..., "x")` at line 338), `write_project` (MLT/Kdenlive XML, `kdenlive:docproperties.version = "1.1"` at line 326).
- `retag_date.py` (175 lines) — untouched by this feature; its preview-by-default/`--apply` pattern is the house UX precedent.
- `requirements.txt` (fully pinned; no GUI or test framework). `.gitignore` ignores `__pycache__/`, `.venv/`, `*.mp3`, `.idea/`, `*.iml`.
- Facts later steps need: no `docs/` spec files yet (only `docs/plans/`, `docs/tasks/`), no `tests/`, no `AGENTS.md` in the worktree, no `CHANGELOG.md`, no software version string anywhere in the worktree; `FFMPEG`/`LUMAS` resolved via `shutil.which` with Kdenlive-bundle fallback; selected scenes exist only as an in-memory list inside `write_project` (lines 250-260); `len(shots) == len(cuts)-1` holds exactly; subprocess calls are already list-form without a shell; the console files `/mnt/c/DEV/AcpGenerator/AGENTS.md` and `/mnt/c/DEV/AcpGenerator/agents/*.md` are unreadable in every sandbox (approval-callback denial).

## Lessons from earlier reviews

Classes of error from earlier refused runs that apply here, with the rule and the acceptance check that prevents them from the first increment:

1. **Implemented but never wired to an operator-visible surface** (R-OG-70 `explain_difference` implemented and unit-tested but never called). Rule: every feature must be reachable end-to-end from the CLI/UI. Check: AC-T2 — `python auto_beat.py --preview …` must be exercised as a subprocess driving a real generation; internals-only tests are not sufficient.
2. **Records claiming tests that were not run / figures not reproducible** (contradictory VERIFY notes vs release notes). Rule: every test count and figure must be regenerated by actually running the suite, recorded with the exact command. Check: AC-T1 — test counts in docs come from a pasted run output, not typed.
3. **Carrier/doc sentences diverging from the tree** (wrong counts, stale line refs, census rows). Rule: every number and claim in the specs and README must be cross-checked against the code constants. Check: AC-S1/AC-S2/AC-S3 — spec CLI tables diffed against `--help`; spec parameters diffed against the `CONFIGURATION` block; spec contract sections grepped for verbatim F1–F4/E1–E7/AC-mapping content.
4. **Missing served-surface tests** (R-OG-82.x). Rule: tests must cover the served surface (subprocess CLI invocation, `--help`), not only internals. Check: AC-T2 — CLI tests run `auto_beat.py` as a subprocess.

## Scope

In scope: (1) `docs/spec-v1.0.0-current.md` — current specs written first; (2) `docs/spec-v1.1.0.md` — evolved specs; (3) refactor of `auto_beat.py` (hoist shot planning out of `write_project`, add `--seed`, add `-p/--preview`); (4) new `preview_ui.py` tkinter window showing the selected scenes with thumbnails and Garder/Exclure/Remplacer/Confirmer/Annuler; (5) pytest suite for pure functions + CLI surface; (6) README section + CHANGELOG. Out of scope: changes to beat/transition algorithms, `retag_date.py`, the MLT/Kdenlive document format, new third-party runtime dependencies, remote/multi-user access, selection persistence sidecar JSON (deferred), in-UI playback-command selection (`--player`).

## Decisions (material)

- **D1 — Interface: tkinter (stdlib) window**, per the operator's delegation; **endorsed by team_lead** over the rendered-video alternative (« interface » + « lancer la commande » rules out a rendered file; stdlib tkinter adds zero deps). Alternatives rejected for v1.1.0: local web UI, rendered preview MP4/contact sheet, Kdenlive-as-preview.
- **D2 — CLI launch command: `-p` / `--preview` flag** on the existing `auto_beat.py` argparse, composable with `-d/-m/-o`; no subcommand (backward compatible; headless default unchanged). Prudent reversible reading of « lancer/sélectionner la commande de l'interface »; the in-UI `--player` reading is out of v1.1.0 and logged as operator ratification item 2.
- **D3 — Determinism: optional `--seed N`** passed to `random` before `choose_shots`; default `None` preserves v1.0 random behavior; the seed used is echoed in the run log so preview and written project match.
- **D4 — Docs**: `docs/spec-v1.0.0-current.md` then `docs/spec-v1.1.0.md`, in French (README language; CLI help stays English), plus `CHANGELOG.md` anchoring « v1.0.0 = current HEAD » so the Kdenlive document format « 1.1 » is never confused with software v1.1.0. Output-file `_vNN` numbering stays independent of software version.
- **D5 — Non-destructive preview**: nothing written before Confirmer; thumbnails go to `tempfile.mkdtemp` (never the rush folder); project write keeps `"x"` mode and `_vNN` versioning.
- **D6 — Tests**: pytest only as a dev dependency in a new `requirements-dev.txt`; `requirements.txt` unchanged.
- **D7 — Exit codes** for the preview path: 0 success/cancel, 1 hard analysis failure (empty catalog / zero cuts), 2 soft input errors (missing folder/music/videos/ffmpeg, argparse), 3 no display/tkinter. Headless path exit behavior unchanged.

## Task order, ownership and the acp-tasks block

```acp-tasks
{
  "tasks": [
    {
      "id": "P1-spec-current",
      "depends_on": [],
      "files": ["docs/spec-v1.0.0-current.md"]
    },
    {
      "id": "P2-spec-v1.1.0",
      "depends_on": ["P1-spec-current"],
      "files": ["docs/spec-v1.1.0.md"]
    },
    {
      "id": "P3-core-refactor",
      "depends_on": ["P2-spec-v1.1.0"],
      "files": ["auto_beat.py"]
    },
    {
      "id": "P4-preview-ui",
      "depends_on": ["P3-core-refactor"],
      "files": ["preview_ui.py", "auto_beat.py"]
    },
    {
      "id": "P5-tests",
      "depends_on": ["P4-preview-ui"],
      "files": ["tests/test_auto_beat.py", "tests/test_preview_ui.py", "requirements-dev.txt"]
    },
    {
      "id": "P6-docs-readme",
      "depends_on": ["P2-spec-v1.1.0", "P4-preview-ui"],
      "files": ["README.md", "CHANGELOG.md"]
    }
  ]
}
```

### P1-spec-current — Write the current (v1.0.0) specs
Owner: spec_specialist + documentalist. Write `docs/spec-v1.0.0-current.md` describing only today's observable behavior: CLI tables of both scripts, pipeline parameters (4 beats/shot, ≥0.8 s, 33/66 percentiles, ×1.25 rise, 12/18/36 frames, >3 s catalog filter, top-50% action moments), ordering rule, output format and versioning, retag semantics, exit behavior, non-determinism note. Zero feature content. Acceptance: AC-S1 — every flag/default matches `--help` exactly; every parameter matches the `CONFIGURATION` block; grep for « preview » returns nothing.

### P2-spec-v1.1.0 — Write the evolved v1.1.0 specs
Owner: spec_specialist + architect + ux_analyst/ui_designer (flow contract). Depends on P1 so the diff is reviewable. Documents D1–D7, the preview flow F1–F4, error states E1–E7, and the acceptance mapping. Must contain verbatim, not by reference: the F1–F4 flow enumeration (each with trigger, preconditions, system actions, resulting state, reachable surface), the E1–E7 error-state enumeration with exact message text and exit code per D7, and a complete 10-row mapping table AC-1..AC-10 → AC-P1..P5, a total function surjective onto AC-P1..P5 (a strict injection is arithmetically impossible with 10 sources and 5 targets). Acceptance: AC-S2 — `git diff docs/spec-v1.0.0-current.md docs/spec-v1.1.0.md` shows changes only in the preview/CLI sections; every new command copy-pastes. AC-S3 — the file itself contains the literal strings F1–F4, E1–E7, AC-1..AC-10 and the 10-row mapping table; P2 fails AC-S3 if any of these is present only by reference, hyperlink, quote of, or incorporation of another document.

### P3-core-refactor — Refactor auto_beat.py (analysis/plan/write split, --seed, --preview wiring)
Owner: developer + architect. Hoist shot planning into `compute_shots(catalog, durations)` (body of today's `choose_shots`); `write_project(..., shots=None)` keeps the old call signature working; add `--seed` (echoed in log) and `-p/--preview`; lazy `import preview_ui` only in the preview branch; `analyze_beats` optionally returns `beat_times` for the timeline grid (backward-compatible). Headless path byte-equivalent behavior. Acceptance: AC-R1 — `python auto_beat.py -d X -m Y` on a fixture produces the same `.kdenlive` structure as v1.0; `--help` lists the new flags; `import auto_beat` never imports tkinter.

### P4-preview-ui — Build preview_ui.py (tkinter preview window)
Owner: developer + ui_designer (design from the consumed UX flow contract). Depends on P3 (needs `compute_shots` and the CLI wiring; also owns the call-site edit in `auto_beat.py` — see shared files). Window per the ui_designer wireframe: title `Aperçu des plans — {music} — {N} plans sur {M} rushs`, timeline Canvas with beat grid/cut markers/numbered segments, scrollable shot cards (thumbnail via ffmpeg single-frame PNG 160×90 into a temp dir, source name, in/out mm:ss.s, position, duration in beats), per-shot Garder/Exclure/Remplacer (same-slice re-roll honoring `--seed`), global Tout régénérer/Confirmer/Annuler, French labels, keyboard order and non-color-only status, E1–E7 states and exit codes. Confirmer calls `write_project` with the edited shots; Annuler writes nothing. Acceptance: AC-P1..P5 — window lists exactly `len(cuts)-1` shots; Exclure+Confirmer yields N−1 clips in the XML; Annuler creates no file; E7 headless gives console message + exit 3; thumbnail failure shows placeholder, never crashes. Each AC-P1..P5 cites the AC-x ids it executes via the P2 mapping table.

### P5-tests — pytest suite
Owner: tester. Depends on P4. Pure-function unit tests (sort keys, `output_path_for`/`next_output_path`, `compute_shots` with fixed seed, XML structure of `write_project`) with synthetic catalogs — no ffmpeg/GPU/librosa in unit tests; CLI subprocess tests for `--help`, versioning `_v01/_v02`, never-overwrite, preview error paths (incl. E7 exit 3 without a display); logic-layer tests for `preview_ui` without opening a display. Acceptance: AC-T1 — counts in docs come from a pasted run output; AC-T2 — served-surface CLI tests exist (`auto_beat.py` run as a subprocess, incl. `--preview` end-to-end); AC-T3 — suite passes with `CUDA_VISIBLE_DEVICES=""`.

### P6-docs-readme — README + CHANGELOG
Owner: documentalist + ux_analyst. Depends on P2 and P4. Add the `--preview`/`--seed` rows to the README parameter table and a short « Aperçu des plans (`--preview`) » section in French; create `CHANGELOG.md` with the `1.0.0` baseline anchor and a `1.1.0` entry; link the two spec files. Acceptance: AC-D1 — README commands match `--help`; links resolve; no other file touched.

## Shared files that force serial work

- `auto_beat.py` — declared in the `files` of both **P3-core-refactor** (pipeline split, `--seed`, `--preview` flag, lazy import) and **P4-preview-ui** (the import call site and preview invocation in `generate_kdenlive`/`main`). Because both tasks edit this one file, P4 must run after P3 (enforced by `depends_on`); they cannot run in parallel.

All other tasks own disjoint files and may run in parallel once their dependencies are met.

## Acceptance checks (summary, concrete)

- AC-S1/AC-S2/AC-S3 (P1/P2): spec tables vs `--help` output; spec parameters vs `CONFIGURATION` constants; v1.0.0→v1.1.0 diff confined to preview sections; verbatim F1–F4/E1–E7/AC-mapping content grepped in `docs/spec-v1.1.0.md` itself.
- AC-R1 (P3): headless run regression — same XML structure, `_v01`/`_v02` versioning, never-overwrite `"x"`, `retag_date.py` untouched, `requirements.txt` unchanged.
- AC-P1..P5 (P4): shot count = `len(cuts)-1`; preview matches written project under `--seed`; Exclure/Annuler semantics; E1–E7 exit codes 2/1/3; no file written before Confirmer; thumbnails only in temp dir, rush folder untouched; each AC-P cites its mapped AC-x.
- AC-T1..T3 (P5): counts regenerated from a real run; CLI subprocess tests present; CPU-only pass.
- AC-D1 (P6): README matches `--help`, links resolve.

## Role inputs (recorded consultations and this review)

- **team_lead** (agent claude, model sonnet — consulted this run as a generic subagent + recorded consolidations): **READY, ok=true, zero remaining blocking items**; R-OG-81.2 PASS on every clause; endorses D1 tkinter over rendered video; ux_analyst/ui_designer MATCH; six operator ratification items; findings F-1/F-2/F-3 dispositioned; confirmed read-only (no file changed).
- **ux_analyst** (agent claude, model sonnet — recorded): contribution **MATCHES the task scope** — F1–F4 preview of the `choose_shots` result, `-p/--preview` launch, E1–E7, selection actions, French labels, read-only-until-Confirmer, specs-first ordering cover all four request elements; advisories dispositioned by D2/D3/AC-S3.
- **ui_designer** (agent claude, model sonnet — recorded): contribution **MATCHES the task scope and the code** — wireframe, timeline Canvas, 160×90 thumbnails, Garder/Exclure/Remplacer + global actions, AC-1..AC-10, E1–E7/exit codes consistent with D1/D2/D5/D7; `len(shots)==len(cuts)-1` and all cited line refs verified exact.
- **spec_specialist** (agent claude, model sonnet — recorded): task block passes R-OG-81.2 on every clause; P2 verbatim contract and AC-S3 anti-reference wording implementation-precise; specs-first ordering matches the request.
- **analyst, architect, developer, tester, documentalist** (recorded plan-step input, reused): FR/NFR sets, module layout, per-function feasibility, test strategy, doc structure and version anchoring — all consistent; no contradiction found.
- **dba_dwh_specialist** (agent vibe, model mistral-large-4-0): **no impact** — no database, no data warehouse, no pipeline; only local files (versioned `.kdenlive` projects, pre-existing `retag_backup.json`); sidecar JSON deferred (D5). Recorded without a subagent per the dev-phase rule; endorsed by team_lead.
- **itso** (agent claude, model sonnet): **no impact** — single-user local Windows tool, no network listener (tkinter is in-process), no secrets, no new third-party service; new subprocess calls use list-form args without a shell; thumbnail temp dir stays outside the rush folder (D5/AC-P5). Recorded without a subagent per the dev-phase rule; endorsed by team_lead.
- **Unavailability**: `/mnt/c/DEV/AcpGenerator/AGENTS.md` and all `agents/*.md` unreadable in every sandbox (approval-callback denial) for every role in every wave; role rules taken from the run brief. Read-only step, so nothing is owed to git.

## Material decisions, gaps, and what the operator must decide or authorize

Material decisions: D1 tkinter interface (team_lead-endorsed), D2 `--preview` flag, D3 optional `--seed` (default `None`), D4 French spec docs + CHANGELOG anchoring, D5 read-only preview with temp-dir thumbnails, D6 pytest dev-only, D7 preview exit codes. No material decision or required-role gap remains unresolved for the plan itself (phase dev: open decisions and advisories do not block).

The operator needs to ratify or authorize:

1. **D1**: tkinter as the preview interface (delegated choice; reversible only before P4 starts).
2. **D2 reading**: « lancer/sélectionner la commande de l'interface » = the `-p/--preview` CLI launch flag; in-UI playback-command selection (`--player`) stays out of v1.1.0.
3. **Scope exclusions**: no sidecar JSON, no algorithm changes, `retag_date.py`/document format untouched, no new runtime dependencies.
4. **D4**: French for spec docs and the README section; English CLI help.
5. **D3**: `--seed` optional, default `None` (v1.0 random behavior preserved).
6. **AC-S3 archival choice**: archive the wave-1 role reports under `docs/tasks/`, or accept `docs/spec-v1.1.0.md` as the canonical contract.

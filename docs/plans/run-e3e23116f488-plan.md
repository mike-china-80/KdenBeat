# Plan of run e3e23116f488

Written by the orchestration console from the `plan-review` step (passed), phase dev.

## Request

je voudrais ajouter un preview des scénes selectioné dans une interface que je te laisse choissir et pouvoir lancer selectionner la commande de l'interface aussi.

Commence par écrire les spec actuelle et ensuite fait les évoluée pour la version 1.1.0

## Plan

# Plan — montage_beat v1.1.0: scene preview interface and launch command (revised after plan-review, run e3e23116f488)

Branch `task/v1.1.0`, phase dev. This step is read-only. I created, changed and committed no project file; the working tree is clean. The console saves this message as the run's plan file.

## Request

The operator's request, verbatim and in French: « je voudrais ajouter un preview des scénes selectioné dans une interface que je te laisse choissir et pouvoir lancer selectionner la commande de l'interface aussi. Commence par écrire les spec actuelle et ensuite fait les évoluée pour la version 1.1.0 »

The plan delivers four increments, one after another, with none deferred or excluded:
1. Write the current specs first.
2. Write the evolved v1.1.0 specs.
3. Add the scene preview in a chosen interface.
4. Add the launch command for that interface.

## Review outcome of this step

I did not rebuild the draft. I made two corrections:
- I stripped the stale transcript that sat under the old `## Plan` heading in the on-disk draft. This was finding F-1 in earlier reviews.
- I re-checked the code references against `auto_beat.py` in this worktree.

The recorded specialist input in `docs/tasks/run-e3e23116f488-decisions.md` agrees across all earlier waves. I reused it and spawned no new subagent. Under the dev-phase rule I consulted no further roles, and I asked no operator questions.

| Check | Result |
|---|---|
| R-OG-81.2 task declaration | PASS. The plan has exactly one fenced `acp-tasks` block with valid JSON. `id`, `depends_on` and `files` are present on all six tasks. Every dependency resolves. Six id-headed prose sections each map to one task. The section "Shared files that force serial work" names `auto_beat.py`. |
| UX Analyst vs task scope | MATCH. The F1–F4 preview flow, the `-p/--preview` launch command, the E1–E7 error states and the specs-first order cover all four request elements. Its advisories are dispositioned by D2, D3 and AC-S3. |
| UI Designer vs task scope and code | MATCH. The wireframe, timeline, 160×90 thumbnails and Garder/Exclure/Remplacer actions fit D1, D2, D5 and D7. `len(shots)==len(cuts)-1` holds. |
| Code references re-verified this step | `choose_shots` def at line 141. `random.choice` at 165. The `choose_shots` call at 253, inside `write_project` (def at 197). `open(output_path, "x")` at 338. The `duration > 3.0` filter at 371. `main()` at 379. All are exact. |
| Disagreements | None remain. D1 is reconciled to tkinter, which team_lead endorsed over the rendered-video alternative. |
| Lessons section | Present. See below. |
| Role-file access | `/mnt/c/DEV/AcpGenerator/AGENTS.md` and `agents/*.md` were unreadable in earlier waves because the approval callback denied access. Role rules come from the run brief (reservation RS-1). |
| Models | Role pairs follow the run brief: claude/sonnet for analyst, architect, documentalist, itso, spec_specialist, team_lead, ui_designer and ux_analyst. vibe/mistral-large-4-0 for dba_dwh_specialist, developer, operator_delegate and tester. The console spawns one agent per attempt, so the pair is conveyed, not enforced. |

## Reconnaissance

Spec clauses and sources:
- **`README.md`** (French, 118 lines) is the de-facto user spec.
  - §1: Kdenlive install on Windows 11.
  - §2: GPU/AI configuration.
  - §3: "Préparation & Utilisation de `auto_beat.py`". It has the parameter table `-d/--dir`, `-m/--music`, `-o/--output`, the defaults, versioned outputs `montage_ski_beat_vXX.kdenlive`, relative `-o` anchored at `--dir`, and never-overwrite.
  - §4: import and render in Kdenlive, with a warning never to export MP4s into the rush folder.
- **`auto_beat.py`** (391 lines). The functions the request touches:
  - `main()` (line 379): argparse with `-d/-m/-o`.
  - `generate_kdenlive()`:
    - globs top-level `*.MP4` and `*.mp4`;
    - sorts with `chronological_key`, `creation_date` and `gopro_sort_key`;
    - runs `analyze_beats`;
    - runs `find_action_moments` and `read_keyframes` in a ThreadPoolExecutor;
    - keeps only videos longer than 3 s in the catalog (line 371).
  - `choose_transitions`.
  - `choose_shots(catalog, shot_durations)` (line 141). It calls unseeded `random.choice` at line 165 and is called at line 253 inside `write_project`.
  - `output_path_for` and `next_output_path`: versioning and never-overwrite.
  - `write_project` (line 197): writes the MLT/Kdenlive XML. `open(..., "x")` is at line 338, and `kdenlive:docproperties.version = "1.1"` is near line 326.
- **`retag_date.py`** (175 lines) is untouched by this feature. Its preview-by-default and `--apply` pattern is the house UX precedent.
- **`requirements.txt`** is fully pinned and has no GUI or test framework. `.gitignore` ignores `__pycache__/`, `.venv/`, `*.mp3`, `.idea/` and `*.iml`.
- **Facts later steps need:**
  - There are no spec files, no `tests/`, no `CHANGELOG.md`, no `AGENTS.md` in the worktree and no software version string.
  - `docs/` holds only `plans/` and `tasks/`.
  - `FFMPEG` and `LUMAS` resolve through `shutil.which` with a Kdenlive-bundle fallback.
  - The selected scenes exist only as an in-memory list inside `write_project` (lines 250–260).
  - `len(shots) == len(cuts)-1` holds exactly.
  - Subprocess calls are already list-form, without a shell.
  - The Kdenlive document format "1.1" is not the software version.

## Lessons from earlier reviews

Four classes of error from earlier refused runs apply here. Each has a rule and an acceptance check that prevents it from the first increment.

1. **Implemented but never wired to an operator-visible surface** (R-OG-70: `explain_difference` was unit-tested but never called).
   - Rule: every feature must be reachable end to end from the CLI or UI.
   - Check AC-T2: `python auto_beat.py --preview …` is exercised as a subprocess driving a real generation. Internals-only tests are not enough.
2. **Records claiming tests that were not run, or figures that do not reproduce** (contradictory VERIFY and release notes; a wrong recorded cause of test failures; counts typed instead of measured).
   - Rule: regenerate every test count and figure by actually running the suite, and record the exact command. Never type a figure by hand.
   - Check AC-T1: test counts in docs come from pasted run output. A test run in a hermetic environment must not hide installed packages, and the cause of any failure is verified before it is recorded.
3. **Carrier or doc sentences diverging from the tree** (wrong counts, stale line references, claims the tree contradicts).
   - Rule: cross-check every number and claim in the specs and README against the code constants. Specs pin behavior, not line numbers.
   - Check AC-S1, AC-S2 and AC-S3: spec CLI tables are diffed against `--help`. Spec parameters are diffed against the `CONFIGURATION` block. The spec file itself is grepped for the verbatim F1–F4, E1–E7 and mapping content.
4. **Missing served-surface tests** (R-OG-82.x).
   - Rule: tests cover the served surface (subprocess CLI invocation and `--help`), not only internals.
   - Check AC-T2: CLI tests run `auto_beat.py` as a subprocess.
5. **Private data in plan and record files** (a user name appeared in an earlier plan file).
   - Rule: no user name, email or absolute personal path in specs, README, CHANGELOG or notes.
   - Check AC-D1: grep the delivered docs for the account name and email.

## Scope

In scope:
1. `docs/spec-v1.0.0-current.md`, the current specs, written first.
2. `docs/spec-v1.1.0.md`, the evolved specs.
3. A refactor of `auto_beat.py`: hoist shot planning out of `write_project`, add `--seed`, add `-p/--preview`.
4. A new `preview_ui.py`: a tkinter window showing the selected scenes with thumbnails and Garder, Exclure, Remplacer, Confirmer and Annuler.
5. A pytest suite for pure functions and the CLI surface.
6. A README section and `CHANGELOG.md`.

Out of scope:
- Changes to the beat and transition algorithms.
- `retag_date.py`.
- The MLT/Kdenlive document format.
- New third-party runtime dependencies.
- Remote or multi-user access.
- A selection-persistence sidecar JSON (deferred).
- In-UI playback-command selection (`--player`).

## Decisions (material)

- **D1: Interface is a tkinter (stdlib) window.**
  - The operator delegated the choice. team_lead endorsed it over the rendered-video alternative.
  - "Interface" plus "launch the command" rules out a rendered file, and stdlib tkinter adds no dependency.
  - Rejected for v1.1.0: a local web UI, a rendered MP4 or contact sheet, and Kdenlive as the preview.
- **D2: The launch command is the `-p`/`--preview` flag** on the existing `auto_beat.py` argparse, composable with `-d/-m/-o`.
  - There is no subcommand, so it is backward compatible and the headless default is unchanged.
  - This is the prudent, reversible reading of "lancer/sélectionner la commande de l'interface". The in-UI `--player` reading is out of v1.1.0.
- **D3: `--seed N` is optional.**
  - It seeds `random` before shot planning. The default `None` keeps v1.0 random behavior.
  - The seed used is echoed in the run log so the preview and the written project match.
- **D4: Docs.**
  - `docs/spec-v1.0.0-current.md` comes first, then `docs/spec-v1.1.0.md`, both in French like the README. CLI help stays in English.
  - `CHANGELOG.md` anchors "v1.0.0 = current HEAD", so the Kdenlive document format "1.1" is never confused with software v1.1.0.
  - Output `_vNN` numbering stays independent of the software version.
- **D5: The preview is non-destructive.**
  - Nothing is written before Confirmer.
  - Thumbnails go to `tempfile.mkdtemp`, never to the rush folder.
  - The project write keeps `"x"` mode and `_vNN` versioning.
- **D6: Tests.** pytest is a dev dependency only, in a new `requirements-dev.txt`. `requirements.txt` is unchanged.
- **D7: Exit codes on the preview path.**

  | Code | Meaning |
  |---|---|
  | 0 | Success or cancel |
  | 1 | Hard analysis failure (empty catalog or zero cuts) |
  | 2 | Soft input errors (missing folder, music, videos or ffmpeg; argparse) |
  | 3 | No display or no tkinter |

  Exit behavior on the headless path is unchanged.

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
Owner: spec_specialist and documentalist.
- Write `docs/spec-v1.0.0-current.md`, describing only today's observable behavior. Include no feature content.
- Cover the CLI tables of both scripts.
- Cover the pipeline parameters:
  - 4 beats per shot, with a minimum of 0.8 s;
  - 33/66 percentiles;
  - ×1.25 rise;
  - 12/18/36 frames;
  - the >3 s catalog filter;
  - the top-50% action moments.
- Cover the ordering rule, output format and versioning, retag semantics, exit behavior, and a note that the output is non-deterministic.
- Acceptance AC-S1:
  - Every flag and default matches `--help` exactly.
  - Every parameter matches the `CONFIGURATION` block.
  - A grep for "preview" returns nothing.

### P2-spec-v1.1.0 — Write the evolved v1.1.0 specs
Owner: spec_specialist, architect, and ux_analyst/ui_designer for the flow contract. It depends on P1 so the diff is reviewable.
- Document D1–D7, the preview flow F1–F4, the error states E1–E7 and the acceptance mapping.
- The file itself must contain, verbatim and not by reference:
  - F1–F4, each with trigger, preconditions, system actions, resulting state and reachable surface.
  - E1–E7 with the exact message text and the exit code per D7.
  - A complete 10-row table mapping AC-1..AC-10 to AC-P1..AC-P5. The mapping is a total function and is surjective onto AC-P1..P5. A strict injection is impossible with 10 sources and 5 targets.
- Acceptance AC-S2: `git diff docs/spec-v1.0.0-current.md docs/spec-v1.1.0.md` shows changes only in the preview and CLI sections. Every new command copy-pastes.
- Acceptance AC-S3: the file contains the literal strings F1–F4, E1–E7 and AC-1..AC-10, plus the 10-row table. P2 fails if any of them is present only by reference, link, quote or incorporation of another document.

### P3-core-refactor — Refactor auto_beat.py (analysis/plan/write split, --seed, --preview wiring)
Owner: developer and architect.
- Hoist shot planning into `compute_shots(catalog, durations)`, which holds today's `choose_shots` body.
- Keep `write_project(..., shots=None)` working with the old call signature.
- Add `--seed`, echoed in the log, and `-p/--preview`.
- Import `preview_ui` lazily, only in the preview branch.
- Let `analyze_beats` optionally return `beat_times` for the timeline grid, backward-compatibly.
- Acceptance AC-R1:
  - `python auto_beat.py -d X -m Y` on a fixture produces the same `.kdenlive` structure as v1.0.
  - `--help` lists the new flags.
  - `import auto_beat` never imports tkinter.
  - `retag_date.py` and `requirements.txt` are unchanged.

### P4-preview-ui — Build preview_ui.py (tkinter preview window)
Owner: developer and ui_designer, working from the UX flow contract.
- It depends on P3, because it needs `compute_shots` and the CLI wiring. It also owns the call-site edit in `auto_beat.py`.
- Window title: `Aperçu des plans — {music} — {N} plans sur {M} rushs`.
- Timeline: a Canvas with the beat grid, cut markers and numbered segments.
- Shot list: scrollable cards. Each card has:
  - a 160×90 PNG thumbnail from a single ffmpeg frame, written to a temp dir;
  - the source name;
  - in/out times in mm:ss.s;
  - the position;
  - the duration in beats.
- Per-shot actions: Garder, Exclure and Remplacer. Remplacer re-rolls within the same slice and honors `--seed`.
- Global actions: Tout régénérer, Confirmer and Annuler.
- The UI uses French labels, a defined keyboard order, and status that does not rely on color alone.
- E1–E7 are handled with the D7 exit codes.
- Confirmer calls `write_project` with the edited shots. Annuler writes nothing.
- Acceptance AC-P1..P5:
  - The window lists exactly `len(cuts)-1` shots.
  - Exclure then Confirmer yields N−1 clips in the XML.
  - Annuler creates no file.
  - A headless run (E7) prints a console message and exits 3.
  - A thumbnail failure shows a placeholder and never crashes.
  - The rush folder is untouched.
  - Each AC-P cites the AC-x ids it executes, via the P2 mapping table.

### P5-tests — pytest suite
Owner: tester. It depends on P4.
- Unit tests for pure functions use synthetic catalogs and need no ffmpeg, GPU or librosa. They cover:
  - sort keys;
  - `output_path_for` and `next_output_path`;
  - `compute_shots` with a fixed seed;
  - the XML structure of `write_project`.
- CLI subprocess tests cover:
  - `--help`;
  - `_v01`/`_v02` versioning and never-overwrite;
  - preview error paths, including E7 with exit 3 when there is no display;
  - `--preview` end to end.
- Logic-layer tests for `preview_ui` run without opening a display.
- Acceptance:
  - AC-T1: counts in docs come from pasted run output.
  - AC-T2: served-surface CLI tests exist.
  - AC-T3: the suite passes with `CUDA_VISIBLE_DEVICES=""`.

### P6-docs-readme — README and CHANGELOG
Owner: documentalist and ux_analyst. It depends on P2 and P4.
- Add the `--preview` and `--seed` rows to the README parameter table.
- Add a short French section "Aperçu des plans (`--preview`)".
- Create `CHANGELOG.md` with the `1.0.0` baseline anchor and a `1.1.0` entry.
- Link the two spec files.
- Acceptance AC-D1:
  - README commands match `--help`.
  - Links resolve.
  - No other file is touched.
  - No personal name or email appears in the docs.

## Shared files that force serial work

`auto_beat.py` is declared in the `files` of both **P3-core-refactor** and **P4-preview-ui**.
- P3 does the pipeline split, `--seed`, the `--preview` flag and the lazy import.
- P4 does the import call site and the preview invocation in `generate_kdenlive` and `main`.

Both tasks edit this one file, so P4 must run after P3. `depends_on` enforces this, and they cannot run in parallel. All other tasks own disjoint files and may run in parallel once their dependencies are met.

## Acceptance checks (summary)

- **AC-S1/S2/S3 (P1, P2):** spec tables are compared with `--help`, and spec parameters with the `CONFIGURATION` constants. The v1.0.0→v1.1.0 diff stays confined to the preview sections. The F1–F4, E1–E7 and mapping content is present verbatim in `docs/spec-v1.1.0.md`.
- **AC-R1 (P3):** a headless run produces the same XML structure, `_v01`/`_v02` versioning and never-overwrite. `retag_date.py` and `requirements.txt` are unchanged.
- **AC-P1..P5 (P4):**
  - The shot count equals `len(cuts)-1`.
  - The preview matches the written project under `--seed`.
  - Exclure and Annuler behave as specified.
  - Exit codes 2, 1 and 3 appear on the E1–E7 paths.
  - No file is written before Confirmer.
  - Thumbnails live only in the temp dir.
- **AC-T1..T3 (P5):** counts are regenerated from a real run, CLI subprocess tests exist, and the CPU-only suite passes.
- **AC-D1 (P6):** the README matches `--help`, links resolve, and no personal data appears.

## Role contributions (this review)

- **team_lead** (claude/sonnet): consulted in earlier waves, and its recorded answers are reused. Verdict: READY, ok=true, zero blocking items. It endorses D1 tkinter. R-OG-81.2 passes on every clause. The UX and UI contributions match. Findings F-1 (residual transcript, now stripped), F-2 (console role files unreadable, environmental) and F-3 (historical "injective" wording in one decisions entry, a record imprecision only) are dispositioned.
- **ux_analyst** (claude/sonnet): the recorded contribution MATCHES the scope. It covers F1–F4, `-p/--preview`, `--seed`, E1–E7, the selection actions, French labels, read-only-until-Confirmer and specs-first order.
- **ui_designer** (claude/sonnet): the recorded contribution MATCHES the scope and the code. It covers the wireframe, timeline, thumbnails, AC-1..AC-10 and E1–E7/exit codes. The AC mapping and E-state enumeration it flagged are closed by P2 and AC-S3.
- **spec_specialist** (claude/sonnet): recorded. The task block passes R-OG-81.2, and the P2 verbatim contract is implementation-precise. Specs-first order matches the request.
- **analyst, architect, developer, tester, documentalist** (reused recorded input): the requirements sets, module layout, feasibility, test strategy and doc structure are consistent. No contradiction was found.
- **dba_dwh_specialist** (vibe/mistral-large-4-0): no impact. There is no database, warehouse or pipeline. Only local files are involved: versioned `.kdenlive` projects and the pre-existing `retag_backup.json`. A sidecar JSON is deferred under D5. Recorded without a subagent, as the dev phase allows.
- **itso** (claude/sonnet): no impact. This is a single-user local tool. tkinter is in-process, so there is no network listener. There are no secrets and no new third-party service. Subprocess calls use list-form arguments without a shell. The thumbnail temp dir is outside the rush folder (D5, AC-P5). Recorded without a subagent.
- **operator_delegate**: no impact. No operator-delegated decision remains open.

## Reservations (dev phase, non-blocking)

- **RS-1:** The console role files are unreadable in the sandbox. The owner is the console. Reopen the item if they become readable and contradict the plan.
- **RS-2:** The `--player` reading of "la commande de l'interface" is deferred. Reopen it if the operator wants in-UI player selection.

## For the operator to ratify or authorize

1. **D1:** tkinter as the preview interface (your delegated choice). It can be reversed only before P4 starts.
2. **D2:** "lancer/sélectionner la commande de l'interface" read as the `-p/--preview` CLI flag. In-UI playback-command selection (`--player`) stays out of v1.1.0.
3. **Scope exclusions:** no sidecar JSON, no algorithm changes, `retag_date.py` and the document format untouched, and no new runtime dependencies.
4. **D4:** French for the spec docs and the README section, English for the CLI help.
5. **D3:** `--seed` optional, with default `None` so v1.0 random behavior is preserved.
6. **AC-S3 archival choice:** archive the wave-1 role reports under `docs/tasks/`, or accept `docs/spec-v1.1.0.md` as the canonical contract.

No material decision or required-role gap remains unresolved. The draft plan is unchanged apart from the stripped transcript and this step's re-verification.

**Consulted** (recorded answers reused from `docs/tasks/run-e3e23116f488-decisions.md`; no new question asked this attempt):
- team_lead: is the plan READY? → Yes, ok=true, zero blocking items, D1 tkinter endorsed.
- ux_analyst: does the contribution match the scope? → MATCH.
- ui_designer: does the contribution match the scope and the code? → MATCH.
- spec_specialist: does the acp-tasks block pass R-OG-81.2? → PASS on every clause.

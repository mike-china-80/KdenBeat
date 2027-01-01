# Plan of run fbe6815d36d6

Written by the orchestration console from the `plan` step (passed), phase dev.

## Request

ajoutes la possibilité de repartir d'un projet + la possibilité dfe partir de py 

(.venv) PS C:\DEV\montage_beat> python auto_beat.py -h                                                                                               
usage: auto_beat.py [-h] [-d DIR] [-m MUSIC] [-o OUTPUT] [--seed SEED] [-p]

GoPro montage cut on the beat, for Kdenlive.

options:
  -h, --help           show this help message and exit
  -d, --dir DIR        folder containing the videos (default: C:\202612_ski)
  -m, --music MUSIC    MP3 name in that folder, or full path (default: Kaiser Chiefs - Na Na Na Na Naa (Official Video).mp3)
  -o, --output OUTPUT  project name or full path (default: numbered in the video folder)
  --seed SEED          random seed, to reproduce the shot selection
  -p, --preview        open the preview window to review the selected shots before writing the project
(.venv) PS C:\DEV\montage_beat> 

default on lance le gui qui permet tout choisir dossier, musique via browse ou pas 

reprendre 

random

preview default

## Plan

I'll start by reading the console AGENTS.md and the agent profiles, plus exploring the montage_beat project structure.The bash tool was denied; I'll use the file-read tools instead. Let me explore the project structure and read the agent profiles.Now let me read the project source files and remaining agent profiles.Now let me read the remaining agent profiles and the project's docs/tests.I have the full picture of the project. Now let me discover the subagent tooling before dispatching consultations.The generic spawn needs both `message` and `instructions`. Resending wave 1 with both fields.All wave-1 consultations are dispatched. Now I'll wait for their reports.All consultations are complete and the working tree is untouched (read-only plan mode — nothing to commit). Here is the proposed plan.

# Plan of run fbe6815d36d6 — montage_beat v1.1.1 → v1.2.0: resume from a project + default launcher GUI

Written by the orchestration console, plan step, read-only. No file was created, modified or committed; no test was run.

## Request (verbatim, operator, French)

> « ajoutes la possibilité de repartir d'un projet + la possibilité de partir de py »
> followed by the transcript of `python auto_beat.py -h` (`[-h] [-d DIR] [-m MUSIC] [-o OUTPUT] [--seed SEED] [-p]`) and the note: « default on lance le gui qui permet tout choisir dossier, musique via browse ou pas / reprendre / random / preview default »

## Scope

In scope: (1) « repartir d'un projet » — resume from an existing `.kdenlive` project; (2) « partir de py » — bare `python auto_beat.py` opens a launcher GUI (folder, music via browse or typed, reprendre, random/seed, preview default); (3) the CLI with explicit arguments stays byte-identical to v1.1.1. Out of scope (carried from spec v1.1.1 §4): beat/transition algorithm changes, `retag_date.py`, Kdenlive document format changes, any persistence file other than the `.kdenlive` project itself, new third-party runtime dependencies.

## Reconnaissance

- Governing specs (French, delta-style): `docs/spec-v1.1.1.md` over `docs/spec-v1.1.0.md` over `docs/spec-v1.0.0-current.md`. Clauses this request touches: §1 périmètre (Python ≥ 3.9); §2.1 CLI table (`-d/-m/-o/--seed/-p`, English help); §2.5 atomic write + `_vNN` never-overwrite; §2.6 exit codes (0 soft / 1 / 2 with `-p` / 3 no display / 130 Ctrl+C); §2.8 decisions D1–D10 (D4 language split UI-French/CLI-English, D5 nothing written before Confirmer, D9 ffplay argv with `-protocol_whitelist file,pipe`, D10 duration overrides); §2.9 flows F1–F6; §2.10 errors E1–E8; §2.11 AC-11..AC-16 (AC-13 pins the exact option set); §4 out of scope — « persistance de la sélection dans un fichier » (also spec-v1.1.0.md:126) is re-scoped in scope via the `.kdenlive` resume channel.
- Files/functions the request touches: `auto_beat.py` — `main()` :513–533 (argparse :515–524, positional `generate_kdenlive` call :526, 130 → flush + `os._exit` :527–532), `generate_kdenlive()` :429–511, `write_project()` :230–416 (shots contract: 2-tuple / 3-tuple `(idx, start, duration)` / `None` = excluded), `output_path_for()` :218–228, `next_output_path()` :212–216, `load_preview()` :418–427 (lazy tkinter), `analyze_beats()` :43, `compute_shots()` :183, `reroll_shot()` :198. `preview_ui.py` — `display_available()` :30, `show_preview()` :506, `PreviewWindow` :143, per-card 7 controls + tab order :219–240, action bar 3 buttons :248–253, non-blocking teardown `close()`. Tests: `tests/test_auto_beat.py` (main/exit-code contract :272–295; cv2/librosa/numpy stubbed), `tests/test_preview_ui.py` (mocked-tkinter `make_window` pattern).
- Facts later steps need: no resume/loading code exists anywhere in the repo; `import auto_beat` must never import tkinter; `--help` output and exit codes are pinned by tests; a `.kdenlive` is MLT XML written by `write_project` (chains with `resource` paths, `chain_music`, `playlist0` music, `playlist2/3` V1 entries + `blank`s, `mix` transitions); current version `v1.1.1`, branch `task/v1.1.3`; docs/README/CHANGELOG/specs in French, CLI help and console messages in English; test command `python -m pytest` from the project root.

## Lessons from earlier reviews

Classes of error from earlier runs that apply to this request, with the rule and the acceptance check that prevents them from the first increment:

1. **Read-only under plan mode** — rule: the plan step runs no tests and writes/commits nothing. Check: this plan claims no test result; `git status` clean at plan time.
2. **Usage/help text must match everywhere** — rule: the CLI surface is pinned by a census and doc tables are regenerated from the real `--help`. Check: subprocess `--help` census test; README §3 table and spec §2.1 regenerated from actual output.
3. **Missing test evidence for named ACs** (earlier review found `--help`, `--seed abc`, lazy-tkinter-import, preview-census untested) — rule: every acceptance criterion maps to an executed test with recorded output. Check: tester's AC→test mapping table plus measured counts (e.g. « N passed ») pasted into the task note.
4. **No real home/user paths in committed files** — rule: synthetic paths only (`C:\202612_ski`, `D:\ski_2027`). Check: pre-delivery grep for account/home/e-mail patterns in every committed doc.
5. **UI thread must never block; pool teardown with `cancel_futures` before temp-dir removal** — rule for the new launcher window. Check: launcher uses the `root.after` polling pattern; teardown test asserts `shutdown(wait=False, cancel_futures=True)` and temp cleanup on every exit path.
6. **Excluded shots must be exercised in project write/read paths** (earlier review missed XML N-1 clips for excluded shots) — rule: resume round-trip tests include `None` slots and duration overrides. Check: round-trip test `write_project` → parse → identical entries incl. blanks.
7. **Claims must be measured, not estimated** (a « suite red » note once contradicted a green 33/33 run) — rule: only real pytest output is cited. Check: test counts in notes come from pasted run output.
8. **Security reservations of the ffmpeg/PATH class** — rule: ITSO findings S-1..S-3 below are pinned as normative requirements before implementation. Check: rejection tests for DOCTYPE/ENTITY payloads, `scheme:`/traversal resource paths, and `-protocol_whitelist file,pipe` on every ffmpeg `-i`.

## Consultations and role summary

Wave 1 (parallel, read-only, one subagent per role, each reading `/mnt/c/DEV/AcpGenerator/AGENTS.md` + its own `/mnt/c/DEV/AcpGenerator/agents/<id>.md`): team_lead, analyst, architect, spec_specialist, developer, tester, itso, documentalist, ux_analyst, plus a lighter-model `explore` reconnaissance pass. Wave 2 (after the ux_analyst's flow contract): ui_designer.

- **team_lead**: adjudicated the ambiguous request under dev rule 10 (most prudent reversible readings, operator questions Q1–Q11 compiled); confirmed role routing.
- **analyst**: backlog L1 (fresh CLI preserved), L2 (resume from project), L3 (default GUI) with Given/When/Then ACs, edge cases EX-1..EX-14, open questions 1–12.
- **architect**: approved in principle, conditional on ADR-1 (GUI iff `len(sys.argv)==1`, headless fallback to CLI), ADR-4 (one shots contract — `compute_shots`, preview edits and resume all feed `write_project(..., shots=...)`), ADR-3/6 (read-only resume in a pure stdlib module, attribute-based parsing pinned to document version 1.1), unchanged `show_preview` contract; TD-1..TD-5 named with payback.
- **spec_specialist**: requires new `docs/spec-v1.2.0.md` (French delta over v1.1.1): D11–D13, F7, E9+, AC-17..AC-21, AC-P9..P11, explicit amendment of AC-13 and re-scoping of « persistance de la sélection ».
- **developer**: feasible; task split T1–T5 with disjoint files; risks (tkinter/display, Windows paths in XML, XML safety, resume semantics, exit codes); validation via `python -m pytest`.
- **tester**: full pyramid mapped to AC-C/G/U/R/S groups, GUI control census with paired plant, subprocess CLI tests with stubbed `PYTHONPATH`, fixtures (`tests/fixtures/*.kdenlive`, `tests/stubs/`), coverage ≥80% new code / 100% guardrails, regression locks listed; manual Windows preview steps handed to the operator.
- **itso**: 8 reservations (dev, non-blocking): S-1 Medium XXE/entity expansion on resume parse, S-2 Medium untrusted `resource` paths + ffmpeg `-i` without `-protocol_whitelist`, S-3 High path traversal on write via XML-derived names, S-4..S-6/S-8 Low (LUMAS isabs consistency, `os.startfile`/dialog hygiene, temp-dir orphan warning, decode cap), S-7 Informational (no secrets in logs). `requirements.txt` unchanged, so no external CVE audit this run; S-1..S-3 must be pinned as normative rules before implementation.
- **documentalist**: doc deliverables — `docs/spec-v1.2.0.md`, `docs/tasks/<id>.md` per task, `CHANGELOG.md` `[1.2.0]`, `README.md` usage section, `VERSION` bump; no `docs/releases/` in this repo's convention.
- **ux_analyst**: flow analysis with counts (current T1 ≈ 2 commands/~71 keystrokes/2 decisions; proposed ≤ 6 clicks/≤ 3 decisions), state inventory L0–L10, friction log FR-1..FR-8 (FR-1 S1: no-args run on a hardcoded folder exits 0 on failure), terminology map, AC-U1..AC-U9, and the flow contract consumed by the ui_designer.
- **ui_designer**: visual contract for the launcher « Lancer un montage » — mostly « no delta » vs `preview_ui.py` (ttk default theme, groove cards, authored 12-slot tab order, Escape = Annuler); deltas Δ1–Δ7; exact French copy deck C1–C18 + state wordings L0–L10 + disabled-reasons C-R1..C-R8; WCAG 2.2 AA checklist all PASS (placeholder `#595959` 7.0:1); button height ≥ 24 px verified at build.
- **dba_dwh_specialist**: no impact — no database, warehouse or data pipeline in this project; all state is local files. No subagent launched (dev-phase cost rule).
- **operator_delegate**: not consulted — in dev no OD batch is required; open questions are recorded for the operator instead.

### Material decisions

- **MD-1** « repartir d'un projet » = read-only resume of an existing `.kdenlive`: parse it, reopen its shots/kept-excluded/music in the preview, and on Confirmer write a **new `_vNN`**; the source project is never modified (team_lead Q1, recommended).
- **MD-2** « partir de py » = bare `python auto_beat.py` (zero arguments) opens the launcher GUI; **any** argument (`-h`, `-d`, …) keeps v1.1.1 CLI behavior byte-identical (team_lead Q3/Q4, recommended). Trigger is exactly `len(sys.argv) == 1`.
- **MD-3** Headless/no-tkinter no-args fallback: fall back to the v1.1.1 CLI default run with a printed English notice (most reversible — preserves existing behavior exactly; team_lead recommendation). Recorded as an operator question; alternative was exit 3 with the E7 message (tester/ux preference).
- **MD-4** Resume restores shots `(idx, start, duration)`, kept/excluded state and music from `chain_music`; cuts are recomputed with `analyze_beats` and transitions with `choose_transitions` (mixes are derived, not parsed back).
- **MD-5** Launcher fields per the request: folder (text + « Parcourir… »), music (text + « Parcourir… », i.e. browse or typed), « Reprendre un projet existant » (.kdenlive picker), Tirage « Aléatoire » default + optional integer « Graine », « Aperçu avant écriture » **checked by default**, « Lancer » / « Annuler ».
- **MD-6** New CLI option `-r/--resume PROJECT` so resume is scriptable headless (architect ADR-5); spec v1.2.0 explicitly amends AC-13's option census.
- **MD-7** Unreadable/invalid resume project = soft input error (code 2 with preview, 0 without — same rule as E1–E3), English message, nothing written, no traceback.
- **MD-8** Target version **v1.2.0**: `VERSION`, `CHANGELOG.md [1.2.0]`, `docs/spec-v1.2.0.md`.
- **MD-9** ITSO pins before implementation: resume parser rejects DOCTYPE/ENTITY fail-closed + size cap; every `resource` read back is validated (absolute, existing, media extension, no scheme) and every ffmpeg `-i` gets `-protocol_whitelist file,pipe`; XML-derived path components are reduced to basename and resume output stays under the chosen folder unless an explicit full `-o` is given.

### Required-role gaps

None. Every role the request touches was consulted; dba_dwh_specialist and operator_delegate are recorded as no-impact with reasons above.

## Task order and ownership

```acp-tasks
[
  {"id": "P1-spec-v1.2.0", "depends_on": [], "files": ["docs/spec-v1.2.0.md"]},
  {"id": "P2-project-io", "depends_on": ["P1-spec-v1.2.0"], "files": ["project_io.py", "tests/test_project_io.py"]},
  {"id": "P3-launcher-ui", "depends_on": ["P1-spec-v1.2.0"], "files": ["launcher_ui.py", "tests/test_launcher_ui.py"]},
  {"id": "P4-preview-resume", "depends_on": ["P1-spec-v1.2.0", "P2-project-io"], "files": ["preview_ui.py", "tests/test_preview_ui.py"]},
  {"id": "P5-auto-beat-wiring", "depends_on": ["P2-project-io", "P3-launcher-ui", "P4-preview-resume"], "files": ["auto_beat.py", "tests/test_auto_beat.py"]},
  {"id": "P6-docs-delivery", "depends_on": ["P5-auto-beat-wiring"], "files": ["README.md", "CHANGELOG.md", "VERSION", "docs/tasks/P2-project-io.md", "docs/tasks/P3-launcher-ui.md", "docs/tasks/P4-preview-resume.md", "docs/tasks/P5-auto-beat-wiring.md"]}
]
```

### P1-spec-v1.2.0 — the v1.2.0 specification delta
Owner: spec_specialist (documentalist reviews). Writes `docs/spec-v1.2.0.md` in French, delta over spec-v1.1.1.md: new §2.1 default (no-args → GUI; `-r/--resume` option; AC-13 explicitly amended), D11–D13, F7 launcher flow, E9+ (unreadable project, headless no-args fallback), AC-17..AC-21, AC-P9..P11, §2.12 table extended, §4 re-scoped. Pins MD-1..MD-9 and the ITSO normative rules (MD-9) as RFC 2119 clauses with stable IDs and acceptance checks. Acceptance: spec self-consistency check per spec_specialist §1.12; every new AC has a testable check; no line numbers cited.

### P2-project-io — the read-only `.kdenlive` resume parser
Owner: developer. New pure-stdlib `project_io.py`: `load_project(path) -> ProjectState` (attribute-based parsing, root `mlt`, `kdenlive:docproperties.version == "1.1"` only, DOCTYPE/ENTITY rejected fail-closed, size cap, `ProjectLoadError` with English message), `shots_from_project(...)` mapping chains to catalog indexes by normalized path (casefold, basename fallback with warning), blanks → `None`, entry length ≠ slot → 3-tuple override; XML-derived names reduced to basename; resource paths validated (absolute, existing, media extension, no scheme). Tests `tests/test_project_io.py`: round-trip `write_project` → parse (incl. excluded slots and overrides), malformed/foreign XML, billion-laughs/external-entity rejection, traversal clipname, dead resource paths. Acceptance: `python -m pytest tests/test_project_io.py -q` green; round-trip preserves entries; rejection tests pass.

### P3-launcher-ui — the default launcher window
Owner: developer (design contract from ux_analyst flow contract + ui_designer visual contract). New `launcher_ui.py`, lazy-imported: `display_available()`, `LauncherConfig` dataclass, `show_launcher(...) -> LauncherConfig | None`; 5 field groups + Lancer/Annuler per the copy deck C1–C18; states L0–L10 with exact French status wordings and disabled-reasons C-R1..C-R8 in text; authored 12-slot tab order; Escape/window-close = Annuler (exit 0, nothing written); preview checkbox checked by default; no pipeline action before Lancer; non-blocking UI (after-polling), `shutdown(wait=False, cancel_futures=True)` teardown. Tests `tests/test_launcher_ui.py` (mocked tk/ttk/filedialog, `make_window` pattern): control census + paired plant, browse handlers, seed validation, defaults, Lancer params, Annuler → None. Acceptance: `python -m pytest tests/test_launcher_ui.py -q` green; census turns red on a planted dead control.

### P4-preview-resume — resume state in the preview window
Owner: developer. `preview_ui.py`: optional initial `shots`/`durations`/`kept` threaded through `show_preview` → `PreviewWindow.__init__` so a resumed project renders pre-filled; confirm contract unchanged (D4 3-tuples/`None`); cancel still returns None; preview window labels/layout otherwise untouched. Tests in `tests/test_preview_ui.py`: resumed initial state renders, confirm still returns D4 triples, existing census/tab-order/resize/playback suite keeps passing. Acceptance: full `tests/test_preview_ui.py` green.

### P5-auto-beat-wiring — CLI dispatch, resume option, wiring
Owner: developer. `auto_beat.py`: `main()` dispatches to the launcher iff `len(sys.argv) == 1` (lazy `load_launcher()` mirroring `load_preview()`); any argument → unchanged CLI; headless no-args → English notice + v1.1.1 default run (MD-3); new `-r/--resume PROJECT`; `generate_kdenlive(..., resume=None)` — resume loads via `project_io`, recomputes cuts/transitions (MD-4), feeds parsed shots to `show_preview` when preview is on and to `write_project`; output via existing `output_path_for` (new `_vNN`, never overwrites the resumed file, atomic write unchanged); invalid project → MD-7 soft error; all ffmpeg `-i` calls get `-protocol_whitelist file,pipe` (MD-9); exit codes 0/1/2/3/130 preserved and extended per spec v1.2.0. Tests in `tests/test_auto_beat.py`: no-args dispatch (mocked launcher), args-never-launch-GUI, `--help` census incl. `-r`, `--seed abc` exit 2, headless fallback, `import auto_beat` imports no tkinter (subprocess with stub PYTHONPATH), resume regenerates new `_vNN` with identical V1 entries and source byte-identical, malformed project message/code, seed reproducibility incl. GUI path, regression locks (130, atomic write, E-paths) keep passing. Acceptance: `python -m pytest -q` full suite green; `python auto_beat.py -h` shows the pinned options.

### P6-docs-delivery — documentation and version bump
Owner: documentalist (one writer per task note). `README.md` §3 rewritten for the GUI default + resume (French, table regenerated from real `--help`), `CHANGELOG.md` entry `[1.2.0]`, `VERSION` = `v1.2.0`, `docs/tasks/P2..P5.md` notes with measured test evidence, synthetic paths only (grep check per lesson 4). Acceptance: docs consistent with `--help` and spec v1.2.0; no real user paths; CHANGELOG links the spec.

## Shared files that force serial work

No file is owned by two tasks — ownership is fully disjoint, so P2 and P3 may run in parallel after P1. Serial work is forced by `depends_on`, not by a shared file: `auto_beat.py` (owned solely by P5) integrates P2/P3/P4 and therefore runs after them; `preview_ui.py` (owned solely by P4) needs P2's parser contract; `README.md`/`CHANGELOG.md`/`VERSION` (owned solely by P6) wait for P5 so the docs describe the shipped behavior. `docs/spec-v1.2.0.md` is owned solely by P1 and only referenced (never edited) by later tasks.

## Acceptance checks (summary)

- `python -m pytest -q` from the project root: full suite green with measured counts pasted in task notes (lesson 7); regression locks for exit codes 0/1/2/3/130, atomic write, E1–E8 all pass.
- Subprocess CLI surface: `--help` census exactly `-h, -d/--dir, -m/--music, -o/--output, --seed, -p/--preview, -r/--resume`; `--seed abc` and unknown option → exit 2; no-args → launcher marker; args present → launcher never called.
- GUI: launcher control census (5 groups + Lancer/Annuler, 12 tab slots) with paired-plant red test; every state L0–L10 worded in French text; disabled controls carry C-R* reasons; preview checkbox default on; `import auto_beat` pulls no tkinter.
- Resume: round-trip `write_project` → `project_io` → identical entries incl. `None` slots and overrides; resume writes a new `_vNN` and leaves the source byte-identical; malformed/entity/traversal projects rejected with clean coded errors (MD-7, MD-9).
- Security pins (MD-9): DOCTYPE/ENTITY rejected, `scheme:` resources never decoded, ffmpeg `-i` always whitelisted, XML-derived output names basename-only.
- Docs: README/CHANGELOG/spec consistent with the real `--help`; no real home paths committed (grep).

## For the operator to ratify (recorded, non-blocking in dev)

The team_lead's Q1–Q11 (resume semantics, GUI trigger, headless fallback MD-3, seed/random control, preview default, exit codes, version v1.2.0) are answered above with the recommended options under dev rule 10 and will be written to `docs/tasks/run-fbe6815d36d6-decisions.md` at the implement step, each with owner and reopen condition. Nothing here blocks the next step.


## Questions to the Project Lead: plan

- Question: Consultation scope for phase dev: which roles does the v1.1.1 request touch, and is dba_dwh_specialist no-impact?
  Answer: team_lead: confirmed — analyst, architect, developer, tester, itso, documentalist, ux_analyst then ui_designer are touched; dba_dwh_specialist = no impact (no database/data warehouse in the project; concurrency fix covered by architect/developer).
- Question: Wave structure: successive waves with ui_designer after ux_analyst?
  Answer: team_lead: confirmed — wave 1 = all touched roles except ui_designer in parallel; wave 2 = ui_designer consuming the ux_analyst flow contract C1-C6.
- Question: Delivery shape for v1.1.1?
  Answer: team_lead + documentalist: VERSION=v1.1.1, CHANGELOG [1.1.1], docs/spec-v1.1.1.md as a delta over spec-v1.1.0, README CLI/preview sections, docs/tasks/run-869b89093777-decisions.md written in the first non-read-only phase.
- Question: Resize semantics: per-shot duration override with fixed cut positions, or moving the cut boundary?
  Answer: team_lead ruling (most prudent reversible option): per-shot duration override, cut positions fixed, gap -> blank, overlap only into a following excluded slot else clamped; ux_analyst's cut-moving variant rejected (breaks beat alignment); ui_designer concurred.
- Question: Is a single acp-tasks block P1..P4 with auto_beat.py/preview_ui.py/tests as named shared files acceptable? Verdict?
  Answer: team_lead: READY — P1 (auto_beat.py) and P2 (preview_ui.py) parallel, P3 after both (shared files), P4 last; no blocking items. Consensus on exit code 130, ffplay-primary playback with temp-mp4 fallback, 0.5 s step / 0.5 s min.

## Questions to the Project Lead: plan-review

- Question: Q1 Is exit code 130 with cancel_futures + flush-then-os._exit(130) the right interrupt contract, and where does spec-v1.1.1 add it?
  Answer: team_lead: Yes; add the 130 row under both §2.6 (non-preview path runs the same pool) and §2.8 as a new D-row extending D7 (F1 correction applied).
- Question: Q2 Keep P1||P2 parallel then P3 then P4, or merge P1+P2?
  Answer: team_lead: Keep the order; merging would couple unrelated fixes and serialize disjoint file sets for no file-safety reason.
- Question: Q3 Anything missing for 'play the excerpt' (ffplay primary + temp-mp4 fallback, cleanup)?
  Answer: team_lead: Nothing missing; ffplay -ss/-t/-autoexit with protocol whitelist, single playback, Popen registry terminated on every exit path before shutdown/rmtree; playback bounded to [start, start+dur] composes with P3. ffplay resolution assigned to P1 (F4).
- Question: Q4 Overall verdict on the draft plan?
  Answer: team_lead: READY WITH RESERVATIONS — coverage complete, task graph correct, recon verified against code; reservations F1/F4/F5 + itso F-2/F-9 + Python ≥3.9 floor, none blocking phase dev.
- Question: Do the ux_analyst flow contract C1-C6 and the rejected cut-moving variant match the operator request?
  Answer: ux_analyst: Yes, matches scope; D2 duration-override ruling confirmed right (beat-grid alignment); added P3 reservations: re-clamp override on Remplacer, optional clamp notice.
- Question: Does the ui_designer wireframe/widget census match what P2+P3 must add to preview_ui.py?
  Answer: ui_designer: Yes, matches; per-card Lire/Arrêter toggle is the right surface; added reservations: stop_playback() also on replace()/regenerate_all(), new controls join the tab order per F2.

## Questions to the Project Lead: plan-review

- Question: team_lead: verdict on the draft plan, verified recon, R-OG-81.2 compliance, gaps and follow-ups?
  Answer: READY WITH RESERVATIONS - recon verified against code (hang chain auto_beat.py:438/:441/:481/:484, write_project 'x' :381, start-only clamp :284, blocking load_thumbnails :138, close() without cancel_futures :224, 33 pytest items static); one acp-tasks block, every increment headed by its task id, shared serial files named; gaps G1-G6 mapped to AC-P4-2/AC-P2-4/P3 length clamp/P2 cancel_futures/R2/R3; reservations R1-R4 with owners; role-file reads denied by approval callback, fallback used.
- Question: ux_analyst: does the recorded contribution (flow contract C1-C6, rejected cut-moving variant, P3 reservations) match the operator request scope?
  Answer: MATCH item-for-item, no correction; added four clarifications folded into P2/P3: Lire also on excluded cards, +/- on the playing card stops/re-bounds playback at the current effective duration, Garder after Exclure resets the override, Tout regenerer resets all overrides.
- Question: ui_designer: does the recorded wireframe/widget census match the P2+P3 scope against the actual PreviewWindow?
  Answer: MATCH, no correction; refinements folded into P2/P3: extend the card dict with new widget keys (C1), single-source duration state (G1), explicitly author the tab order per card (G2), disabled +/- controls still convey state by text per spec F2 (G3).

## Questions to the Project Lead: plan-review

- Question: team_lead: verdict on the draft plan, verified recon, R-OG-81.2 compliance, disagreements, gaps G1-G6 and follow-ups?
  Answer: READY WITH RESERVATIONS — recon verified against code (hang chain :438/:441/:481/:484 exact; start-only clamp at :293 not :284, immaterial; blocking load_thumbnails :138; close() without cancel_futures :224; 33 pytest items statically exact); R-OG-81.2 PASS; gaps mapped to AC-P4-2/AC-P2-4/P3 length clamp/P2 cancel_futures/R2/R3; reservations R1-R4; no operator-blocking questions, role files denied by approval callback, fallback used.
- Question: ux_analyst: does the recorded contribution (flow contract C1-C6, rejected cut-moving variant, D2 ruling, four clarifications) match the operator request scope?
  Answer: MATCH item-for-item, no correction; four flow additions folded into P2/P3: any state change on the playing card stops playback, source-video audio documented in README, Lire/Arrêter label on natural excerpt end pinned, no seek/scrub is a deliberate scope exclusion.
- Question: ui_designer: does the recorded wireframe/widget census match the P2+P3 scope against the actual PreviewWindow?
  Answer: MATCH, no correction; refinements folded in: card dict extended with new widget keys and existing button keys (C1), single-sourced duration state (G1), explicitly authored tab order (G2), disabled-state text convention stated once and applied uniformly (G3), stop_playback also on replace()/regenerate_all().

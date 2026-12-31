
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

## Questions to the Project Lead: plan-review (this turn, read-only)

- Question: team_lead: verdict on the draft plan — recon verified against code, R-OG-81.2 shape, disagreements reconciled, gaps and targeted follow-ups?
  Answer: READY WITH RESERVATIONS. Every reconnaissance claim confirmed against the worktree (hang chain auto_beat.py:438/:441/:481/:484 exact; write_project open "x" :381; start-only clamp :293 — the draft's :284 is 9-line drift, immaterial because the spec pins behaviors, not line numbers; blocking load_thumbnails job.result() :138; close() shutdown(wait=False) without cancel_futures :224; 33 pytest items = 20+13 statically counted, not re-run; spec §2.6/2.8/2.9/2.10/2.11/2.12 all present). R-OG-81.2 PASS: one acp-tasks block, keys exactly id/depends_on/files, no dangling deps, every task id heads its prose section, shared serial files named concretely. Disagreements reconciled: D2 duration override (cut-moving rejected, beat alignment), F1 exit-130 row under both §2.6 and §2.8, F4 ffplay absolute-path resolution in auto_beat.py CONFIGURATION under P1 (keeps P1/P2 file-disjoint), P1||P2 parallel kept. Gaps G1-G6 mapped to follow-ups: AC-P4-2 real pytest count, AC-P2-4 preview-interrupt temp-dir + cancel_futures, AC-P3-2 length clamp + XML frame tests, R2 deferred, R3 Python >= 3.9 floor stated. Reservations R1-R4 with owner and reopen condition. No blocking item in phase dev (rule 10).
- Question: ux_analyst: does the recorded contribution (flow contract C1-C6, rejected cut-moving variant, D2 ruling, four clarifications, flow additions) match the operator request scope?
  Answer: MATCH item-for-item, no correction. Observed ground truth: cards carry exactly Garder/Exclure/Remplacer and no play or duration control today, so P2/P3 are genuinely new flow; every recorded item anchors to the operator's three asks (play the excerpt, allonger/reduire, keep exclure/garder/remplacer). No P2/P3 flow-level requirement missing.
- Question: ui_designer: does the recorded wireframe/widget census match the P2+P3 scope against the actual PreviewWindow?
  Answer: MATCH, no correction. Card dict holds only {thumbnail, info, status} (:115) so C1 (dict extension incl. existing buttons/frame) is required; durations derived twice (:58 info line vs :184-188 timeline) so G1 single-sourcing is required; no tab-order mechanism exists so G2 is required; disabled state today changes no text so G3 is required; replace()/regenerate_all() have no teardown hook so stop_playback() is required. One advisory folded into P2: note visible focus via the toolkit default when authoring the tab order (WCAG 2.4.7/2.4.11).

## Decisions taken under team_lead rule 10 (phase dev, this turn)

- Decision: Ctrl+C during analysis terminates with exit code 130, English message, no project file written (flush then os._exit(130) in main(); pool.shutdown(wait=False, cancel_futures=True)).
  Reason: most prudent reversible option; matches the operator's complaint (the second run completed fine, so only the interrupt path is broken) and POSIX convention 128+SIGINT. Question for the operator (non-blocking): "Confirmez-vous le code 130 pour Ctrl+C pendant l'analyse, ou préférez-vous un autre code ?"
- Decision: playback primary = ffplay (list argv, -autoexit -ss <start> -t <dur> -i <path>, -protocol_whitelist file,pipe), fallback temp-mp4 + OS opener; ffplay resolved to an absolute path in auto_beat.py CONFIGURATION under P1 and passed to the preview as a parameter.
  Reason: most prudent reversible option; keeps P1/P2 file-disjoint for parallel work; hardens itso F-2 (no cwd/footage-dir binary resolution). Question for the operator (non-blocking): "ffplay comme lecteur principal avec repli sur le lecteur par défaut du système vous convient-il ?"
- Decision: requirements.txt UTF-16 BOM re-encoding deferred out of v1.1.1 (reservation R2).
  Reason: not needed for the operator's runs; avoids touching a dependency file without a distribution need. Question for the operator (non-blocking): "La retouche de l'encodage de requirements.txt est-elle souhaitée dans cette v1.1.1, ou laissée à une version ultérieure (R2) ?"

## Reservations (owner / reopen condition)

- R1 — itso F-2 shared-use binary resolution (owner: itso; reopen: any shared or distributed use of the tool).
- R2 — requirements.txt UTF-16 BOM (owner: documentalist + itso; reopen: any distribution/packaging of the project).
- R3 — Python >= 3.9 floor for cancel_futures, stated in spec-v1.1.1/README; belt-and-braces fut.cancel() loop keeps 3.8 working (owner: documentalist; reopen: none).
- R4 — flush-before-os._exit(130) plus the preview-interrupt temp-dir acceptance check (owner: tester; reopen: orphan montage_beat_preview_* dir or lost console output observed).
- R5 — console role-file paths outside the worktree were denied by the approval callback for the delegated subagents (they proceeded from the in-message role descriptions and said so); the primary thread could read them directly. Owner: console; reopen: subagent file reads outside the worktree succeed.

## Questions to the Project Lead: plan-review

- Question: team_lead: verdict on the draft plan — recon verified against code, R-OG-81.2 shape, disagreements reconciled, gaps and targeted follow-ups?
  Answer: READY WITH RESERVATIONS; every recon claim confirmed (hang chain :438/:441/:481/:484 exact, write_project 'x' :381, start-only clamp :293, 33 pytest items static), one acp-tasks block R-OG-81.2 PASS, D2/F1/F4 rulings applied, gaps G1-G6 mapped to AC-P4-2/AC-P2-4/AC-P3-2/R2/R3, reservations R1-R4 with owners.
- Question: ux_analyst: does the recorded contribution (flow contract C1-C6, rejected cut-moving variant, D2 ruling, clarifications) match the operator request scope?
  Answer: MATCH item-for-item, no correction; cards today carry only Garder/Exclure/Remplacer so P2/P3 are genuinely new flow; no P2/P3 flow-level requirement missing.
- Question: ui_designer: does the recorded wireframe/widget census match the P2+P3 scope against the actual PreviewWindow?
  Answer: MATCH, no correction; C1/G1/G2/G3 and stop_playback() on replace()/regenerate_all() are all required by the code; one advisory folded into P2 (toolkit-default visible focus in the authored tab order).

## Material decisions D1–D6 (recorded at P4-v1.1.1-delivery)

- **D1 — interrupt contract:** Ctrl+C during analysis cancels pending futures, `pool.shutdown(wait=False, cancel_futures=True)`, English message `Analysis interrupted: no project written.`, exit code **130**, `main()` flushes all streams then `os._exit(130)`; no project file is written. Spec-v1.1.1 adds the 130 row under both §2.6 and §2.8 (new D8 extending D7, per team_lead F1).
- **D2 — resize semantics (team_lead ruling):** cut positions stay fixed on the beat grid; per-shot duration override (default = cut interval); shortened → `<blank>`; lengthened → only into a following excluded slot, else clamped. Step 0.5 s, min 0.5 s, max = min(remaining source − 0.5 s, slot rule); excluded shots not resizable; **Remplacer re-clamps the override against the new source**; **Garder after Exclure resets the override; Tout régénérer resets all overrides**. The cut-moving variant was rejected (breaks beat alignment).
- **D3 — playback:** `ffplay -autoexit -ss <start> -t <dur> -i <path>` (list argv, `-protocol_whitelist file,pipe`) primary, `-t <dur>` = current effective (possibly overridden) duration; fallback temp-mp4 in the preview temp dir + OS opener; button disabled with « Lecture indisponible » if neither works. One playback at a time; **Lire works on every card including excluded ones**; any state change on the playing card stops playback; Lire/Arrêter label on natural end-of-excerpt pinned; source-video audio (not the music) documented in README. Popen registry terminated (terminate → kill) on every exit path **and on `replace()`/`regenerate_all()`** before `pool.shutdown` and `rmtree`. ffplay resolved to an absolute path in the `CONFIGURATION` block of `auto_beat.py` and passed to the preview as a parameter.
- **D4 — shot contract:** `show_preview` returns `None` (cancel) or a list of `(idx, start, duration)` / `None`; `write_project` accepts legacy 2-tuples and additionally clamps clip length, not only `start`.
- **D5 — safe teardown everywhere:** thumbnails via `root.after` polling (no blocking `.result()` on the UI thread); `close()` = stop players → `pool.shutdown(wait=False, cancel_futures=True)` → destroy; `show_preview` rmtree last. Explicitly authored tab order per card (Garder → Exclure → Remplacer → Lire → − → durée → +, then the action bar), visible focus from the toolkit default; duration state single-sourced; disabled controls convey state by text, not color alone.
- **D6 — delivery:** `VERSION`=`v1.1.1`, `CHANGELOG.md` `## [1.1.1]` (Corrigé/Ajouté/Modifié), new `docs/spec-v1.1.1.md` as a delta over spec-v1.1.0 (130 row under both §2.6 and §2.8/D8, new D/F/E/AC rows, extended §2.12 mapping, playback command moved out of the « Hors périmètre » list, behaviors not line numbers), README « Aperçu des plans » documents Lire/±, source-video audio and exit 130 (CLI table unchanged), Python ≥ 3.9 floor stated in spec/README (R3). This file carries D1–D6, the consulted Q&A above and the reservations above.

- **Full-suite gate.** the full suite is red on the integrated branch (shard 1, shard 2). Phase dev.

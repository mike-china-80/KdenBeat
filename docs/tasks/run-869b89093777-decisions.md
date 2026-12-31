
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


## Questions to the Project Lead: plan

- Question: Which interface for the scene preview: web UI, tkinter, rendered video, or Kdenlive?
  Answer: Plan decision D1: tkinter (stdlib, zero new deps, matches 'interface + launch command'); web/video/Kdenlive alternatives rejected for v1.1.0 (ux_analyst, architect, developer converged; team_lead noted the video-preview alternative).
- Question: CLI shape: --preview flag vs preview subcommand vs separate script?
  Answer: Flag -p/--preview on the existing argparse, composable with -d/-m/-o; headless default unchanged (ux_analyst, architect, developer, team_lead).
- Question: Spec file locations, naming and language?
  Answer: docs/spec-v1.0.0-current.md written first, then docs/spec-v1.1.0.md, French to match README; CHANGELOG.md anchors software v1.0.0 so the Kdenlive document format '1.1' is not confused with software v1.1.0 (documentalist, spec_specialist).
- Question: Should choose_shots become deterministic (seed) by default?
  Answer: Optional --seed N added, default None preserves v1.0 random behavior; the seed used is echoed in the run log so preview matches the written project (analyst, developer, tester).
- Question: Should a selection-manifest sidecar JSON persist between runs?
  Answer: No sidecar in v1.1.0; preview is read-only until Confirmer, thumbnails only in a temp dir (architect, documentalist, D5).
- Question: Test strategy given the repo has no tests?
  Answer: pytest pure-function + CLI subprocess tests in tests/, dev-only requirements-dev.txt, requirements.txt unchanged; counts recorded only from real run output (tester, developer).

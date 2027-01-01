
## Questions to the Project Lead: plan

- Question: Que signifie « repartir d'un projet » ?
  Answer: Reprendre en lecture seule un .kdenlive existant : plans/musique/états restaurés dans l'aperçu, Confirmer écrit une nouvelle version _vNN, la source n'est jamais modifiée (option recommandée team_lead Q1).
- Question: Que signifie « partir de py » ?
  Answer: `python auto_beat.py` sans aucun argument ouvre le GUI lanceur ; tout argument explicite conserve le comportement CLI v1.1.1 (option recommandée team_lead Q3/Q4).
- Question: Quand le GUI se déclenche-t-il ?
  Answer: Uniquement quand len(sys.argv)==1 (zéro argument), avec repli sur le CLI v1.1.1 + notice console quand pas d'affichage (MD-3, option la plus prudente/réversible).
- Question: Que restaure une reprise et que recalcule-t-on ?
  Answer: Plans (idx, début, durée), statuts gardé/exclu et musique (chain_music) restaurés ; cuts recalculés via analyze_beats et transitions via choose_transitions (MD-4).
- Question: Le resume est-il aussi scriptable en CLI ?
  Answer: Oui : nouvelle option -r/--resume PROJECT (architect ADR-5) ; spec v1.2.0 amende explicitement AC-13 (MD-6).
- Question: Version cible ?
  Answer: v1.2.0 (VERSION, CHANGELOG [1.2.0], docs/spec-v1.2.0.md) — option recommandée team_lead Q11.

## Questions to the Project Lead: plan-review

- Question: Is the two-increment scope (resume from .kdenlive + default launcher GUI, CLI-with-args unchanged) complete and correct per the request?
  Answer: Complete in coverage; both features fully covered and nothing missing. Caveat reconciled in MD-10: the additive -r/--resume option amends AC-13 and is recorded as an operator ratification item, so 'CLI unchanged' now refers to the v1.1.1 option set.
- Question: Are there unreconciled disagreements among the recorded specialist contributions, and how should the plan reconcile them?
  Answer: Two: MD-3 (team_lead CLI-default fallback vs tester/ux exit 3 + E7) kept as an explicit operator decision with both options cited; MD-6 (-r/--resume vs byte-identical CLI) reconciled by correcting the Scope wording and posing it to the operator — both recorded non-blocking in dev.
- Question: Do the ux_analyst and ui_designer recorded contributions match the task scope (both correctly consulted, not no-impact)?
  Answer: Yes — a launcher GUI is a user-facing visual interface; ux_analyst consulted first in its own wave (flow contract), ui_designer in wave 2 consuming it (visual contract, copy deck, WCAG 2.2 AA). A no-impact finding for either would have been wrong.
- Question: Is the acp-tasks declaration R-OG-81.2-compliant as drafted (one block, task-id headings, shared-files section)?
  Answer: Yes structurally: exactly one fenced acp-tasks bare list of six entries with id/depends_on/files, all six increment sections headed by their task ids, and a 'Shared files that force serial work' section naming the concrete files; the console's parse_tasks/validate_plan_coverage remains the authoritative verdict.
- Question: Is any required role missing, and does any material decision remain unresolved for the operator?
  Answer: No required-role gap (analyst, architect, spec_specialist, developer, tester, itso, documentalist, ux_analyst, ui_designer consulted; dba_dwh_specialist no-impact; operator_delegate not-consulted in dev). MD-3 and MD-6 plus team_lead Q1-Q11 remain as operator ratification items, recorded non-blocking under dev rule 10 — nothing blocks this step.

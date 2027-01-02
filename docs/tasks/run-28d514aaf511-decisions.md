
## Questions to the Project Lead: plan

- Question: Which reading of 'preview between selection and montage preview'?
  Answer: A read-only progress window 'Préparation du montage' shown for preview runs with a display (analyst Q1, reversible; the content-preview alternatives are deferred to v1.5.2).
- Question: Name of the keyword that carries the excluded excerpts: rejected (architect) or avoid (developer)?
  Answer: rejected, because the architect's recommendation always wins (team_lead rule 1).
- Question: Should the exclusion persist across 'Tout régénérer' and across sessions?
  Answer: No: per slot, window session only, cleared by 'Tout régénérer' as today (analyst EX-4, architect D-A4); reopen if the operator wants a global ban.
- Question: Does the progress window offer Cancel, and which exit code?
  Answer: Yes; same path as KeyboardInterrupt, exit code 130, no project written (analyst Q3, architect D-B5, ux_analyst).
- Question: Synchronous steps freeze the progress window: worker thread or accept?
  Answer: Accept the freeze, show the step label before each step and record reservation R-A (architect D-B4 wins over the developer's worker-thread suggestion).

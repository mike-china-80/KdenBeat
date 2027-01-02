
## Questions to the Project Lead: plan

- Question: Which GUI surfaces show the version (About)?
  Answer: Both launcher and preview action bars, 'À propos' button via messagebox.showinfo appended after Annuler; TAB_SLOTS 12->13 (architect MD-25, ux/ui contracts).
- Question: Exact -v output, stream, exit code, CLI language?
  Answer: argparse action="version": one stdout line 'montage_beat vX.Y.Z' from the runtime-read VERSION file, exit 0, short-circuits other args; CLI help text stays English (ui_designer F1); census amended 7->8 options.
- Question: Version fallback when VERSION is missing/invalid?
  Answer: 'unknown' (language-neutral, architect MD-23 / SEC-9 regex-validated).
- Question: What replaces the 3rd-exclusion absorb (D24/AC-38)?
  Answer: Removed entirely: MAX_EXCLUSIONS/absorb-at-3 and the exclusions counters deleted; every exclusion = mark excluded + fill_excluded() reallocation, one status message (MD-26).
- Question: Fallback when coverage of the song is impossible (footage too short)?
  Answer: Never write holes: Confirmer shows a 2-choice dialog (combler puis écrire / Annuler, default Annuler); if still impossible, 'Couverture impossible' message and Confirmer blocked; recorded as reservation R-1 with the manual-trial reopen condition.
- Question: Reallocation strategy priority on exclusion?
  Answer: fill_excluded (F9 redraw) at exclude time first; write_project covering pass (previous clip extends, leading slot stretches first clip back) guarantees zero <blank> when >=1 kept shot; total kept == song duration within 0.05 s.
- Question: v1.4.1 recheck scope?
  Answer: Full docs/spec-v1.4.1.md §6 list executed with measured evidence (verbatim pytest output, disposition of the 3 known failing tests, AC-34..AC-47 test mapping, ITSO ffmpeg-join audit as security evidence); manual Kdenlive trial carried as reservation R-1.

## Questions to the Project Lead: plan-review

- Question: Should R-1's owner of record be 'operator on the Windows dev box' (harmonizing §3 to §4), with the manual Kdenlive trial on real rushs as reopen condition before tagging v1.5.0?
  Answer: Yes — team_lead review approved with that harmonization; adopted in the revised plan, and R-3 (Windows-only test suite, owner tester/documentalist) added as a third dev reservation. No question reaches the operator; dev rule 10 applies.

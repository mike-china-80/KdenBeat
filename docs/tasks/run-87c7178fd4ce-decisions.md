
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

- **Full-suite gate.** the full suite is red on the integrated branch (shard 1, shard 2, shard 3, shard 4). Phase dev.

## Review step — run 87c7178fd4ce (dev, read-only)

Reviewed object: working-tree diff `main...HEAD` at `a80a36d` (branch `task/v1.5.0`) against the approved plan `docs/plans/run-87c7178fd4ce-plan.md`, plus the unstaged reservation line above. Independent reviews delegated to generic subagents with role profiles read from `/mnt/c/DEV/AcpGenerator/agents/tester.md` and `/mnt/c/DEV/AcpGenerator/agents/itso.md`.

- **Tester verdict: PASS-WITH-RESERVATIONS.** P1..P5 acceptance checks verified statically against the tree (anchors, tests, docs, blob-pin block re-hashed on disk and matching; version string `v1.5.0` identical across VERSION / `-v` / About / CHANGELOG / spec / release note). No defect, regression or dead control found. No blocking finding.
- **ITSO verdict: CLEAN-WITH-RESERVATIONS.** SEC-3 whitelist adjacency intact at all six `-i` sites, SEC-5 untouched, SEC-8/SEC-9 satisfied with a grep-guard test, no `shell=True`/`eval`/secrets in the diff. Vulnerability intelligence consulted (NVD/OSV/KEV/EPSS/vendor): CVE-2025-52194 confirmed not in KEV (R-2 stands, blocking in prod only); new finding recorded below.
- **Reservation R-4 (new, missing evidence).** Contradiction unresolved by measurement: `docs/tasks/v1.5.0.md` claims verbatim measured `260 passed in 2.47s` (Linux bac, Python 3.14.4) while the implement step recorded "full suite red on the integrated branch (shard 1..4)" with no verbatim output. No interpreter execution was possible in this review sandbox (approval callback denies python/pytest), so per the plan's own rule only measured `pytest -q` output counts and neither claim is backed by a verbatim run reproducible from this review. Owner: tester/documentalist. Reopen condition: first definitive measured run (Windows `.venv`, R-3) recorded verbatim in `docs/tasks/v1.5.0.md`; if red, the failing shard output becomes a blocking defect for the implement lane.
- **Reservation R-5 (new, security, dev-only).** CVE-2026-135290 (OpenCV `YAMLParser::parse` infinite loop, CVSS 6.8 Medium, not in KEV) affects pinned opencv-python 5.1.0.95; ITSO reachability analysis shows the vulnerable path (cv2.FileStorage/YAML parsing of untrusted input) is not used in the tree. Owner: developer. Reopen condition: next dependency bump or any new cv2 YAML/FileStorage usage; blocking in prod unless non-exploitability evidence is re-confirmed.
- No file of the project was modified by the review itself except this decisions file.

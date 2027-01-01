
## Questions to the Project Lead: plan

- Question: En reprise (-r ou lanceur), quels champs deviennent facultatifs ?
  Answer: Dossier ET musique facultatifs : musique restaurée de chain_music, dossier dérivé du parent commun des ProjectState.videos (repli = dossier du fichier projet) — MD-11.
- Question: « garder exclure on différentie pas » : quelle lecture ?
  Answer: Garder les deux boutons sur chaque carte et rendre l'état actif lisible sur le bouton lui-même (marqueur texte ✓/✗) + statut texte, jamais la seule couleur — MD-12.
- Question: Comment atteindre automatiquement la longueur de la chanson après exclusion ?
  Answer: Remplissage automatique des seuls slots exclus via un mode 'fill' du callback regenerate (contrat D4 inchangé) ; les nouveaux plans sont eux-mêmes excluables ; « Tout régénérer » demande confirmation — MD-13.
- Question: Le timing des transitions doit-il être relâché, et dans quelle mesure ?
  Answer: Positions des plans toujours sur la grille de beats (D10 inchangé) ; placement/présentation des transitions relâchés (marqueurs C/F/B + bande de slack + légende), delta spec v1.3.0 sur §4 — MD-14, confié au ui_designer pour la présentation.
- Question: Repli du dossier dérivé si les vidéos couvrent plusieurs racines, et texte d'aide de -d ?
  Answer: Repli = dossier du fichier .kdenlive, derivation fail-closed ; -d passe à un sentinel None en conservant le texte d'aide visible pour ne pas casser le census AC-13/AC-18 des sept options.

## Questions to the Project Lead: plan-review

- Question: Does the draft plan's Reconnaissance match the code, is it R-OG-81.1/.2 compliant, and is there any required-role gap? (team_lead)
  Answer: Substantively accurate (all functions/clauses/test counts verified; only line-number drift); one acp-tasks block, ta***REDACTED*** sections, truthful shared-files statement (files disjoint); all 12 roles accounted for, no required-role gap; verdict ready with minor corrections; follow-ups G1–G5 routed.
- Question: Do the UX Analyst's and UI Designer's recorded contributions match the task scope? (ux_analyst, ui_designer)
  Answer: Both match on all four operator clauses; the gaps they target are verified real in code (unconditional C-R1/C-R4, static Garder/Exclure buttons, no auto-fill, color-only kept timeline rectangle, no transition markers, no confirm mode); caveats folded into MD-12/MD-13/MD-14.
- Question: Must the v1.3.0 delta explicitly amend §2.1 (-d sentinel), D13, E9, AC-20, SEC-3, SEC-5, §4? (spec_specialist)
  Answer: Yes — exact amendment wordings supplied: §2.1 + AC-22 sentinel clause, D13 L0–L13 with conditional C-R1/C-R4, E9 covering derived-folder failure, AC-20 extended, SEC-3 position-pinned over ffmpeg+ffplay at five sites, SEC-5/D12 derived-folder rule, §4 split rythme/transition; superseded content marked explicitly.
- Question: Disposition of ITSO F-3 (basename fallback), F-5 (UTF-16 requirements.txt); confirm B-1/B-2; new surface of derived folder? (itso)
  Answer: F-3 kept but restricted as SEC-7 (single basename match + warning, else E9; reservation owner itso, reopen at prod); F-5 folded into P6 (UTF-8 re-encode, content identical; owner developer); B-1/B-2 confirmed live with exact fix wording and paired-plant regression tests; derived folder adds no new surface beyond F-1, SEC-6 fail-closed rule supplied; F-2 CVE reservation carried.
- Question: Is auto-fill to song length guaranteed or best-effort; exact -d sentinel construction; resume-first ordering; exit-code risks? (developer)
  Answer: Best-effort with a deterministic stopping rule (passes until covered, else first full pass filling zero slots → « Trou restant »); argparse sentinel = default=None + explicit help string + metavar unchanged (census stays seven); resume-first prologue: load_project before folder check when folder is None, derivation then existing checks, E9 first; exit-code guard tests enumerated (0/1/2/3/130, E9, E10).
- Question: Concrete test list per task, falsifiability of B-1/B-2/B-3, measured-evidence rule, full-song-coverage fill case? (tester)
  Answer: Test list P2-1..P5-11 supplied with assertions and anchors; B-1/B-2 falsifiable via paired plants, B-3 via the measured-evidence gate (only pasted pytest output on the reviewed SHA counts); missing case added as P5-5 (no over-fill, no false « Trou restant » when kept shots + overrides already span the song).
- Question: Does fill fire on a resumed preview open; AC for relaxed-transition readability; exits from « Trou restant »; L11–L13 triggers; is beat-grid-only the only coherent reading of R4? (ux_analyst)
  Answer: Fill never fires on open (regenerate call count == 0 with initial; AC-UX-fill supplied); AC-UX-transitions supplied (len(cuts)−1 markers + legend + grid within 1 px); five exits from « Trou restant » listed; L11–L13 mapped to observable triggers incl. the basename-only warning; yes, shot positions on the beat grid with only transition placement relaxed is the only coherent reading (D10 intact).
- Question: C/F/B marker definitions, slack-band width, legend wording, WCAG 1.4.1/1.4.11 markers and contrasts, AT channel, confirm-mode timeout, AC-UI-1..8, « repris du projet » placement? (ui_designer)
  Answer: C=coupe sèche 0 fr, F=fondu court 0,2 s/long 0,6 s, B=balayage 0,3 s; slack band = ± half the transition duration clamped to adjacent shots; exact legend wording supplied; kept rectangle gets {n}✓ text (contrasts: #9ecbff/white 1.72:1 fails as sole indicator, black on #9ecbff 12.2:1, red 4.0:1); AT channel = widget text swap (no ARIA in tkinter); 5 s timeout reverts the confirm label; AC-UI-1..8 enumerated with mocked-tkinter census + state-by-state visual checklist; « repris du projet » in the folder/music group captions; clearing resume re-engages C-R1/C-R4.

- **Full-suite gate.** the full suite is red on the integrated branch (shard 1, shard 2, shard 3, shard 4). Phase dev.

## Review step (run 3e4f2414b72a, phase dev) — verdict and reservations

- Reviewed SHA `e584dbd53ec9b956bbeb80b5f9b1fd9f851f8765`, base `e4c71dc`; read-only diff vs the approved plan `docs/plans/run-3e4f2414b72a-plan.md` (P1–P6 all merged). Independent reviews delegated to generic subagents with roles `tester` and `itso` (each read `/mnt/c/DEV/AcpGenerator/AGENTS.md` and its own profile first).
- **Choice (dev rule 10, prudent reversible):** accept the implemented increments as review-passed with reservations; nothing blocks in dev.
- **Reason:** every plan acceptance criterion verified Pass by static inspection (CLI sentinel/census, resume-first prologue, AC-20 byte-identical, E9/E10/exit matrix, launcher resume-only flow, preview fill/confirm/markers, docs/VERSION/UTF-8 requirements); B-1, B-2, F-3/SEC-7, F-5 verified fixed in code with their regression tests present. No measured `python -m pytest -q` run was possible in this environment (all code execution denied by the approval callback; the project `.venv` is a Windows PE32 venv, unusable on this host), so the implement-reported red suite is **unverified, not a confirmed defect**.
- **Question for the operator:** what is the measured full-suite status on the reviewed SHA `e584dbd…` (red on shards 1–4 as reported by implement, or green)? The validate gate must run `python -m pytest -q` on the reviewed SHA and paste the verbatim output per lesson B-3.
- **Reservations (owner + reopen condition):**
  - R-review-1 — measured test evidence missing on the reviewed SHA; includes the unconfirmed red-suite report. Owner: tester/validate. Reopen: measured pytest output on `e584dbd…` or its successor SHA.
  - R-review-2 (F-2) — CVE-2026-37555 / GHSA-x46m-7mvp-6fvq: `soundfile==0.14.0` bundles libsndfile 1.2.2, High (CVSS 7.5/8.2), reachable from `auto_beat.py` music decode via `librosa.load`; not in CISA KEV as of 2027-01-01, EPSS unpublished, no fixed libsndfile release yet. Owner: developer. Reopen: prod gate, KEV listing, EPSS spike, or pin `soundfile>=0.14.1`.
  - R-review-3 — CVE-2026-107697 (FFmpeg <8.1.3 HLS demuxer whitelist bypass, Medium 5.3, EPSS ≈0.0032): SEC-3 does not stop a hostile local HLS master playlist; inputs are local-only; ffmpeg/ffplay binary version unpinned (evidence gap). Owner: developer. Reopen: pin ffmpeg ≥8.1.3 when available.
  - R-review-4 — CVE-2026-135290 (OpenCV ≤5.1.0 YAMLParser infinite loop, Medium 6.8): not exploitable in this project (no `cv::FileStorage`/YAML call sites); upgrade to ≥5.1.1 recommended. Owner: developer.
  - R-review-5 — runtime Python unpinned; CVE-2026-7210 / CVE-2026-4224 (expat/ElementTree) mitigated by SEC-1 DOCTYPE/ENTITY pre-parse rejection + 10 MB cap. Owner: operator. Reopen: pin the interpreter.
- **Informational:** B-1 regression test name drift — plan says `test_regression_B1_whitelist_at_every_ffmpeg_i_site`, actual test is `test_regression_B1_whitelist_immediately_before_every_i_at_all_five_sites`; content matches the requirement.

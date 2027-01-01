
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

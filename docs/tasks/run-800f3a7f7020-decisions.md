
## Questions to the Project Lead: plan

- Question: « un plus long » : dépasser les plans suivants gardés ou rester plafonné au slot + suivants exclus + source ?
  Answer: Rester plafonné (min(slot_max, source_max)) ; le « plus long » est livré par la direction Avant (headroom start >= 0). Choix team_lead rule 10, réversible, ne touche pas à la règle D10/D2 (jamais de chevauchement d'un plan gardé).
- Question: Le tirage du temps de capture doit-il rester sur les moments d'action ou être uniforme sur toute la tranche ?
  Answer: random.choice sur les moments d'action conservé ; le repli sans candidat devient un tirage random.uniform dans la fenêtre de tranche faisable. Tout via le module random (seed reproductible) ; allow_fallback=False (mode fill) inchangé.
- Question: Le choix avant/après : par carte près du + ou global dans la barre d'actions ?
  Answer: Par carte, sélecteur deux boutons Avant/Après dans le cluster de resize après +, défaut Après, marqueur texte ✓ sur l'option active (D16/WCAG 1.4.1).
- Question: Par défaut, allonger avant le début ou après la fin ?
  Answer: Après la fin (comportement actuel, aucun changement par défaut).
- Question: Quand on réduit (−), faut-il rogner selon la direction choisie ou toujours la fin ?
  Answer: Toujours la fin ; la direction ne s'applique qu'à « + » (allonger).
- Question: Allonger avant le début : bloqué à 0 s ou marge gardée ?
  Answer: Bloqué à start == 0 avec marqueur texte « (début) » ; write_project garde son max(0,…) comme seconde ligne de défense (ITSO R-1). Pas de marge de 0,5 s en tête.
- Question: Si moins de 0,5 s de marge avant le début : ignorer le clic ou compléter en durée ?
  Answer: Clamp start à 0 et absorber le reste dans la durée (grille de 0,5 s sur la durée conservée, aucun clic ignoré).
- Question: Après Remplacer / Tout régénérer / Garder après Exclure : la direction persiste ou revient à Après ?
  Answer: Retour à Après et restauration du start tiré (reset déterministe à chaque re-tirage).
- Question: En reprise de projet, restaurer la direction du projet ou remettre à Après ?
  Answer: Toujours Après en reprise ; le contrat D4 (video, start, duration) est inchangé, aucune direction persistée (format projet inchangé).
- Question: Version : v1.3.1 (correctif) ou v1.4.0 (fonctionnalité) ?
  Answer: v1.4.0 (bump mineur semver : nouvelle capacité visible). Confirmé par la tâche P5-docs-version : `VERSION` = v1.4.0, entrée [1.4.0] du CHANGELOG, note de release docs/releases/v1.4.0.md.

## Questions to the Project Lead: plan-review

- Question: Does the draft plan for run 800f3a7f7020 match the code, the recorded specialist input and R-OG-81.2, and are the UX/UI contributions in scope?
  Answer: team_lead review: APPROVE WITH RESERVATIONS — all reconnaissance claims confirmed at file:line, UX/UI in scope and correctly ordered, decisions file reconciles with the plan, acp-tasks declaration compliant; only cosmetic citation fixes needed.
- Question: « Beaucoup plus aléatoire » : keep action-moment draws with only the fallback uniform, or fully uniform over the slice?
  Answer: Rule 10 (decisions file Q2): keep random.choice on action moments; fallback becomes random.uniform; reservation reopens if the operator wants fully uniform draws.
- Question: « Plus long » before the start stays capped by available headroom (start ≥ 0, never crossing a kept slot)?
  Answer: Rule 10 (Q1): cap min(slot_max, source_max) kept; longer via BEFORE headroom only; reservation reopens if the operator wants crossing kept slots.
- Question: Confirm version v1.4.0?
  Answer: Rule 10 (Q10): v1.4.0 (semver minor for a visible feature). Confirmé et livré par P5-docs-version (v1.4.0), la réservation Q10 est close.

- **Full-suite gate.** the full suite is red on the integrated branch (shard 1, shard 2, shard 3, shard 4). Phase dev.

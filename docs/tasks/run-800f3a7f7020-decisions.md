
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
  Answer: v1.4.0 (bump mineur semver : nouvelle capacité visible). Provisoire tant que l'opérateur n'a pas répondu.

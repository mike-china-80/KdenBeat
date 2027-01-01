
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

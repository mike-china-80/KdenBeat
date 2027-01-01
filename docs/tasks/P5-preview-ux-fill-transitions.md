# Tâche P5-preview-ux-fill-transitions : garder-par-défaut, remplissage auto, états des boutons, marqueurs de transition, correctif B-1

## Ce qui a changé

- [preview_ui.py](../../../preview_ui.py) :
  - **Tous les plans gardés par défaut** à l'ouverture d'un aperçu frais (verrouillé par test) ; l'exclusion est l'exception, par carte.
  - État actif lisible par texte, jamais par la seule couleur (MD-12, WCAG 1.4.1) : `✓ Garder` / `✗ Exclure` sur le bouton actif, mot de statut, et `{n}✓` / `{n}✗` sur les rectangles de la timeline.
  - Remplissage automatique (MD-13, AC-UX-fill) via le mode `fill` du callback `regenerate` : ne tire que les slots `None`, jamais au chargement (reprise affichée telle quelle, 0 appel), déclenché par une exclusion en session ; plans nouvellement générés eux-mêmes excluables ; règle d'arrêt déterministe avec les textes exacts « Complété : +K plan(s) — la sélection couvre toute la chanson (D s). » / « Trou restant : X s — ajoutez des rushs ou gardez des plans plus longs. » ; aucun sur-remplissage quand la chanson est déjà couverte.
  - « Tout régénérer » en mode confirmation : libellé « Confirmer la régénération ? », second clic dans les 5 s, revert par `root.after` à 5 s.
  - Marqueurs de transition (MD-14) : **C** coupe sèche, **F** fondu (court 0,2 s / long 0,6 s), **B** balayage (0,3 s) dessinés dans une bande de slack étiquetée autour de chaque coupe, avec légende ; les plans restent sur la grille de beats.
  - Correctif B-1 (SEC-3) : `-protocol_whitelist file,pipe` **immédiatement avant** chaque `-i` dans `extract_thumbnail`, `write_excerpt` et `playback_command` (déplacé), avec test de régression positionnel à plante jumelle couvrant les cinq sites.

## Comment essayer

```bash
python -m pytest tests/test_preview_ui.py -q
```

## Evidence

- `tests/test_preview_ui.py` : **61 passed in 0.75s** (mesuré dans le worktree de la tâche, Python 3.14.4, pytest 9.2.0, SHA `d43b339fba51e3b6f998a4a2418e9d5d106265d1`) — tk mocké, pattern `make_window`.
- Suite complète : **213 passed in 1.89s** sur le même SHA.
- Tests P5-1..P5-11 verts : garder-par-défaut, fill sur les seuls exclus, plans remplis excluables, textes exacts de remplissage, pas de sur-remplissage, confirmation acceptée/refusée/expirée, texte actif des boutons, marqueurs C/F/B + légende + grille, `test_regression_B1_whitelist_at_every_ffmpeg_i_site` positionnel sur les cinq sites, census des cartes avec plante jumelle, fil UI jamais bloquant + teardown `cancel_futures`.

## Limitations connues

- Le remplissage est best-effort : si aucun tirage ne peut remplir un slot restant, l'aperçu affiche « Trou restant » avec le trou en secondes ; aucun plan n'est forcé.
- Contrastes enregistrés : noir sur `#9ecbff` 12,2:1 (texte des rectangles), blanc sur `#9ecbff` 1,72:1 insuffisant comme seul indicateur d'où le `✓` texte obligatoire, lignes de coupe rouges 4,0:1.

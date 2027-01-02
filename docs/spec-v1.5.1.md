# Spécification évoluée — montage_beat v1.5.1

> Cette version corrige l'exclusion d'un plan (régression constatée en 1.5.0) et ajoute une fenêtre de préparation en lecture seule avant l'aperçu (run ACP `28d514aaf511`).

Ce document reprend `docs/spec-v1.5.0.md` et n'en diffère que par les sections ci-dessous : tout comportement non mentionné reste celui de la v1.5.0. **D15 et D35 sont amendées, pas réécrites.**

Les mots-clés DOIT, NE DOIT PAS et PEUT sont à lire au sens de la RFC 2119.

## 1. Demandes de l'opérateur (verbatim)

- « v1.5.1 »
- « l'exclusion ne fonctionne plus !! corriges »
- « je veux un preview de ce qu'il se passe entre la selection et le preview du montage »

## 2. Exclusion (`auto_beat.py`, `preview_ui.py`)

- **Cause racine mesurée** : `pick_shot` ne recevait pas les extraits exclus ; `fill_excluded()` relançait `fill_shots`, qui pouvait retirer le même extrait `(index vidéo, début)` (souvent le seul candidat), puis remettait `kept[i] = True` : la carte semblait inchangée.
- **D37 (nouveau, amende D15 et D35)** : le remplissage honore `rejected`. `pick_shot(..., rejected=None)` écarte les couples `(index vidéo, début)` exclus ; `reroll_shot` et `fill_shots` (liste d'ensembles par emplacement, tolérante à `None` et aux listes courtes) le transmettent ; le rappel `regenerate(current=None, mode="all", rejected=None)` le transmet dans la branche `fill` seulement. `rejected` vide ou `None` ne consomme aucun tirage aléatoire supplémentaire : un même `--seed` donne le même résultat.
- `exclude()` enregistre aussi `(vidéo, drawn[index])` normalisé en couple ; `fill_excluded()` ignore tout plan rempli qui figure dans `rejected[index]` (garde contre un rappel naïf).
- Portée : par emplacement, durée de la session de la fenêtre ; « Tout régénérer » réinitialise `rejected`. Rien n'est enregistré dans le projet.
- Si rien d'autre ne convient, l'emplacement reste exclu (aucun repli sur un extrait exclu) et MD-27 comble le trou à l'écriture.
- Messages d'état (constantes de `preview_ui.py`), sur leur propre ligne, justifiée à gauche, repliée selon la largeur, non focalisable (ordre de tabulation inchangé) :
  - `Plan {n} exclu : remplacé par {fichier} (entrée {t}).`
  - `Plan {n} exclu : aucun autre plan disponible pour cet emplacement. Trou restant : {hole:.1f} s — ajoutez des rushs ou gardez des plans plus longs.`
  - `Plan {n} exclu : la sélection couvre déjà toute la chanson ({song:.1f} s), aucun remplacement nécessaire.`

## 3. Fenêtre « Préparation du montage » (`progress_ui.py`, `auto_beat.py`)

- **D38 (nouveau)** : fenêtre en lecture seule, titre `Préparation du montage`, 480 px, non redimensionnable, centrée ; phrase « Le montage se prépare : la fenêtre d'aperçu s'ouvrira automatiquement. » ; ligne d'étape « Étape k/4 — … » (noms de fichier raccourcis au milieu à 60 caractères) ; barre déterminée et « {n} sur {m} vidéos analysées » seulement à l'étape des vidéos (masqués si `m == 0`) ; un seul bouton « Annuler », focus initial.
- **D39 (nouveau)** : affichée seulement en mode aperçu **avec** un écran (`load_progress()` renvoie `None` sinon). La ligne de commande et les exécutions sans écran gardent leurs affichages console inchangés. `auto_beat` n'importe jamais tkinter ni `progress_ui` à l'import.
- **D40 (nouveau)** : ouverte avant `analyze_beats` ; fermée dans un `finally` avant que `show_preview` crée sa propre `tk.Tk` ; réutilisée pour la seconde passe (ajout d'un morceau). L'ordre des journaux et des résultats est inchangé (`future.result(timeout=0.05)` avec `pump()`). Annuler (bouton, Escape, Entrée, fermeture) suit le chemin `KeyboardInterrupt` : `shutdown(wait=False, cancel_futures=True)`, « Analysis interrupted: no project written. », code 130, aucun projet écrit. Le bouton devient « Annulation en cours — fin de l'analyse en cours… » ; une `TclError` vaut annulation.
- Les étapes `combine_music`, `analyze_beats` et `choose_transitions` sont synchrones : la fenêtre se fige pendant chacune et n'affiche que l'étiquette de l'étape (réserve R-A).

## 4. Critères d'acceptation (AC-53..AC-57)

| Id | Critère |
|---|---|
| AC-53 | Un seul extrait candidat exclu n'est pas retiré : `fill_shots(..., rejected=[{(0, 1.0)}])` renvoie `[None]` ; jamais d'extrait rejeté sur 200 tirages ; tous rejetés sans repli → `None`, avec repli → un couple ; `rejected` vide/`None` → même résultat pour un même seed. |
| AC-54 | Après `exclude(0)` avec un seul candidat, `kept[0]` est faux et `shots[0]` est `None` ; `rejected[i]` contient `(vidéo, début)` et `(vidéo, drawn[i])` ; le rappel reçoit `rejected is window.rejected` en mode `fill` ; les trois messages ont le texte exact ; « Tout régénérer » réinitialise `rejected`. |
| AC-55 | La fenêtre respecte D38 (titre, taille fixe, phrase, un bouton, barre seulement à l'étape des vidéos, compteur masqué à 0) ; `close()` deux fois et `pump()` après `close()` ne lèvent pas. |
| AC-56 | D39 : aucune fenêtre sans aperçu ou sans écran ; importer `auto_beat` n'importe ni tkinter ni `progress_ui` ; `progress_ui` n'importe pas `auto_beat`. |
| AC-57 | D40 : annulation → 130, message, rien d'écrit ; `close` avant `show_preview` sur les chemins normal, annulation et exception ; résultat identique avec et sans fenêtre. |

## 5. Règles normatives (MD-28..MD-30)

| Id | Règle |
|---|---|
| MD-28 | Le mot-clé `rejected` (couples `(index vidéo, début)`) est la seule voie par laquelle les exclusions atteignent le tirage ; jamais de chemin de fichier. |
| MD-29 | La fenêtre de préparation est en lecture seule, sans sous-processus ni import d'`auto_beat` ; elle ne change aucune sortie. |
| MD-30 | Annulation = chemin `KeyboardInterrupt` (130) ; fermeture de la fenêtre avant l'aperçu. |

Sécurité : aucun nouveau site `-i`, aucune dépendance, aucun sous-processus ; SEC-3, SEC-5, SEC-8 et SEC-9 restent des tests de régression. La chaîne de version n'apparaît pas dans le titre de la fenêtre.

## 6. Amendements récapitulatifs

- **D15** : le mode remplissage exclut les extraits `rejected` de l'emplacement.
- **D35** : « exclure = marquer exclu + `fill_excluded()` » reste vrai ; le remplissage ne peut plus redonner l'extrait exclu.

## 7. Réservations (dev, non bloquantes)

- **R-1** essai manuel avec un écran sur de vrais rushs (Windows) : fenêtre visible, mise à jour, annulation sans projet, fermée avant l'aperçu, « Trou restant » visible — propriétaire : opérateur ; réouverture : avant le tag `v1.5.1`.
- **R-A** la fenêtre se fige pendant les étapes synchrones — propriétaire : developer ; réouverture : si l'opérateur la juge bloquée.
- **R-2 à R-5** inchangées depuis la 1.5.0 (CVE-2025-52194 soundfile, CVE-2026-135290 OpenCV, run `.venv` Windows, sortie pytest verbatim).
- Question ouverte D-1 : « preview » pourrait aussi signifier (a) les moments d'action détectés par vidéo ou (b) la frise brute avant le tirage — à traiter en 1.5.2 si souhaité.

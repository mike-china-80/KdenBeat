# Spécification évoluée — montage_beat v1.4.0

Ce document décrit le comportement visé par la version 1.4.0. Il reprend `docs/spec-v1.3.0.md` et n'en diffère que par les sections listées ci-dessous : tout comportement non mentionné comme modifié reste celui de la v1.3.0. Comme dans la v1.3.0, ce document décrit des comportements, jamais des numéros de ligne.

Évolution v1.4.0 (demande de l'opérateur, verbatim : « je veux avoir un plus long aussi dans le panneau de preview, que le temps de capture soit beacoup plus aléatoire ; qu'on puisse choisir quand on allonge si c'est avant le début (actuel) ou après la fin (actuelle) ») : allongement d'un plan aussi possible **avant** le début de l'extrait via un sélecteur Avant/Après par carte (R5, MD-19, MD-20) ; le repli sans moment d'action du tirage de capture devient un tirage `random.uniform` dans la fenêtre de tranche faisable, reproductible par graine (R6, MD-21). Version cible v1.4.0 (MD-22).

Les mots-clés DOIT, NE DOIT PAS et PEUT sont à lire au sens de la RFC 2119.

Toutes les citations de décisions, flux et critères hérités se font **par intitulé de section** (et non par seul identifiant) : les libellés opérants sont « §2.8 Décisions de conception de l'aperçu (D1–D10) », ligne D10, de `docs/spec-v1.1.1.md` (redimensionnement = override de durée, jamais un déplacement de coupe) ; « §2.8 Décisions de conception (D1–D13) », ligne D12, de `docs/spec-v1.2.0.md` (contrat des triplets `(index, début, durée)`) ; « §2.9 Flux d'aperçu (F1–F6) », F6, de `docs/spec-v1.1.1.md` ; « §2.4 Règle d'ordre », item 4, de `docs/spec-v1.1.0.md` (tirage parmi les moments d'action, repli déterministe au début de tranche) ; « §2.9 Flux (F1–F9) » et « §2.11 Critères d'acceptation » de la v1.3.0 (F6, AC-15 et AC-16 hérités de la v1.1.1) ; et le README, section « Aperçu des plans (`--preview`) » (miroir utilisateur de `−`/`+`).

## 1. Périmètre

§1 de la v1.3.0 est inchangée (deux scripts indépendants, `preview_ui.py` et `launcher_ui.py` chargés à la demande, `project_io.py` en bibliothèque standard seule ; `import auto_beat` NE DOIT PAS importer `tkinter` ; Python ≥ 3.9 requis ; aucune dépendance tierce ajoutée).

## 2. `auto_beat.py`

### 2.4 Règle d'ordre (modifié)

- Les items 1–3 de §2.4 de la v1.1.0 sont inchangés.
- **Amendement explicite (MD-21, D20) — item 4 amendé :** les vidéos mises bout à bout forment toujours une ligne de temps découpée en autant de tranches égales que de plans, et chaque plan est tiré parmi les moments d'action de sa tranche, sans recouvrir la fin du plan précédent. **Nouveau repli :** sans moment d'action utilisable, le plan commence à un instant tiré par `random.uniform` dans la fenêtre faisable de la tranche (début de tranche jusqu'à la fin de tranche moins la durée minimale `MIN_DURATION`), ramené sur la vidéo couvrant cette tranche et borné aux limites de la source. Le repli reste un tirage du module `random` seul, donc reproductible avec `--seed` (D3, §2.7) ; le chemin `allow_fallback=False` du mode `fill` (D15) est inchangé et garde son repli déterministe au début de tranche.

### 2.7 Non-déterminisme (modifié)

§2.7 de la v1.1.0 reste valable, avec l'amendement de D20 : tous les tirages — moments d'action (`random.choice`) et repli sans candidat (`random.uniform`) — passent exclusivement par le module `random` ; avec `--seed N`, deux exécutions sur les mêmes données et la même graine choisissent les mêmes plans, repli compris.

### 2.8 Décisions de conception (D1–D20) (modifié)

D1–D17 sont celles de la v1.3.0. D18–D20 sont nouvelles :

| Id | Décision |
|---|---|
| D18 (nouveau) | **Sélecteur de direction Avant/Après par carte** (MD-19) : chaque carte de l'aperçu porte, après le bouton `+` du cluster de redimensionnement, deux boutons `Avant` / `Après` ; la direction par défaut est **Après** (comportement actuel). L'option active porte un marqueur texte (`✓ Avant` / `✓ Après`) en plus de son libellé — jamais la seule couleur (D16, WCAG 1.4.1). Quand le début atteint 0 s, un marqueur texte `(début)` est affiché sur la carte. L'ordre de tabulation par carte passe de 7 à **9 stops** : `Garder → Exclure → Remplacer → Lire → − → durée → + → Avant → Après`. Le sélecteur est désactivé sur un plan exclu (état visible par le texte). |
| D19 (nouveau) | **Allonger avant le début emprunte le contrat de triplet inchangé** (MD-20) : le contrat de retour de l'aperçu reste la liste de triplets `(index, début, durée)` de « §2.8 Décisions de conception (D1–D13) », ligne D12, de la v1.2.0 — aucune direction n'est persistée et le format du projet `.kdenlive` est inchangé. **Après** (défaut) : `début` fixe, `durée` augmente. **Avant** : `fin = début + durée` fixe, `début` diminue et `durée` augmente d'autant. L'extension Avant est plafonnée par la tête disponible `début ≥ 0` — jamais de chevauchement d'un plan gardé (règle de l'emplacement héritée de « §2.8 Décisions de conception de l'aperçu (D1–D10) », ligne D10, de la v1.1.1) — et par la même règle de slot ; l'invariant `début + durée ≤ durée source − 0,5 s` est toujours respecté. À `début == 0`, le pas partiel restant est absorbé dans la durée (clamp, aucun clic ignoré) et le marqueur `(début)` s'affiche. `−` rogne **toujours la fin**, quelle que soit la direction choisie. La direction revient à **Après** (et le `début` tiré est restauré) sur « Garder » après « Exclure », « Remplacer » et « Tout régénérer » ; une reprise de projet ouvre toujours en **Après**. |
| D20 (nouveau) | **Repli de capture aléatoire** (MD-21) : dans `pick_shot`, le repli sans moment d'action utilisable devient un tirage `random.uniform` dans la fenêtre faisable de la tranche, ramené sur la vidéo couvrant la tranche et borné aux limites de la source (`0 ≤ début`, `début + durée ≤ durée source`). Tirage au module `random` seul, reproductible avec `--seed` ; le chemin `allow_fallback=False` (mode `fill`, D15) est inchangé. `write_project` garde son `max(0, …)` sur le début comme seconde ligne de défense (réservation ITSO R-1). |

### 2.9 Flux (F1–F10) (modifié)

F1–F9 sont ceux de la v1.3.0. **F6 est amendé** et F10 est nouveau :

**F6 — Allonger / réduire un plan (amendé)**
- Inchangé : la durée effective change par pas de 0,5 s, minimum 0,5 s ; les boutons sont désactivés aux bornes et sur les plans exclus (état visible par le texte) ; « Remplacer » re-borne la durée sur la nouvelle source ; « Garder » après « Exclure » et « Tout régénérer » réinitialisent les overrides.
- **Amendement (MD-19, MD-20, D18/D19) :** la direction choisie s'applique **uniquement à `+`** : `+ Après` augmente `durée` (début fixe), borné à `max = min(slot_max, source_max)` ; `+ Avant` diminue `début` et augmente `durée` (fin fixe), borné à `max = min(slot_max, durée + début)` avec `début ≥ 0`, clamp à `début == 0` avec marqueur `(début)` et absorption du pas partiel dans la durée. `−` rogne toujours la fin. Après une extension Avant, la vignette de la carte est rechargée (le `-ss` de la miniature reflète le nouveau début). La largeur du rectangle de la timeline suit la durée effective dans les deux directions.

**F10 — Choisir la direction d'allongement (nouveau, MD-19)**
- Déclencheur : boutons `Avant` / `Après` sur une carte (D18), actifs seulement sur un plan gardé.
- Actions système : la direction courante de la carte passe à `Avant` ou `Après` ; l'option active porte le marqueur texte `✓` ; le marqueur `(début)` apparaît quand `début == 0`. La direction n'est pas persistée : elle revient à `Après` sur « Garder » après « Exclure », « Remplacer », « Tout régénérer » et à l'ouverture d'une reprise (D19).
- État résultant : la prochaine pression sur `+` allonge dans la direction choisie selon F6 amendé ; rien n'est écrit.
- Surface atteignable : fenêtre d'aperçu (cartes des plans).

Libellés français ajoutés : `Avant`, `Après`, `✓ Avant`, `✓ Après`, `(début)`.

### 2.11 Critères d'acceptation (AC-1..AC-33, AC-UX, AC-UI) (modifié)

AC-1..AC-27, AC-UX-fill, AC-UX-transitions et AC-UI-1..AC-UI-8 restent valables tels quels (la numérotation est étendue, jamais renumérotée). Nouveaux critères :

| Id | Critère (contrôle testable) |
|---|---|
| AC-28 | Sélecteur de direction (D18) : présent après `+` sur chaque carte ; défaut **Après** ; l'option active porte `✓ Avant` / `✓ Après` ; ordre de tabulation de 9 stops par carte ; sélecteur désactivé (texte) sur un plan exclu. |
| AC-29 | Sémantique de mutation (D19, F6 amendé) : `+ Après` → `début` fixe, `durée` +0,5 s ; `+ Avant` → `fin` fixe, `début` −0,5 s et `durée` +0,5 s ; clamp à `début == 0` avec marqueur `(début)` et absorption du pas partiel dans `durée` ; `−` rogne toujours la fin. |
| AC-30 | Plafonds dépendants de la direction (F6 amendé) : `+ Après` borné à `min(slot_max, source_max)` ; `+ Avant` borné à `min(slot_max, durée + début)` ; invariant `début + durée ≤ durée source − 0,5 s` ; aucun chevauchement d'un plan gardé. |
| AC-31 | Contrat et réinitialisation (D19) : Confirmer émet le triplet `(index, début, durée)` déplacé après une extension Avant ; la direction revient à `Après` (début tiré restauré) sur « Garder » après « Exclure », « Remplacer », « Tout régénérer » ; la reprise ouvre en `Après` ; aucune direction persistée dans le `.kdenlive`. |
| AC-32 | Repli de capture (D20) : sans moment d'action utilisable, `début` est un tirage `random.uniform` dans la fenêtre faisable de la tranche ; sur un grand nombre de tirages, `0 ≤ début` et `début + durée ≤ durée source` ; ramené sur la vidéo couvrant la tranche. |
| AC-33 | Reproductibilité et non-régression (D20) : même graine → mêmes débuts de repli ; le chemin `allow_fallback=False` (mode `fill`, D15) est inchangé ; `write_project` clamp `début ≥ 0` avec un triplet étendu Avant, sans chevauchement. |
| AC-UI-9 | Chaque carte affiche le sélecteur `Avant`/`Après` après `+` ; l'option active porte le marqueur texte `✓`. |
| AC-UI-10 | Le marqueur `(début)` est affiché quand `début == 0`. |
| AC-UI-11 | L'ordre de tabulation par carte fait 9 stops : `Garder → Exclure → Remplacer → Lire → − → durée → + → Avant → Après`. |
| AC-UI-12 | Le sélecteur Avant/Après est désactivé sur un plan exclu, état visible par le texte. |
| AC-UI-13 | La vignette est rechargée après une extension Avant (`-ss` = nouveau début). |
| AC-UI-14 | Les infobulles des boutons `Avant`/`Après` portent un texte explicite (jamais la seule couleur pour l'état actif). |

Nouveaux contrôles d'acceptation du lot :

| Id | Contrôle |
|---|---|
| AC-P15 | La direction d'allongement est utilisable et lisible : AC-28, AC-29, AC-30, AC-31, AC-UI-9..AC-UI-14. |
| AC-P16 | Le repli de capture est aléatoire, borné et reproductible : AC-32, AC-33. |

### 2.12 Correspondance AC → AC-P (étendue)

La correspondance de la v1.3.0 (AC-1..AC-27, AC-UX, AC-UI → AC-P1..AC-P14) est inchangée et étendue :

| Critère | Contrôle |
|---|---|
| AC-28 | AC-P15 |
| AC-29 | AC-P15 |
| AC-30 | AC-P15 |
| AC-31 | AC-P15 |
| AC-32 | AC-P16 |
| AC-33 | AC-P16 |
| AC-UI-9..AC-UI-14 | AC-P15 |

### 2.13 Règles normatives épinglées (MD-1..MD-22) (modifié)

MD-1..MD-18 de la v1.3.0 restent valables. Nouvelles règles épinglées :

| Id | Règle | Contrôle |
|---|---|---|
| MD-19 | Chaque carte de l'aperçu DOIT porter un sélecteur `Avant`/`Après` après `+`, défaut **Après**, marqueur texte `✓` sur l'option active, marqueur `(début)` à `début == 0`, 9 stops de tabulation par carte, sélecteur désactivé (texte) si exclu (D18, WCAG 1.4.1). | AC-28, AC-UI-9..AC-UI-12, AC-UI-14 |
| MD-20 | L'extension **Avant** DOIT emprunter le contrat de triplet `(index, début, durée)` inchangé : `fin` fixe, `début ↓`, `durée ↑`, plafonné à `début ≥ 0` et `min(slot_max, durée + début)` ; `−` rogne toujours la fin ; la direction revient à `Après` (début tiré restauré) sur « Garder » après « Exclure », « Remplacer », « Tout régénérer » et en reprise ; aucune direction persistée (D19). | AC-29, AC-30, AC-31 |
| MD-21 | Le repli sans moment d'action de `pick_shot` DOIT être un tirage `random.uniform` dans la fenêtre faisable de la tranche, module `random` seul, reproductible par `--seed`, borné à la source ; `allow_fallback=False` (mode `fill`, D15) inchangé (D20). Réservation ITSO R-2 : tirages au module `random` uniquement. | AC-32, AC-33 |
| MD-22 | La version cible est v1.4.0 (bump mineur semver : nouvelle capacité visible ; provisoire tant que l'opérateur ne confirme pas). | — |

### 2.14 Règles de sécurité normatives (SEC-1..SEC-7) (inchangé)

SEC-1..SEC-7 de la v1.3.0 restent valables sans amendement : aucun nouveau site `-i` n'est ajouté (la miniature rechargée après extension Avant réutilise le site `extract_thumbnail` de SEC-3), les tirages passent par le module `random` (réservation ITSO R-2), et le clamp `début ≥ 0` de `write_project` reste la seconde ligne de défense derrière le clamp de l'aperçu (réservation ITSO R-1).

## 3. `retag_date.py`

Inchangé en v1.4.0 (§3 de la v1.1.0).

## 4. Ce que ce document ne couvre pas (modifié)

- §4 de la v1.3.0 reste valable, avec deux précisions : (a) **rythme inchangé** — les positions des plans restent calées sur la grille de beats (ligne D10 de « §2.8 Décisions de conception de l'aperçu (D1–D10) » de la v1.1.1) ; le tirage du temps de capture dans la tranche gagne un repli plus aléatoire (D20), sans toucher à la grille ; (b) **redimensionnement directionnel** — le cluster `−`/`+` gagne la direction Avant/Après (D18/D19), le pas de 0,5 s, le minimum 0,5 s et l'interdiction de déborder sur un plan gardé restent inchangés (README, « Aperçu des plans (`--preview`) »).
- Le reste de §4 de la v1.3.0 est inchangé : `retag_date.py` inchangé, pas de changement du format de document Kdenlive, aucune nouvelle dépendance tierce à l'exécution, le projet `.kdenlive` reste le seul fichier de persistance.

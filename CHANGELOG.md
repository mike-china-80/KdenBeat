# Changelog

Toutes les évolutions notables de montage_beat sont notées ici.

## [1.6.0]

Développée hors ACP, avec revues UX et UI : à vérifier.

### Ajouté
- Lecteur intégré ouvert par « Lire » : lecture du rush original, choix de la partie retenue sur la vidéo complète, musique du montage ou son du rush, vitesses 0,25× à 1× (`player_ui.py`).
- Durée moyenne d'un plan : `-l/--shot-length`, champ du lanceur, « Redécouper » dans l'aperçu ; enregistrée dans le projet.

### Corrigé
- « Annuler » n'est plus poussé hors de la fenêtre de préparation pendant l'analyse des vidéos.
- « Annuler » dans l'aperçu demande confirmation quand des réglages seraient perdus.
- « Garder » sur un plan déjà gardé ne remet plus ses réglages à zéro.
- La fenêtre de préparation s'affiche aussi pendant la réanalyse (morceau ajouté, redécoupage).

- Spécification : [version 1.6.0](docs/spec-v1.6.0.md), note de tâche [v1.6.0](docs/tasks/v1.6.0.md), note de release [v1.6.0](docs/releases/v1.6.0.md).

## [1.5.2]

Hotfix développé hors ACP : à vérifier.

### Corrigé
- Un plan exclu est remplacé même sans moment d'action disponible : l'extrait est alors tiré entre les deux plans voisins (D41). En 1.5.1 l'emplacement restait le plus souvent vide.
- Un extrait qui chevauche un extrait exclu n'est plus proposé.
- Exclure un plan ne remplit plus les emplacements exclus auparavant.

- Spécification : [version 1.5.2](docs/spec-v1.5.2.md), note de tâche [v1.5.2](docs/tasks/v1.5.2.md), note de release [v1.5.2](docs/releases/v1.5.2.md).

## [1.5.1]

### Corrigé
- L'exclusion d'un plan fonctionne de nouveau : le remplissage automatique ne retire plus le même extrait (`(index vidéo, début)`) de l'emplacement exclu. Les extraits exclus sont transmis à `fill_shots`/`pick_shot`/`reroll_shot` par le mot-clé `rejected` ; s'il n'y a aucun autre extrait, l'emplacement reste exclu avec le message « Trou restant » (D37, MD-28, AC-53/AC-54).

### Ajouté
- Fenêtre de progression en lecture seule « Préparation du montage » entre le lanceur et l'aperçu : quatre étapes, compteur de vidéos analysées, bouton « Annuler » (Escape, Entrée et fermeture équivalents ; code 130, aucun projet écrit). Affichée seulement en mode aperçu avec un écran ; la ligne de commande sans écran est inchangée (D38–D40, AC-55..AC-57, MD-29/MD-30).
- Trois messages d'état pour l'exclusion (remplacé, aucun autre plan disponible, sélection déjà complète), sur leur propre ligne qui se replie.
- Spécification : [version 1.5.1](docs/spec-v1.5.1.md) (delta sur la 1.5.0), note de tâche [v1.5.1](docs/tasks/v1.5.1.md) et note de release [v1.5.1](docs/releases/v1.5.1.md).

### Modifié
- `VERSION` passe à **v1.5.1** ; le README décrit l'exclusion et la fenêtre de préparation, et la version actuelle pointe vers la spécification 1.5.1.

## [1.5.0]

### Ajouté
- `-v`/`--version` : affiche `montage_beat v1.5.0` (version lue à l'exécution dans le fichier `VERSION`) sur une seule ligne de stdout et sort avec le code 0, avant tout autre traitement ; le census `--help` passe à **huit** options (AC-13/AC-18 amendés, MD-23/MD-24).
- Bouton « À propos » dans le lanceur et dans l'aperçu, placé après « Annuler » : affiche la version lue dans `VERSION` (MD-25) ; l'ordre de tabulation du lanceur passe à 13 slots (D13 amendé).
- Réallocation sans trou à l'exclusion d'un plan : le temps de l'emplacement exclu est recouvert par le plan placé précédent (ou le premier plan gardé est étiré jusqu'à la position 0), borné aux images de la source — aucun `<blank>` n'est écrit sur la piste V1 quand au moins un plan est gardé (MD-27, AC-44/AC-47).
- « Confirmer » avec un trou restant propose désormais deux choix (combler puis écrire / Annuler, Annuler par défaut) ; si la couverture reste impossible, le message « Couverture impossible : … » s'affiche et l'écriture est bloquée (D31/AC-46 amendés).
- Recheck de la v1.4.1 : la checklist §6 de la [spécification 1.4.1](docs/spec-v1.4.1.md) est soldée avec les preuves enregistrées (run 87c7178fd4ce, voir [docs/tasks/v1.5.0.md](docs/tasks/v1.5.0.md)).
- Spécification : [version 1.5.0](docs/spec-v1.5.0.md) (delta sur la 1.4.1 ; D33–D36, AC-48..AC-52, MD-23..MD-27, SEC-8..SEC-10).
- Documentation : note de tâche [v1.5.0](docs/tasks/v1.5.0.md) et note de release [v1.5.0](docs/releases/v1.5.0.md).

### Corrigé
- Trois exclusions successives d'un même emplacement ne déclenchent plus l'absorption du plan précédent ni la réinitialisation des exclusions : chaque exclusion marque le plan exclu et déclenche le remplissage automatique de l'emplacement (D24/AC-38 amendés, MD-26).

### Modifié
- `VERSION` passe à **v1.5.0** ; le README documente `-v`/`--version` et le bouton « À propos », et la version actuelle pointe vers la spécification 1.5.0.

## [1.4.1]

> Développée en dehors d'ACP : vérifications à faire, voir [la spécification](docs/spec-v1.4.1.md), §6.

### Ajouté
- Aperçu : barres rouges et blocs déplaçables à la souris, `+` sur les plans raccourcis, molette pour faire défiler la frise, question avant d'écrire un montage troué.
- Plusieurs morceaux : `-m` peut être répété, et l'aperçu propose « Ajouter un morceau… ».
- Aperçu : boutons ◀ ▶ pour décaler un extrait, « Combler les trous », retrait d'un plan à la troisième exclusion, « + » dans les trous de la frise, échange de blocs par glisser-déposer, zoom et ascenseur horizontal, ouverture en plein écran.

### Corrigé
- L'aperçu reçoit les vraies transitions (la frise n'affichait que des coupes franches).
- Le message « Trou restant » est recalculé après chaque modification.
- Plus de chevauchement de plans après un déplacement de barre ; plus de trous d'une image dus à l'arrondi.

## [1.4.0]

### Ajouté
- Aperçu : sélecteur de direction **Avant** / **Après** par carte, placé après le bouton `+` (D18, MD-19) : allonger un plan peut désormais se faire **avant le début** de l'extrait (fin fixe, début reculé, durée augmentée d'autant) ou **après la fin** (comportement par défaut, inchangé). L'option active porte un marqueur texte (`✓ Avant` / `✓ Après`), jamais la seule couleur (D16/WCAG 1.4.1) ; un marqueur `(début)` s'affiche quand le début atteint 0 s (le pas partiel restant est absorbé dans la durée, aucun clic ignoré) ; l'ordre de tabulation passe à **9 stops** par carte (`Garder → Exclure → Remplacer → Lire → − → durée → + → Avant → Après`) ; le sélecteur est désactivé sur un plan exclu (état visible par le texte) ; la vignette est rechargée après une extension Avant. **−** rogne toujours la fin, quelle que soit la direction ; la direction revient à **Après** (début tiré restauré) sur « Garder » après « Exclure », « Remplacer », « Tout régénérer » et à l'ouverture d'une reprise (D19, MD-20). Le contrat de confirmation reste le triplet `(index, début, durée)` inchangé — aucune direction n'est persistée dans le `.kdenlive`.
- Tirage de capture beaucoup plus aléatoire (D20, MD-21) : quand aucun moment d'action ne convient dans une tranche, le début du plan est tiré par `random.uniform` dans la fenêtre faisable de la tranche, ramené sur la vidéo couvrant la tranche et borné aux limites de la source. Tous les tirages passent par le module `random` seul, donc reproductibles avec `--seed` ; le chemin `allow_fallback=False` du mode `fill` (D15) est inchangé.
- Reprise : les triplets étendus en Avant survivent à la reprise en lecture seule (recalcul des coupes et transitions, aucune réécriture du projet source, aucun chevauchement d'un plan gardé) — AC-31/AC-33.
- Spécification : [version 1.4.0](docs/spec-v1.4.0.md) (delta sur la 1.3.0 ; D18–D20, F10, AC-28..AC-33, AC-UI-9..AC-UI-14, MD-19..MD-22).
- Documentation : notes de tâches [P2-preview-direction](docs/tasks/P2-preview-direction.md), [P3-random-capture](docs/tasks/P3-random-capture.md), [P4-resume-roundtrip](docs/tasks/P4-resume-roundtrip.md), registre des décisions [run-800f3a7f7020](docs/tasks/run-800f3a7f7020-decisions.md) et note de release [v1.4.0](docs/releases/v1.4.0.md).

### Modifié
- `VERSION` passe à **v1.4.0** ; le README, section « Aperçu des plans (`--preview`) », documente le sélecteur Avant/Après et la version actuelle pointe vers la spécification 1.4.0.

## [1.3.0]

### Ajouté
- **Reprise sans saisir ni dossier ni musique** (`-r` seul) : la musique est restaurée du projet (`chain_music`) et le dossier des rushs est dérivé du parent commun des vidéos du projet (repli sur le dossier du fichier `.kdenlive`, échec fail-closed E9) — SEC-6. L'option `-d` passe à un sentinelle `None` avec un texte d'aide explicite ; le census `--help` reste exactement sept options (AC-22).
- Lanceur : « Lancer » devient lançable avec seulement un projet repris valide (C-R1/C-R4 conditionnels, les réengager en vidant la reprise) ; champs dossier et musique pré-remplis en lecture seule avec « repris du projet » dans les légendes ; trois nouveaux états L11–L13 (dossier dérivé absent, sans vidéo utilisable, aucune correspondance de catalogue) — quatorze états au total.
- Aperçu : **tous les plans gardés par défaut**, l'exclusion est l'exception ; après une exclusion, un remplissage automatique des seuls slots exclus atteint la longueur de la chanson quand c'est possible (règle d'arrêt déterministe, jamais de remplissage à l'ouverture d'un aperçu repris) ; les plans nouvellement générés sont eux-mêmes excluables ; « Tout régénérer » demande une confirmation (second clic dans les 5 s).
- Aperçu : l'état actif de **Garder**/**Exclure** est lisible sur le bouton même (`✓`/`✗`) et sur la timeline (`{n}✓`/`{n}✗`), jamais par la seule couleur.
- Aperçu : marqueurs de transition **C** (coupe sèche), **F** (fondu court 0,2 s / long 0,6 s), **B** (balayage 0,3 s) dans une bande de slack étiquetée autour de chaque coupe, avec légende ; le placement de chaque transition peut glisser dans sa bande (± la moitié de sa durée) — le timing entre transitions n'est pas strict, les plans restent calés sur la grille de beats.
- Spécification : [version 1.3.0](docs/spec-v1.3.0.md) (delta sur la 1.2.0 ; AC-22..AC-27, SEC-6, SEC-7, D14–D17).

### Modifié
- `python auto_beat.py --help` liste toujours exactement `-h`, `-d/--dir`, `-m/--music`, `-o/--output`, `--seed`, `-p/--preview` et `-r/--resume` ; seule la valeur par défaut affichée de `-d` change (dossier dérivé de la reprise avec `-r`, dossier de travail sinon).

### Corrigé
- Sécurité (B-1) : `-protocol_whitelist file,pipe` placé **immédiatement avant** chaque `-i` ffmpeg/ffplay, aux cinq sites (`read_keyframes`, `creation_date`, `extract_thumbnail`, `write_excerpt`, `playback_command`), avec test de régression positionnel à plante jumelle.
- Sécurité (B-2, SEC-5) : un `-o` relatif qui se résout hors du dossier des vidéos choisi **ou dérivé** (par exemple avec `..`) est rejeté avant toute écriture ; un `-o` absolu reste accepté.
- Hygiène (F-5) : `requirements.txt` ré-encodé en UTF-8 sans BOM, fins de ligne LF, contenu identique (27 dépendances épinglées).

## [1.2.0]

### Ajouté
- Fenêtre lanceur « Lancer un montage » ouverte par défaut quand `python auto_beat.py` est lancé **sans aucun argument** : dossier (texte + « Parcourir… »), musique (texte + « Parcourir… »), « Reprendre un projet existant », tirage « Aléatoire » avec « Graine » optionnelle, « Aperçu avant écriture » cochée par défaut, boutons « Lancer » / « Annuler ». Tout argument explicite conserve le comportement CLI de la 1.1.1 ; sans affichage ni `tkinter`, repli sur le run CLI par défaut avec une notice anglaise (jamais le code 3 dans ce cas).
- Option `-r`/`--resume PROJECT` : reprise en **lecture seule** d'un projet `.kdenlive` existant — plans `(index, début, durée)`, statuts gardé/exclu et musique restaurés, coupes et transitions recalculées ; l'aperçu s'ouvre pré-rempli quand il est actif ; Confirmer écrit une **nouvelle** version `_vNN`, le projet source n'est jamais modifié. Projet illisible ou invalide : message anglais, code 0 sans aperçu / 2 avec aperçu, rien d'écrit, aucune trace.
- Nouveaux modules : `launcher_ui.py` (tkinter, chargé seulement sans argument) et `project_io.py` (bibliothèque standard seule, parseur de reprise).
- Spécification : [version 1.2.0](docs/spec-v1.2.0.md) (delta sur la 1.1.1 ; AC-13 amendé pour lister aussi `-r/--resume`).

### Modifié
- `python auto_beat.py --help` liste désormais exactement `-h`, `-d/--dir`, `-m/--music`, `-o/--output`, `--seed`, `-p/--preview` et `-r/--resume` — une seule option ajoutée, aucune retirée.
- Sécurité de la reprise : rejet fail-closed de tout DOCTYPE/ENTITY avec plafond de taille, ressources relues validées (chemin absolu, existant, extension média, aucun scheme), `-protocol_whitelist file,pipe` sur chaque `-i` ffmpeg, composants de chemin dérivés du XML réduits au basename, sortie de reprise cantonnée au dossier des vidéos choisi sauf `-o` complet explicite.

## [1.1.1]

### Corrigé
- Interruption (Ctrl+C) pendant l'analyse parallèle des vidéos : les tâches en attente sont annulées, le pool s'arrête sans attendre (`shutdown(wait=False, cancel_futures=True)`), aucun fichier projet n'est écrit, un message anglais est affiché et le script se termine avec le code **130** (précédemment, l'arrêt pouvait rester bloqué dans `shutdown(wait=True)`).
- Écriture du projet rendue atomique (fichier temporaire dans le même dossier, puis remplacement) : une interruption pendant l'écriture ne laisse aucun fichier `.kdenlive` incomplet. Un projet existant n'est toujours jamais écrasé.
- La longueur des clips est bornée à la durée de la vidéo source dans le projet écrit (seul le début était borné auparavant).

### Ajouté
- Aperçu (`--preview`) : bouton **Lire**/**Arrêter** par plan, qui joue exactement l'extrait `[entrée, entrée + durée]` avec `ffplay` (ou, à défaut, une copie temporaire lue par le lecteur du système) ; **Lecture indisponible** si aucun lecteur n'existe. Fonctionne aussi sur un plan exclu, une seule lecture à la fois, et le son est celui de la vidéo source (pas celui de la musique).
- Aperçu : boutons **−** et **+** autour de la durée de chaque plan pour allonger/réduire le plan par pas de 0,5 s (minimum 0,5 s) ; **Remplacer** re-borne la durée sur la nouvelle source, **Garder** après **Exclure** et **Tout régénérer** réinitialisent les durées.
- Spécification : [version 1.1.1](docs/spec-v1.1.1.md) (delta sur la 1.1.0).

### Modifié
- Teardown de l'aperçu sans blocage : vignettes chargées par sondage (jamais d'attente bloquante sur le fil de l'interface), arrêt des lecteurs, `shutdown(wait=False, cancel_futures=True)` puis suppression du dossier temporaire, y compris sur Ctrl+C pendant l'aperçu.
- Python ≥ 3.9 requis (`cancel_futures`) ; une boucle d'annulation de secours garde le code 3.8 fonctionnel.

## [1.1.0]

### Ajouté
- Option `-p`/`--preview` de `auto_beat.py` : fenêtre d'aperçu (tkinter) des plans sélectionnés, avec Garder, Exclure, Remplacer, Tout régénérer, Confirmer et Annuler. Rien n'est écrit avant la confirmation.
- Option `--seed` de `auto_beat.py` : graine entière qui rend la sélection des plans reproductible. Sans graine, le tirage reste aléatoire.
- Module `preview_ui.py`, chargé seulement avec `--preview`.
- Spécifications : [version actuelle 1.0.0](docs/spec-v1.0.0-current.md) et [version 1.1.0](docs/spec-v1.1.0.md).

### Modifié
- Le pipeline de `auto_beat.py` est séparé en étapes réutilisables par l'aperçu. Sans `--preview` ni `--seed`, le comportement est celui de la 1.0.0.
- Avec `--preview`, les erreurs d'entrée douces sortent avec le code 2 ; l'absence d'affichage ou de `tkinter` donne le code 3.

## [1.0.0]

Version de référence : `auto_beat.py` (montage automatique sur le rythme, projets `.kdenlive` versionnés) et `retag_date.py`. Voir [docs/spec-v1.0.0-current.md](docs/spec-v1.0.0-current.md).

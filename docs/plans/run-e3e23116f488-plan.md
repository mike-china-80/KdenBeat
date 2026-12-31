# Plan of run e3e23116f488

Written by the orchestration console from the `plan-review` step (passed), phase dev.

## Request

je voudrais ajouter un preview des scénes selectioné dans une interface que je te laisse choissir et pouvoir lancer selectionner la commande de l'interface aussi.

Commence par écrire les spec actuelle et ensuite fait les évoluée pour la version 1.1.0

## Plan

# Plan: montage_beat v1.1.0, aperçu des scènes et commande de lancement (plan-review, run e3e23116f488)

Branche `task/v1.1.0`, phase dev. Cette étape est en lecture seule. Le mode plan interdit les écritures et les commits, donc aucun fichier du projet n'a changé et l'arbre de travail est propre (`git status` vide). Je n'ai pas pu écrire le fichier de décisions ni committer. Le message que vous lisez sert de fichier de plan.

J'ai relu le brouillon `docs/plans/run-e3e23116f488-plan.md` et je le reprends tel quel, sans le reconstruire. J'ai revérifié les références de code dans `auto_beat.py`: `choose_shots` (l.141), `write_project` (l.197), `generate_kdenlive` (l.341) et `main` (l.379) sont aux lignes annoncées. Les lignes sont données pour s'orienter. Les specs figent des comportements, pas des numéros de ligne. Les consultations déjà enregistrées dans `docs/tasks/run-e3e23116f488-decisions.md` couvrent toutes les questions de cette revue, donc je n'ai lancé aucun sous-agent.

## Request

Demande de l'opérateur, en français et mot pour mot: « je voudrais ajouter un preview des scénes selectioné dans une interface que je te laisse choissir et pouvoir lancer selectionner la commande de l'interface aussi. Commence par écrire les spec actuelle et ensuite fait les évoluée pour la version 1.1.0 »

Le plan livre quatre incréments, l'un après l'autre. Aucun n'est reporté ni exclu.
1. Écrire d'abord les specs actuelles (P1-spec-current).
2. Écrire les specs évoluées v1.1.0 (P2-spec-v1.1.0).
3. Ajouter l'aperçu des scènes dans une interface choisie (P3, P4, P5).
4. Ajouter la commande de lancement de cette interface (P3, P4, P6).

## Review outcome of this step

| Check | Result |
|---|---|
| R-OG-81.2 task declaration | PASS. Il y a exactement un bloc `acp-tasks` JSON. Les six tâches portent `id`, `depends_on` et `files`, et chaque dépendance se résout. Six sections de prose sont titrées par un id de tâche, chacune couverte par une tâche déclarée. La section « Shared files that force serial work » nomme `auto_beat.py`. |
| UX Analyst vs task scope | MATCH. F1–F4, `-p/--preview`, `--seed`, E1–E7, les actions de sélection et l'ordre specs d'abord couvrent les quatre éléments de la demande. |
| UI Designer vs task scope and code | MATCH. Le wireframe, la timeline, les vignettes 160×90 et Garder/Exclure/Remplacer correspondent à D1, D2, D5 et D7. `len(shots)==len(cuts)-1` tient. |
| Code references | Revérifiées, voir ci-dessus. |
| Disagreements | Aucun ne subsiste. D1 est réconcilié sur tkinter. La piste « vidéo rendue » notée par team_lead est rejetée. |
| Lessons section | Présente, voir plus bas. |
| Models | claude/sonnet: analyst, architect, documentalist, itso, spec_specialist, team_lead, ui_designer, ux_analyst. vibe/mistral-large-4-0: dba_dwh_specialist, developer, operator_delegate, tester. La console lance un agent par tentative, donc la paire est transmise et non imposée. |

## Reconnaissance

Clauses de spec et sources:
- **`README.md`** (français, environ 118 lignes) est la spec utilisateur de fait.
  - §1: installation de Kdenlive sous Windows 11.
  - §2: configuration GPU/IA.
  - §3: « Préparation & Utilisation de `auto_beat.py` ». Il contient le tableau des paramètres `-d/--dir`, `-m/--music`, `-o/--output`, leurs défauts, les sorties versionnées `montage_ski_beat_vXX.kdenlive`, le `-o` relatif ancré à `--dir` et l'absence d'écrasement.
  - §4: import et rendu dans Kdenlive, avec l'avertissement de ne jamais exporter de MP4 dans le dossier des rushs.
- **`auto_beat.py`** (environ 391 lignes). Les fonctions que la demande touche:
  - `main()` (l.379): argparse avec `-d/-m/-o`.
  - `generate_kdenlive()` (l.341):
    - liste les `*.MP4` et `*.mp4` du premier niveau;
    - trie avec `chronological_key`, `creation_date` et `gopro_sort_key`;
    - lance `analyze_beats`;
    - lance `find_action_moments` et `read_keyframes` dans un ThreadPoolExecutor;
    - ne garde au catalogue que les vidéos de plus de 3 s (l.371).
  - `choose_transitions`.
  - `choose_shots(catalog, shot_durations)` (l.141). Elle utilise `random.choice` sans graine (l.165) et est appelée dans `write_project` (l.253).
  - `output_path_for` et `next_output_path`: versionnage et non-écrasement.
  - `write_project` (l.197): écrit le XML MLT/Kdenlive avec `open(..., "x")` (l.338). `kdenlive:docproperties.version = "1.1"` est le format de document, pas la version du logiciel.
- **`retag_date.py`** (environ 175 lignes) n'est pas touché. Son motif aperçu par défaut puis `--apply` est le précédent UX de la maison.
- **`requirements.txt`** est entièrement figé et ne contient ni GUI ni framework de test. `.gitignore` ignore `__pycache__/`, `.venv/`, `*.mp3`, `.idea/` et `*.iml`.
- **Faits utiles aux étapes suivantes:**
  - Le worktree ne contient ni fichier de spec, ni `tests/`, ni `CHANGELOG.md`, ni `AGENTS.md`, ni chaîne de version logicielle.
  - `docs/` ne contient que `plans/` et `tasks/`.
  - `FFMPEG` et `LUMAS` se résolvent par `shutil.which`, avec un repli sur le bundle Kdenlive.
  - Les scènes sélectionnées n'existent qu'en mémoire, dans une liste locale de `write_project`.
  - `len(shots) == len(cuts)-1` tient exactement.
  - Les appels subprocess sont déjà en forme de liste, sans shell.

## Lessons from earlier reviews

Cinq classes d'erreurs de runs refusés précédemment s'appliquent ici. Chacune a une règle et un contrôle d'acceptation qui l'évite dès le premier incrément.

1. **Implémenté mais jamais relié à une surface visible de l'opérateur** (R-OG-70: `explain_difference` était testée unitairement mais jamais appelée).
   - Règle: toute fonctionnalité doit être atteignable de bout en bout depuis la CLI ou l'UI.
   - Contrôle AC-T2: `python auto_beat.py --preview …` est exécuté comme sous-processus sur une vraie génération. Des tests limités aux internes ne suffisent pas.
2. **Enregistrements annonçant des tests non exécutés, ou des chiffres non reproductibles** (notes VERIFY et de version contradictoires, cause d'échec erronée, comptes saisis à la main).
   - Règle: régénérer chaque compte de tests et chaque chiffre en lançant la suite, et consigner la commande exacte. Ne jamais taper un chiffre à la main. Vérifier la cause de tout échec avant de l'enregistrer.
   - Contrôle AC-T1: les comptes dans les docs viennent d'une sortie de run collée. Un environnement de test hermétique ne doit pas masquer des paquets installés comme pytest.
3. **Phrases de documentation divergentes de l'arbre** (comptes faux, références de ligne périmées, affirmations que l'arbre contredit).
   - Règle: recouper chaque nombre et chaque affirmation des specs et du README avec les constantes du code. Les specs figent des comportements, pas des numéros de ligne.
   - Contrôles AC-S1, AC-S2 et AC-S3: les tableaux CLI des specs sont comparés à `--help`, les paramètres au bloc `CONFIGURATION`, et le fichier de spec est parcouru pour y trouver mot pour mot F1–F4, E1–E7 et la table de correspondance.
4. **Tests de surface servie manquants** (R-OG-82.x).
   - Règle: les tests couvrent la surface servie (appel CLI en sous-processus et `--help`), pas seulement les internes.
   - Contrôle AC-T2.
5. **Données privées dans les fichiers de plan et d'enregistrement** (un nom d'utilisateur est apparu dans un plan précédent).
   - Règle: aucun nom d'utilisateur, e-mail ni chemin personnel absolu dans les specs, le README, le CHANGELOG ou les notes.
   - Contrôle AC-D1: chercher dans les docs livrées le nom du compte et l'e-mail.

## Scope

In scope:
1. `docs/spec-v1.0.0-current.md`, les specs actuelles, écrites en premier.
2. `docs/spec-v1.1.0.md`, les specs évoluées.
3. Un refactor de `auto_beat.py`: sortir la planification des plans de `write_project`, ajouter `--seed`, ajouter `-p/--preview`.
4. Un nouveau `preview_ui.py`: une fenêtre tkinter montrant les scènes sélectionnées avec vignettes et Garder, Exclure, Remplacer, Confirmer et Annuler.
5. Une suite pytest pour les fonctions pures et la surface CLI.
6. Une section README et `CHANGELOG.md`.

Out of scope:
- Les changements des algorithmes de beats et de transitions.
- `retag_date.py`.
- Le format de document MLT/Kdenlive.
- De nouvelles dépendances d'exécution tierces.
- L'accès distant ou multi-utilisateur.
- Un JSON de persistance de la sélection (reporté).
- La sélection de la commande de lecture dans l'UI (`--player`).

## Decisions (material)

- **D1: l'interface est une fenêtre tkinter (stdlib).**
  - L'opérateur a délégué le choix.
  - Elle n'ajoute aucune dépendance et fournit une vraie interface à lancer.
  - Rejetés: une UI web locale, une vidéo rendue ou une planche-contact, et Kdenlive comme aperçu.
- **D2: la commande de lancement est le drapeau `-p`/`--preview`** de l'argparse existant de `auto_beat.py`, combinable avec `-d/-m/-o`.
  - Il n'y a pas de sous-commande, donc la compatibilité descendante est préservée et le défaut sans interface est inchangé.
  - C'est la lecture prudente et réversible de « lancer/sélectionner la commande de l'interface ». La lecture `--player` dans l'UI est hors v1.1.0.
- **D3: `--seed N` est optionnel.**
  - Il initialise `random` avant la planification des plans. Le défaut `None` garde le comportement aléatoire de la v1.0.
  - La graine utilisée est écrite dans le journal, pour que l'aperçu et le projet écrit coïncident.
- **D4: documentation.**
  - `docs/spec-v1.0.0-current.md` vient d'abord, puis `docs/spec-v1.1.0.md`, tous deux en français comme le README. L'aide CLI reste en anglais.
  - `CHANGELOG.md` ancre « v1.0.0 = HEAD actuel », pour ne jamais confondre le format de document « 1.1 » avec le logiciel v1.1.0.
  - La numérotation `_vNN` des sorties reste indépendante de la version du logiciel.
- **D5: l'aperçu n'est pas destructif.**
  - Rien n'est écrit avant Confirmer.
  - Les vignettes vont dans `tempfile.mkdtemp`, jamais dans le dossier des rushs.
  - L'écriture du projet garde le mode `"x"` et le versionnage `_vNN`.
- **D6: tests.** pytest est une dépendance de développement uniquement, dans un nouveau `requirements-dev.txt`. `requirements.txt` est inchangé.
- **D7: codes de sortie du chemin d'aperçu.**

  | Code | Sens |
  |---|---|
  | 0 | Succès ou annulation |
  | 1 | Échec dur d'analyse (catalogue vide ou zéro coupe) |
  | 2 | Erreurs d'entrée douces (dossier, musique, vidéos ou ffmpeg manquants; argparse) |
  | 3 | Pas d'affichage ou pas de tkinter |

  Le comportement de sortie du chemin sans interface est inchangé.

## Task order, ownership and the acp-tasks block

```acp-tasks
{
  "tasks": [
    {
      "id": "P1-spec-current",
      "depends_on": [],
      "files": ["docs/spec-v1.0.0-current.md"]
    },
    {
      "id": "P2-spec-v1.1.0",
      "depends_on": ["P1-spec-current"],
      "files": ["docs/spec-v1.1.0.md"]
    },
    {
      "id": "P3-core-refactor",
      "depends_on": ["P2-spec-v1.1.0"],
      "files": ["auto_beat.py"]
    },
    {
      "id": "P4-preview-ui",
      "depends_on": ["P3-core-refactor"],
      "files": ["preview_ui.py", "auto_beat.py"]
    },
    {
      "id": "P5-tests",
      "depends_on": ["P4-preview-ui"],
      "files": ["tests/test_auto_beat.py", "tests/test_preview_ui.py", "requirements-dev.txt"]
    },
    {
      "id": "P6-docs-readme",
      "depends_on": ["P2-spec-v1.1.0", "P4-preview-ui"],
      "files": ["README.md", "CHANGELOG.md"]
    }
  ]
}
```

### P1-spec-current: écrire les specs actuelles (v1.0.0)
Owner: spec_specialist et documentalist (claude/sonnet).
- Écrire `docs/spec-v1.0.0-current.md`, qui décrit seulement le comportement observable aujourd'hui. Ne pas y mettre de contenu de la nouvelle fonctionnalité.
- Couvrir les tableaux CLI des deux scripts.
- Couvrir les paramètres du pipeline:
  - 4 temps par plan, minimum 0,8 s;
  - percentiles 33/66;
  - montée ×1,25;
  - 12/18/36 images;
  - le filtre de catalogue à plus de 3 s;
  - les 50 % meilleurs moments d'action.
- Couvrir la règle d'ordre, le format et le versionnage de sortie, la sémantique de retag, le comportement de sortie, et une note disant que la sortie est non déterministe.
- Acceptation AC-S1:
  - Chaque option et chaque défaut correspondent exactement à `--help`.
  - Chaque paramètre correspond au bloc `CONFIGURATION`.
  - Un grep de « preview » ne renvoie rien.

### P2-spec-v1.1.0: écrire les specs évoluées v1.1.0
Owner: spec_specialist, architect, et ux_analyst/ui_designer pour le contrat de flux. Dépend de P1 pour que le diff soit relisible.
- Documenter D1–D7, le flux d'aperçu F1–F4, les états d'erreur E1–E7 et la table de correspondance d'acceptation.
- Le fichier doit contenir, mot pour mot et non par renvoi:
  - F1–F4, chacun avec déclencheur, préconditions, actions système, état résultant et surface atteignable.
  - E1–E7 avec le texte exact du message et le code de sortie selon D7.
  - Une table complète de 10 lignes reliant AC-1..AC-10 à AC-P1..AC-P5. La correspondance est une fonction totale et surjective sur AC-P1..P5. Une injection stricte est impossible avec 10 sources et 5 cibles.
- Acceptation AC-S2: `git diff docs/spec-v1.0.0-current.md docs/spec-v1.1.0.md` ne montre de changements que dans les sections aperçu et CLI. Chaque nouvelle commande se copie-colle.
- Acceptation AC-S3: le fichier contient les chaînes littérales F1–F4, E1–E7 et AC-1..AC-10, plus la table de 10 lignes. P2 échoue si l'une d'elles n'est présente que par référence, lien, citation ou incorporation d'un autre document.

### P3-core-refactor: refactorer auto_beat.py (séparation analyse/plan/écriture, --seed, câblage --preview)
Owner: developer (vibe/mistral-large-4-0) et architect.
- Sortir la planification des plans dans `compute_shots(catalog, durations)`, qui reprend le corps actuel de `choose_shots`.
- Garder `write_project(..., shots=None)` compatible avec l'ancienne signature d'appel.
- Ajouter `--seed`, écrit dans le journal, et `-p/--preview`.
- Importer `preview_ui` paresseusement, seulement dans la branche d'aperçu.
- Laisser `analyze_beats` renvoyer en option `beat_times` pour la grille de la timeline, de façon rétrocompatible.
- Acceptation AC-R1:
  - `python auto_beat.py -d X -m Y` sur un jeu d'essai produit la même structure `.kdenlive` qu'en v1.0.
  - `--help` liste les nouvelles options.
  - `import auto_beat` n'importe jamais tkinter.
  - `retag_date.py` et `requirements.txt` sont inchangés.

### P4-preview-ui: construire preview_ui.py (fenêtre d'aperçu tkinter)
Owner: developer et ui_designer, à partir du contrat de flux UX.
- Dépend de P3, car il lui faut `compute_shots` et le câblage CLI. Il possède aussi l'édition du site d'appel dans `auto_beat.py`.
- Titre de fenêtre: `Aperçu des plans — {music} — {N} plans sur {M} rushs`.
- Timeline: un Canvas avec la grille des temps, les repères de coupe et les segments numérotés.
- Liste des plans: cartes défilantes. Chaque carte contient:
  - une vignette PNG 160×90 issue d'une seule image ffmpeg, écrite dans un dossier temporaire;
  - le nom de la source;
  - les temps d'entrée et de sortie en mm:ss.s;
  - la position;
  - la durée en temps.
- Actions par plan: Garder, Exclure et Remplacer. Remplacer retire un nouveau tirage dans la même tranche et respecte `--seed`.
- Actions globales: Tout régénérer, Confirmer et Annuler.
- L'UI utilise des libellés français, un ordre clavier défini et un statut qui ne repose pas sur la couleur seule.
- E1–E7 sont gérés avec les codes de sortie D7.
- Confirmer appelle `write_project` avec les plans édités. Annuler n'écrit rien.
- Acceptation AC-P1..P5:
  - La fenêtre liste exactement `len(cuts)-1` plans.
  - Exclure puis Confirmer donne N−1 clips dans le XML.
  - Annuler ne crée aucun fichier.
  - Une exécution sans affichage (E7) affiche un message console et sort avec 3.
  - Un échec de vignette montre un substitut et ne plante jamais.
  - Le dossier des rushs reste intact.
  - Chaque AC-P cite les ids AC-x qu'il exécute, via la table de correspondance de P2.

### P5-tests: suite pytest
Owner: tester (vibe/mistral-large-4-0). Dépend de P4.
- Les tests unitaires des fonctions pures utilisent des catalogues synthétiques et n'exigent ni ffmpeg, ni GPU, ni librosa. Ils couvrent:
  - les clés de tri;
  - `output_path_for` et `next_output_path`;
  - `compute_shots` avec une graine fixe;
  - la structure XML de `write_project`.
- Les tests CLI en sous-processus couvrent:
  - `--help`;
  - le versionnage `_v01`/`_v02` et le non-écrasement;
  - les chemins d'erreur de l'aperçu, dont E7 avec sortie 3 sans affichage;
  - `--preview` de bout en bout.
- Les tests de la couche logique de `preview_ui` tournent sans ouvrir d'affichage.
- Acceptation:
  - AC-T1: les comptes dans les docs viennent d'une sortie de run collée.
  - AC-T2: des tests CLI de surface servie existent.
  - AC-T3: la suite passe avec `CUDA_VISIBLE_DEVICES=""`.

### P6-docs-readme: README et CHANGELOG
Owner: documentalist et ux_analyst. Dépend de P2 et P4.
- Ajouter les lignes `--preview` et `--seed` au tableau des paramètres du README.
- Ajouter une courte section française « Aperçu des plans (`--preview`) ».
- Créer `CHANGELOG.md` avec l'ancre de base `1.0.0` et une entrée `1.1.0`.
- Relier les deux fichiers de spec.
- Acceptation AC-D1:
  - Les commandes du README correspondent à `--help`.
  - Les liens se résolvent.
  - Aucun autre fichier n'est touché.
  - Aucun nom ni e-mail personnel n'apparaît dans les docs.

## Shared files that force serial work

`auto_beat.py` est déclaré dans les `files` de **P3-core-refactor** et de **P4-preview-ui**.
- P3 fait la séparation du pipeline, `--seed`, le drapeau `--preview` et l'import paresseux.
- P4 fait le site d'appel de l'import et l'invocation de l'aperçu dans `generate_kdenlive` et `main`.

Les deux tâches modifient ce même fichier, donc P4 doit passer après P3. `depends_on` l'impose et elles ne peuvent pas tourner en parallèle. Les autres tâches possèdent des fichiers disjoints et peuvent tourner en parallèle une fois leurs dépendances satisfaites. P5 et P6 dépendent toutes deux de P4 et touchent des fichiers disjoints, donc elles peuvent tourner en parallèle.

## Acceptance checks (summary)

- **AC-S1/S2/S3 (P1, P2):** les tableaux de spec sont comparés à `--help`, et les paramètres aux constantes `CONFIGURATION`. Le diff v1.0.0→v1.1.0 reste confiné aux sections d'aperçu. F1–F4, E1–E7 et la correspondance sont présents mot pour mot dans `docs/spec-v1.1.0.md`.
- **AC-R1 (P3):** une exécution sans interface produit la même structure XML, le même versionnage `_v01`/`_v02` et le même non-écrasement. `retag_date.py` et `requirements.txt` sont inchangés.
- **AC-P1..P5 (P4):**
  - Le nombre de plans vaut `len(cuts)-1`.
  - L'aperçu coïncide avec le projet écrit sous `--seed`.
  - Exclure et Annuler se comportent comme spécifié.
  - Les codes de sortie 2, 1 et 3 apparaissent sur les chemins E1–E7.
  - Aucun fichier n'est écrit avant Confirmer.
  - Les vignettes ne vivent que dans le dossier temporaire.
- **AC-T1..T3 (P5):** les comptes sont régénérés par un vrai run, des tests CLI de surface servie existent, et la suite sur CPU seul passe.
- **AC-D1 (P6):** le README correspond à `--help`, les liens se résolvent et aucune donnée personnelle n'apparaît.

## Role contributions (this review)

- **team_lead** (claude/sonnet): réponses enregistrées reprises. Verdict READY, zéro point bloquant, tkinter (D1) approuvé, R-OG-81.2 passe.
- **ux_analyst** (claude/sonnet): la contribution enregistrée CORRESPOND au périmètre. Elle couvre F1–F4, `-p/--preview`, `--seed`, E1–E7, les actions de sélection, les libellés français, la lecture seule jusqu'à Confirmer et l'ordre specs d'abord.
- **ui_designer** (claude/sonnet): la contribution enregistrée CORRESPOND au périmètre et au code. Elle couvre le wireframe, la timeline, les vignettes, AC-1..AC-10 et E1–E7 avec leurs codes de sortie. La correspondance AC et l'énumération des états E qu'elle avait signalées sont closes par P2 et AC-S3.
- **spec_specialist** (claude/sonnet): enregistré. Le bloc de tâches passe R-OG-81.2, et le contrat mot pour mot de P2 est assez précis pour être implémenté.
- **analyst, architect, developer, tester, documentalist** (entrées enregistrées reprises): exigences, découpage des modules, faisabilité, stratégie de test et structure documentaire sont cohérents. Aucune contradiction trouvée.
- **dba_dwh_specialist** (vibe/mistral-large-4-0): sans impact. Il n'y a ni base de données, ni entrepôt, ni pipeline de données. Seuls des fichiers locaux sont concernés. Enregistré sans sous-agent, comme la phase dev le permet.
- **itso** (claude/sonnet): sans impact. Outil local mono-utilisateur. tkinter tourne dans le processus, donc il n'y a pas d'écoute réseau. Il n'y a ni secret ni nouveau service tiers. Les appels subprocess utilisent des arguments en liste, sans shell. Le dossier temporaire des vignettes est hors du dossier des rushs. Enregistré sans sous-agent.
- **operator_delegate** (vibe/mistral-large-4-0): sans impact. Aucune décision déléguée à l'opérateur n'est encore ouverte.

## Reservations (dev phase, non-blocking)

- **RS-1:** Les fichiers de rôle de la console sous `/mnt/c/DEV/AcpGenerator/` étaient illisibles dans certains bacs à sable précédents, donc ces vagues ont pris les règles de rôle dans le brief du run. Propriétaire: la console. À rouvrir si un fichier de rôle contredit une contribution enregistrée.
- **RS-2:** La lecture `--player` de « la commande de l'interface » est reportée. À rouvrir si l'opérateur veut choisir le lecteur dans l'UI.
- **RS-3:** Cette étape n'a pu ni écrire ni committer de fichier, car le mode plan était actif. Le fichier de décisions porte déjà les enregistrements précédents, donc rien n'est perdu. Propriétaire: la console.

## For the operator to ratify or authorize

1. **D1:** tkinter comme interface d'aperçu (votre choix délégué). Réversible seulement avant le début de P4.
2. **D2:** « lancer/sélectionner la commande de l'interface » lu comme le drapeau CLI `-p/--preview`. La sélection de la commande de lecture dans l'UI (`--player`) reste hors v1.1.0.
3. **Exclusions de périmètre:** pas de JSON annexe, pas de changement d'algorithme, `retag_date.py` et le format de document intacts, aucune nouvelle dépendance d'exécution.
4. **D4:** français pour les docs de spec et la section README, anglais pour l'aide CLI.
5. **D3:** `--seed` optionnel, défaut `None`, pour préserver le comportement aléatoire de la v1.0.
6. **Choix d'archivage AC-S3:** archiver les rapports de rôle sous `docs/tasks/`, ou accepter `docs/spec-v1.1.0.md` comme contrat canonique.

Aucune décision matérielle ni lacune de rôle requis ne reste non résolue.

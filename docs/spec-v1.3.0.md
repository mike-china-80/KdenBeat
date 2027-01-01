# Spécification évoluée — montage_beat v1.3.0

Ce document décrit le comportement visé par la version 1.3.0. Il reprend `docs/spec-v1.2.0.md` et n'en diffère que par les sections listées ci-dessous : tout comportement non mentionné comme modifié reste celui de la v1.2.0. Comme dans la v1.2.0, ce document décrit des comportements, jamais des numéros de ligne.

Évolution v1.3.0 (demande de l'opérateur, verbatim : « reprendre un porject existant doit permettre de pas rentrer un image path music path / ui pas ok garder exclure on différentie pas / ux pas ok tout garder par défault et exclure exception + regen automatique pour arriver a la longeure de la chanson peut exclure des bouts de la nouvelles génération! / n'est pas obligé meme ne doit pas respecté timming strict entre transition voir designer ») : reprise d'un projet sans saisir ni le dossier ni la musique (R1, MD-11) ; boutons Garder/Exclure toujours présents avec un état actif lisible par texte, jamais par la seule couleur (R2, MD-12) ; tous les plans gardés par défaut, l'exclusion est l'exception, avec remplissage automatique jusqu'à la longueur de la chanson et plans nouvellement générés eux-mêmes excluables (R3, MD-13) ; placement et présentation des transitions relâchés, les plans restant calés sur la grille de beats (R4, MD-14). Version cible v1.3.0 (MD-15).

Les mots-clés DOIT, NE DOIT PAS et PEUT sont à lire au sens de la RFC 2119.

## 1. Périmètre

§1 de la v1.2.0 est inchangée (deux scripts indépendants, `preview_ui.py` et `launcher_ui.py` chargés à la demande, `project_io.py` en bibliothèque standard seule ; `import auto_beat` NE DOIT PAS importer `tkinter` ; Python ≥ 3.9 requis ; aucune dépendance tierce ajoutée).

## 2. `auto_beat.py`

### 2.1 Interface en ligne de commande (modifié)

Commande : `python auto_beat.py [-h] [-d DIR] [-m MUSIC] [-o OUTPUT] [--seed SEED] [-p] [-r PROJECT]`

Règle de dispatch (D11) : inchangée — sans aucun argument, le lanceur s'ouvre quand un affichage et `tkinter` sont disponibles (sinon E10) ; tout argument explicite conserve le comportement CLI.

**Amendement explicite (MD-11) — clause de la v1.2.0 annulée :** la clause « `-h`, `-d/--dir`, `-m/--music`, `-o/--output`, `--seed` et `-p/--preview` restent inchangés, textes d'aide compris » est annulée pour `-d` seul et remplacée par :

| Option | Argument | Rôle (texte d'aide) | Valeur par défaut |
|---|---|---|---|
| `-d`, `--dir` | `DIR` | `folder containing the videos` (texte d'aide explicite, affiché tel quel) | `None` (sentinelle) : dossier dérivé de la reprise (SEC-6), ou `WORKING_FOLDER` sans `-r` |

- Le texte d'aide de `-d` DOIT être une chaîne explicite : jamais `%(default)s`, jamais `SUPPRESS` ; `metavar="DIR"` est inchangé.
- Le census des options reste exactement sept (AC-13 et AC-18 de la v1.2.0 inchangés en nombre) : `-h`, `-d/--dir`, `-m/--music`, `-o/--output`, `--seed`, `-p/--preview`, `-r/--resume`. **AC-22 (nouveau)** : `parser.get_default("dir") is None` et `python auto_beat.py --help` liste exactement ces sept options.
- `args.dir is None` **sans** `-r` DOIT retomber sur `WORKING_FOLDER` (comportement par défaut de la v1.1.0 préservé, chemin E10 compris) ; avec `-r`, `args.dir is None` déclenche la dérivation du dossier (SEC-6).
- **Prologue reprise d'abord** : quand `folder is None` et qu'une reprise est demandée, `load_project` DOIT s'exécuter **avant** toute vérification de dossier (E9 prioritaire, avant toute erreur de dossier), puis la dérivation (SEC-6), puis les contrôles `isdir`/glob existants de la v1.2.0.

Les autres options (`-h`, `-m/--music`, `-o/--output`, `--seed`, `-p/--preview`, `-r/--resume`) restent inchangées, textes d'aide compris. L'aide reste en anglais.

Exemples copiables :

```bash
python auto_beat.py
python auto_beat.py -r montage_ski_beat_v01.kdenlive
python auto_beat.py -r montage_ski_beat_v01.kdenlive -p --seed 42
python auto_beat.py --dir "D:\\ski_2027" --music "LonelyBoy.mp3"
```

### 2.5 Format de sortie et versionnage (modifié)

- Toutes les règles de §2.5 de la v1.2.0 restent valables (écriture atomique, mode `x`, versionnage `_vNN`, jamais d'écrasement ; règle D12/SEC-5 de la reprise : nouvelle version `_vNN`, source jamais modifié).
- **Amendement explicite (SEC-5 amendé, correctif B-2) :** la sortie DOIT rester dans le dossier des vidéos **choisi ou dérivé** (D12, SEC-6), sauf si `-o` est un chemin complet absolu ; un `-o` relatif qui se résout hors de ce dossier (par exemple avec `..`) DOIT être rejeté **avant toute écriture**, avant même la création du dossier de destination. Un `-o` absolu reste accepté.

### 2.6 Comportement de sortie (inchangé, références mises à jour)

- Codes de sortie inchangés : 0 (succès ou erreur d'entrée douce sans `-p`), 1 (échec dur d'analyse), 2 (erreur d'entrée douce avec `-p`, erreur argparse, reprise invalide E9 avec `-p`), 3 (pas d'affichage avec `-p`), 130 (Ctrl+C, D8).
- E9 couvre désormais aussi l'échec de dérivation du dossier (voir §2.10 amendé) ; E10 est inchangé.

### 2.8 Décisions de conception (D1–D17) (modifié)

D1–D11 sont celles de la v1.2.0. D12 et D13 sont amendés ; D14–D17 sont nouvelles :

| Id | Décision |
|---|---|
| D12 (amendé) | **Reprise en lecture seule** (MD-1, MD-4, MD-11) : un projet `.kdenlive` repris est parsé sans jamais être modifié. Les plans `(index, début, durée)`, les statuts gardé/exclu et la musique (`chain_music`) sont restaurés et rouverts dans l'aperçu quand il est actif ; les coupes sont recalculées et les transitions recalculées. Confirmer écrit une nouvelle version `_vNN`. **Amendement :** le dossier dérivé (D14) compte comme « le dossier des vidéos choisi » pour §2.5 et SEC-5 ; une reprise sans `-d` ni `-m` est valide (AC-20 étendu, AC-23). |
| D13 (amendé) | **Lanceur** (MD-5, MD-11) : cinq groupes de champs et deux boutons « Lancer » / « Annuler » comme en v1.2.0. **Amendements :** C-R1 et C-R4 (dossier et musique requis) deviennent **conditionnels** d'un fichier de reprise présent et valide — vider la reprise les réengage (C-R6 inchangé) ; sur reprise valide, les champs dossier et musique sont pré-remplis en `state="readonly"` avec « repris du projet » ajouté aux légendes des groupes ; les états de la fenêtre passent de L0–L10 à **L0–L13** (quatorze états, texte français, jamais la seule couleur) ; l'ordre de tabulation reste 12 slots. Nouveaux états et déclencheurs : **L11** dossier dérivé absent ou illisible ; **L12** dossier dérivé sans vidéo utilisable ; **L13** aucune correspondance de catalogue (y compris l'avertissement de correspondance par basename seul, affiché en texte). |
| D14 (nouveau) | **Dossier dérivé** (MD-11, SEC-6) : fonction pure, bibliothèque standard seule, `default_folder(state)` à partir de `ProjectState.videos` validés par SEC-2 : parent commun (`os.path.commonpath`) des vidéos, contrôle `realpath` + `isdir` ; repli = `dirname(project.path)` ; **fail-closed** — vidéos vides, racines mixtes ou `..` donnent le repli ou `ProjectLoadError` (E9). La dérivation n'ajoute aucune surface d'attaque nouvelle. |
| D15 (nouveau) | **Tout-garder par défaut + remplissage automatique** (MD-13) : un aperçu frais s'ouvre avec **tous** les plans gardés ; l'exclusion est l'exception, par carte. Le mode `fill` du callback `regenerate` ne dessine **que les slots exclus (`None`)** — plans gardés et overrides de durée intacts (contrat D4 inchangé) ; le remplissage répète des passes, un tirage par slot exclu restant dans l'ordre des slots, chaque tirage respectant `slot_max`/`source_max`/`MIN_DURATION`. Règle d'arrêt déterministe (R-fill, §2.9 F9) : arrêt quand la couverture gardée atteint la longueur de la chanson, sinon arrêt après la première passe complète qui ne remplit aucun slot. Le remplissage est **best-effort** avec cette règle d'arrêt déterministe, jamais garanti. Il ne se déclenche **jamais** à l'ouverture de l'aperçu (AC-UX-fill) ; il se déclenche automatiquement seulement après une « Exclure » explicite de la session, et sur des trous préexistants seulement via « Tout régénérer » en mode confirmation (libellé « Confirmer la régénération ? », second clic dans les 5 s, revert du libellé par `root.after` à 5 s — aucune suppression). Les plans nouvellement remplis sont des cartes ordinaires excluables ; ré-exclure relance la boucle de remplissage. |
| D16 (nouveau) | **État actif lisible Garder/Exclure** (MD-12, WCAG 1.4.1) : les deux boutons restent sur chaque carte ; celui qui est actif porte un marqueur texte (`✓ Garder` / `✗ Exclure`) **plus** le mot de statut existant ; la timeline porte `{n}✓` sur les rectangles gardés en plus du `{n}✗` des exclus. Aucun état n'est jamais indiqué par la seule couleur. (Contrastes enregistrés : `#9ecbff`/blanc 1,72:1 échoue comme seul indicateur d'où le ✓ obligatoire ; noir sur `#9ecbff` 12,2:1 ; lignes de coupe rouges 4,0:1.) |
| D17 (nouveau) | **Transitions relâchées** (MD-14) : les positions des plans restent exactement sur la grille de beats (D10 inchangé) ; chaque transition PEUT glisser dans sa bande de slack (± la moitié de sa durée, bornée aux plans adjacents — le même `min(...)` que celui déjà appliqué par l'écriture du projet), calculée au choix/écriture des transitions. Présentation : marqueurs **C** = coupe sèche (0 fr), **F** = fondu (court 0,2 s / long 0,6 s), **B** = balayage (0,3 s), dessinés dans une bande étiquetée autour de chaque ligne de coupe, avec la légende exacte de §2.9. Le timing entre transitions n'est pas strict. |

### 2.9 Flux (F1–F9) (modifié)

F1–F6 sont ceux de la v1.1.1. F7 et F8 sont amendés ; F9 est nouveau :

**F7 — Lancer un montage depuis le lanceur (amendé)**
- Inchangé : cinq groupes de champs, « Aperçu avant écriture » cochée par défaut, « Lancer »/« Annuler », Escape/fermeture = Annuler, aucun pipeline avant « Lancer ».
- **Amendement (MD-11) :** sur fichier de reprise présent et valide, C-R1/C-R4 ne bloquent plus « Lancer » ; les champs dossier et musique sont pré-remplis en lecture seule avec « repris du projet » dans les légendes de groupe ; les états L11–L13 de D13 sont affichés par texte. `LauncherConfig` passe `folder=None` au prologue reprise d'abord de §2.1.

**F8 — Reprendre un projet existant (amendé)**
- Déclencheur : `-r PROJECT`, ou « Reprendre un projet existant » rempli dans le lanceur.
- **Amendement (MD-11, R1) :** ni le dossier des rushs ni le chemin de la musique ne sont saisis : la musique est restaurée de `chain_music` (D12) et le dossier est dérivé (D14, SEC-6) ; sans `-d`, le prologue de §2.1 s'applique (E9 prioritaire). Si l'aperçu est actif, il s'ouvre pré-rempli avec l'état restauré, verbatim (AC-UX-fill). Confirmer écrit une nouvelle `_vNN` dans le dossier dérivé ; le source reste inchangé octet par octet (AC-20 étendu).

**F9 — Compléter automatiquement la sélection (nouveau, MD-13, R-fill)**
- Déclencheur : une « Exclure » explicite de la session (remplissage automatique) ; sur des trous préexistants, « Tout régénérer » en mode confirmation (D15). **Jamais à l'ouverture** de l'aperçu.
- Actions système : passes de remplissage du mode `fill` (D15), un tirage par slot `None` restant dans l'ordre des slots. Règle d'arrêt : si la couverture gardée atteint la longueur de la chanson (D s), le remplissage s'arrête et affiche « Complété : +K plan(s) — la sélection couvre toute la chanson (D s). » (K = nombre de plans ajoutés) ; sinon il s'arrête après la première passe complète qui ne remplit aucun slot et affiche « Trou restant : X s — ajoutez des rushs ou gardez des plans plus longs. » (X = longueur de la chanson − longueur couverte). Aucun sur-remplissage quand la chanson est déjà couverte (0 tirage, pas de faux « Trou restant »).
- État résultant : les slots remplis deviennent des cartes ordinaires excluables ; les états de remplissage/confirmation sont annoncés par le texte du widget lui-même (seul canal AT de tkinter, pas de région ARIA).
- Surface atteignable : fenêtre d'aperçu (boutons des cartes et barre d'actions globale).

Libellés français ajoutés : `✓ Garder`, `✗ Exclure`, `repris du projet`, `Confirmer la régénération ?`, `Complété : +K plan(s) — la sélection couvre toute la chanson (D s).`, `Trou restant : X s — ajoutez des rushs ou gardez des plans plus longs.`, et la légende des transitions : `C = coupe sèche · F = fondu (court 0,2 s / long 0,6 s) · B = balayage (0,3 s). Chaque transition peut glisser dans sa bande de slack (± la moitié de sa durée) autour de la coupe : le timing entre transitions n'est pas strict.`

### 2.10 États d'erreur (E1–E10) (modifié)

E1–E8 et E10 sont ceux de la v1.2.0/v1.1.1. **E9 est amendé (MD-11) :**

| Id | Condition | Message exact (sortie standard, anglais) | Code |
|---|---|---|---|
| E9 (amendé) | projet repris illisible ou invalide, **ou** dérivation du dossier échouée (v1.2.0 : projet seul) — vidéos vides, racines mixtes, dossier dérivé illisible, aucune correspondance de catalogue (SEC-7 : zéro ou plusieurs matchs par basename) | `Cannot resume: '<chemin>' is not a readable Kdenlive project.` | 0 sans aperçu, 2 avec aperçu |

E9 n'écrit aucun fichier et n'affiche aucune trace Python, y compris quand `-d` est omis (la dérivation échoue avant toute écriture).

### 2.11 Critères d'acceptation (AC-1..AC-27, AC-UX, AC-UI) (modifié)

AC-1..AC-21 restent valables, avec deux amendements explicites :

- **AC-13 / AC-18 (rappel) :** `--help` liste exactement les sept options de §2.1 — le sentinelle de `-d` (AC-22) ne change pas ce census.
- **AC-20 est amendé (MD-11) :** la reprise fidèle couvre désormais la reprise **sans `-d`** : écrire un projet puis le relire redonne les mêmes entrées (plans exclus `None` et overrides de durée compris), la reprise écrit une nouvelle version `_vNN` **dans le dossier dérivé** quand `-d` est omis, et le projet source reste inchangé octet par octet.

Nouveaux critères :

| Id | Critère (contrôle testable) |
|---|---|
| AC-22 | Sentinelle `-d` : `parser.get_default("dir") is None` ; `--help` liste exactement les sept options ; texte d'aide de `-d` explicite (ni `%(default)s`, ni `SUPPRESS`) ; `metavar` inchangé. |
| AC-23 | Reprise sans chemins : `-r proj.kdenlive` sans `-d` ni `-m` dérive le dossier (SEC-6), restaure la musique de `chain_music`, écrit une nouvelle `_vNN` dans le dossier dérivé, source inchangé octet par octet, code 0. |
| AC-24 | Dérivation fail-closed (SEC-6) et catalogue restreint (SEC-7) : vidéos vides / racines mixtes / `..` → repli `dirname(projet)` ou E9, rien n'est écrit ; correspondance exacte d'abord, repli par basename uniquement si exactement un match avec avertissement affiché (texte L13), zéro ou plusieurs → E9. |
| AC-25 | Remplissage (D15, F9) : jamais déclenché à l'ouverture ; ne remplit que les slots `None` ; règle d'arrêt déterministe avec les deux chaînes exactes de F9 ; aucun sur-remplissage quand la chanson est déjà couverte (0 tirage, pas de faux « Trou restant ») ; plans remplis excluables. |
| AC-26 | État actif lisible (D16) : `✓ Garder` / `✗ Exclure` sur le bouton actif + mot de statut + `{n}✓`/`{n}✗` sur la timeline ; aucun état par la seule couleur. |
| AC-27 | Transitions relâchées (D17) : marqueurs C/F/B dans une bande étiquetée autour de chaque coupe + légende exacte ; positions des plans toujours sur la grille de beats (D10) ; le placement des transitions PEUT glisser dans la bande de slack. |
| AC-UX-fill | L'aperçu repris s'ouvre verbatim : le callback `regenerate` est appelé 0 fois à l'ouverture (état restauré). |
| AC-UX-transitions | `len(cuts)-1` marqueurs de transition + légende présente + positions des plans sur la grille à 1 px près. |
| AC-UI-1 | Chaque carte de l'aperçu affiche les deux boutons Garder et Exclure. |
| AC-UI-2 | Le bouton actif porte le marqueur texte `✓`/`✗` dans son libellé. |
| AC-UI-3 | Le statut du plan (Gardé/Exclu) est indiqué par un texte, pas par la seule couleur. |
| AC-UI-4 | La timeline porte `{n}✓` sur les rectangles gardés et `{n}✗` sur les rectangles exclus. |
| AC-UI-5 | Les marqueurs C/F/B sont dessinés dans une bande étiquetée autour de chaque coupe, avec la légende exacte de D17/§2.9. |
| AC-UI-6 | « Tout régénérer » entre en mode confirmation : libellé « Confirmer la régénération ? », second clic dans les 5 s qui exécute, revert du libellé par `root.after` à 5 s, aucune suppression. |
| AC-UI-7 | Sur reprise valide, les champs dossier et musique du lanceur sont pré-remplis en lecture seule avec « repris du projet » dans les légendes de groupe. |
| AC-UI-8 | Les états de remplissage et de confirmation sont annoncés par le texte du widget lui-même (seul canal AT de tkinter). |

Nouveaux contrôles d'acceptation du lot :

| Id | Contrôle |
|---|---|
| AC-P12 | La reprise sans chemins est sûre et fidèle : AC-22, AC-23, AC-24 (SEC-6, SEC-7). |
| AC-P13 | La sélection et le remplissage de l'aperçu sont utilisables et lisibles : AC-25, AC-26, AC-UX-fill, AC-UI-1..4, AC-UI-6, AC-UI-8. |
| AC-P14 | Les transitions relâchées restent lisibles et la grille est intacte : AC-27, AC-UX-transitions, AC-UI-5. |

### 2.12 Correspondance AC → AC-P (étendue)

La correspondance de la v1.2.0 (AC-1..AC-21 → AC-P1..AC-P11) est inchangée et étendue :

| Critère | Contrôle |
|---|---|
| AC-22 | AC-P12 |
| AC-23 | AC-P12 |
| AC-24 | AC-P12 |
| AC-25 | AC-P13 |
| AC-26 | AC-P13 |
| AC-27 | AC-P14 |
| AC-UX-fill | AC-P13 |
| AC-UX-transitions | AC-P14 |
| AC-UI-1..AC-UI-8 | AC-P13 / AC-P14 (AC-UI-5 → AC-P14, les autres → AC-P13) |

### 2.13 Règles normatives épinglées (MD-1..MD-18) (modifié)

MD-1..MD-10 de la v1.2.0 restent valables. Nouvelles règles épinglées :

| Id | Règle | Contrôle |
|---|---|---|
| MD-11 | En reprise valide, ni le dossier ni la musique ne sont saisis : musique restaurée de `chain_music`, dossier dérivé fail-closed (SEC-6, D14) ; `-d` passe à un sentinelle `None` avec texte d'aide explicite, census des sept options inchangé (AC-22) ; C-R1/C-R4 conditionnels d'une reprise valide. | AC-22, AC-23, AC-24 |
| MD-12 | Les deux boutons Garder/Exclure restent sur chaque carte ; l'actif porte un marqueur texte ✓/✗ + statut, et la timeline porte `{n}✓`/`{n}✗` — jamais la seule couleur (WCAG 1.4.1). | AC-26, AC-UI-1..4 |
| MD-13 | Tout-garder par défaut ; exclusion exceptionnelle par carte ; remplissage automatique best-effort des seuls slots `None` avec règle d'arrêt déterministe (F9) ; plans remplis excluables ; « Tout régénérer » en mode confirmation (5 s, revert `root.after`). | AC-25, AC-UX-fill, AC-UI-6 |
| MD-14 | Positions des plans toujours sur la grille de beats (D10 inchangé) ; placement/présentation des transitions relâchés (D17, marqueurs C/F/B + bande de slack + légende) ; le timing entre transitions n'est pas strict. | AC-27, AC-UX-transitions, AC-UI-5 |
| MD-15 | La version cible est v1.3.0. | — |
| MD-16 | Les correctifs B-1 (SEC-3 positionnel, cinq sites `-i`) et B-2 (SEC-5, `-o` relatif hors dossier rejeté) sont livrés avec leurs tests de régression par paire (paired plant). | AC-21, AC-20 |
| MD-17 | Le repli par basename du catalogue est restreint (SEC-7) : correspondance exacte d'abord ; basename uniquement si exactement un match, avertissement affiché (L13) ; zéro ou plusieurs → E9. Réservation ITSO F-3 : owner itso, réouverture à la porte prod. | AC-24 |
| MD-18 | `requirements.txt` est réencodé UTF-8 sans BOM, contenu identique (correctif F-5, tâche P6). Réservation : owner developer, réouverture à la porte prod. | — |

### 2.14 Règles de sécurité normatives (SEC-1..SEC-7) (modifié)

| Id | Règle | Contrôle |
|---|---|---|
| SEC-1 | (inchangé) Le parseur de reprise DOIT rejeter (fail-closed) tout document contenant un DOCTYPE ou une ENTITY, avec un plafond de taille sur le fichier lu. | AC-21 |
| SEC-2 | (inchangé) Toute ressource relue depuis le XML DOIT être un chemin absolu, existant, à extension média, sans scheme. | AC-21 |
| SEC-3 (amendé) | Tout `-i` passé à **ffmpeg ou ffplay** DOIT être **immédiatement précédé** de `-protocol_whitelist file,pipe`, dans tous les modules, aux cinq sites nommés : `read_keyframes`, `creation_date`, `extract_thumbnail`, `write_excerpt`, `playback_command` (le whitelist placé après `-i` est un défaut, correctif B-1). | AC-21 (AC-14) |
| SEC-4 | (inchangé) Tout composant de chemin dérivé du XML DOIT être réduit à son basename avant usage. | AC-21 |
| SEC-5 (amendé) | La sortie DOIT rester dans le dossier des vidéos **choisi ou dérivé** (D12, SEC-6), sauf `-o` complet absolu ; un `-o` relatif résolvant hors de ce dossier (ex. `..`) est rejeté avant toute écriture (correctif B-2). | AC-20, AC-23 |
| SEC-6 (nouveau) | **Dossier dérivé fail-closed** (D14) : dérivation pure et déterministe du parent commun des vidéos validées SEC-2, `realpath`+`isdir`, repli `dirname(project.path)` ; vidéos vides, racines mixtes ou `..` → repli ou `ProjectLoadError` (E9) ; aucune surface d'attaque nouvelle. | AC-24 |
| SEC-7 (nouveau) | **Repli par basename restreint** (MD-17) : correspondance exacte de chemin normalisé d'abord ; le repli par basename n'est permis que si exactement un élément du catalogue porte ce basename, avec l'avertissement affiché (texte L13) ; zéro ou plusieurs matchs → `ProjectLoadError` (E9), fail-closed ; le repli ne remplace jamais une correspondance exacte. | AC-24 |

## 3. `retag_date.py`

Inchangé en v1.3.0 (§3 de la v1.1.0).

## 4. Ce que ce document ne couvre pas (modifié)

- **Amendement explicite (MD-14, R4) — clause de la v1.2.0 scindée :** la clause « pas de changement des algorithmes de rythme et de transition » est remplacée par deux clauses distinctes : (a) **rythme inchangé** — pas de changement des algorithmes de rythme, les positions des plans restent sur la grille de beats (D10) ; (b) **transitions relâchées** — l'algorithme de *choix* des transitions est inchangé, mais leur *placement et leur présentation* sont relâchés (D17) : le timing entre transitions n'est pas strict.
- Le reste de §4 de la v1.2.0 est inchangé : `retag_date.py` inchangé, pas de changement du format de document Kdenlive, aucune nouvelle dépendance tierce à l'exécution, le projet `.kdenlive` reste le seul fichier de persistance.

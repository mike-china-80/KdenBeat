# Spécification évoluée — montage_beat v1.2.0

Ce document décrit le comportement visé par la version 1.2.0. Il reprend `docs/spec-v1.1.1.md` et n'en diffère que par les sections listées ci-dessous : tout comportement non mentionné comme modifié reste celui de la v1.1.1. Comme dans la v1.1.1, ce document décrit des comportements, jamais des numéros de ligne.

Évolution v1.2.0 (demande de l'opérateur : « ajoutes la possibilité de repartir d'un projet + la possibilité de partir de py ») : reprise en lecture seule d'un projet `.kdenlive` existant, et fenêtre lanceur ouverte par défaut quand `python auto_beat.py` est lancé sans aucun argument. Version cible v1.2.0 (MD-8).

Les mots-clés DOIT, NE DOIT PAS et PEUT sont à lire au sens de la RFC 2119.

## 1. Périmètre (modifié)

- Le dépôt contient deux scripts Python indépendants, plus deux modules d'interface chargés à la demande (`preview_ui.py` et `launcher_ui.py`, tkinter de la bibliothèque standard) et un module de lecture de projet en bibliothèque standard seule (`project_io.py`) :

| Script / module | Rôle |
|---|---|
| `auto_beat.py` | Génère un projet Kdenlive (`.kdenlive`) : plans de rushs GoPro calés sur le rythme d'une musique. Sans aucun argument, ouvre le lanceur graphique. |
| `retag_date.py` | Réécrit la date d'enregistrement stockée dans des vidéos MP4. Inchangé en v1.2.0. |
| `preview_ui.py` | Fenêtre d'aperçu des plans sélectionnés, ouverte seulement quand l'aperçu est demandé. |
| `launcher_ui.py` | Fenêtre lanceur « Lancer un montage », ouverte par défaut quand `auto_beat.py` est lancé sans argument. |
| `project_io.py` | Lecture seule d'un projet `.kdenlive` existant, pour reprise. |

- `import auto_beat` NE DOIT PAS importer `tkinter` : les modules d'interface restent chargés à la demande, comme en v1.1.1 pour `preview_ui.py`.
- Le reste de §1 de la v1.1.1 est inchangé (Python ≥ 3.9 requis ; `requirements.txt` inchangé, aucune dépendance tierce ajoutée).

## 2. `auto_beat.py`

### 2.1 Interface en ligne de commande (modifié)

Commande : `python auto_beat.py [-h] [-d DIR] [-m MUSIC] [-o OUTPUT] [--seed SEED] [-p] [-r PROJECT]`

Règle de dispatch (D11) :

- `python auto_beat.py` **sans aucun argument** (exactement `len(sys.argv) == 1`) ouvre la fenêtre lanceur de F7 quand un affichage et `tkinter` sont disponibles ; sinon le repli E10 s'applique.
- **Tout** argument explicite (`-h`, `-d`, `-m`, `-o`, `--seed`, `-p`, `-r`) conserve le comportement CLI de la v1.1.1 ; le lanceur n'est alors jamais ouvert.

Nouvelle option (MD-6), seule option ajoutée en v1.2.0 :

| Option | Argument | Rôle (texte d'aide) | Valeur par défaut |
|---|---|---|---|
| `-r`, `--resume` | `PROJECT` | resume from an existing Kdenlive project (read-only), then write a new versioned project | aucune |

`-h`, `-d/--dir`, `-m/--music`, `-o/--output`, `--seed` et `-p/--preview` restent inchangés, textes d'aide compris. L'aide reste en anglais.

Exemples copiables :

```bash
python auto_beat.py
python auto_beat.py -r montage_ski_beat_v01.kdenlive
python auto_beat.py -r montage_ski_beat_v01.kdenlive -p --seed 42
python auto_beat.py --dir "D:\\ski_2027" --music "LonelyBoy.mp3"
```

### 2.5 Format de sortie et versionnage (modifié)

- Toutes les règles de §2.5 de la v1.1.1 restent valables (écriture atomique, mode `x`, versionnage `_vNN`, jamais d'écrasement).
- Règle ajoutée pour la reprise (D12, SEC-5) : une reprise (`-r/--resume` ou « Reprendre un projet existant ») écrit toujours une **nouvelle** version `_vNN` ; le projet source n'est jamais modifié. Sans `-o` complet explicite, la sortie de reprise reste dans le dossier des vidéos choisi, jamais dans un chemin dérivé du contenu XML.

### 2.6 Comportement de sortie (modifié)

- Messages console (anglais) : inchangés, plus la notice de repli sans affichage E10 et le message d'erreur de reprise E9.
- Une erreur de reprise (projet illisible ou invalide, E9) suit la même règle que les erreurs d'entrée douces E1–E3 : message anglais sur la sortie standard, code 0 sans aperçu et code 2 avec aperçu, rien n'est écrit, aucune trace Python.
- Les autres règles de §2.6 de la v1.1.1 sont inchangées.

### 2.8 Décisions de conception (D1–D13)

D1–D10 sont celles de la v1.1.1. Nouvelles décisions :

| Id | Décision |
|---|---|
| D11 | **Dispatch** (MD-2, MD-3) : le lanceur graphique ne s'ouvre que si `len(sys.argv) == 1` ; tout argument conserve le CLI v1.1.1. Sans argument mais sans affichage, le script bascule sur le run CLI par défaut de la v1.1.1 avec une notice anglaise (E10) — jamais le code 3 dans ce cas. |
| D12 | **Reprise en lecture seule** (MD-1, MD-4) : un projet `.kdenlive` repris est parsé sans jamais être modifié. Les plans `(index, début, durée)`, les statuts gardé/exclu et la musique (`chain_music`) sont restaurés et rouverts dans l'aperçu quand il est actif ; les coupes sont recalculées (analyse des temps musicaux) et les transitions recalculées (mixages dérivés, jamais relus depuis le XML). Confirmer écrit une nouvelle version `_vNN`. |
| D13 | **Lanceur** (MD-5) : la fenêtre « Lancer un montage » propose cinq groupes de champs — dossier (texte + « Parcourir… »), musique (texte + « Parcourir… », navigation ou saisie libre), « Reprendre un projet existant » (sélecteur de fichier `.kdenlive`), tirage « Aléatoire » (défaut) avec « Graine » entière optionnelle, « Aperçu avant écriture » **cochée par défaut** — et deux boutons « Lancer » / « Annuler ». Escape ou la fermeture de la fenêtre valent Annuler. Aucune action de pipeline n'est exécutée avant « Lancer ». Les états de la fenêtre (L0–L10) et les raisons de désactivation (C-R1..C-R8) sont affichés par le texte, jamais par la seule couleur ; l'ordre de tabulation fait 12 slots. |

### 2.9 Flux (F1–F8)

F1–F6 sont ceux de la v1.1.1. Nouveaux flux :

**F7 — Lancer un montage depuis le lanceur (nouveau)**
- Déclencheur : `python auto_beat.py` sans aucun argument (D11), affichage et `tkinter` disponibles.
- Préconditions : `tkinter` disponible (sinon E10).
- Actions système : la fenêtre « Lancer un montage » s'ouvre avec les cinq groupes de champs et les deux boutons de D13 ; la case « Aperçu avant écriture » est cochée par défaut. « Lancer » exécute le pipeline avec les paramètres saisis (dossier, musique, graine, aperçu, reprise éventuelle) ; « Annuler », Escape ou la fermeture ferment la fenêtre sans rien écrire et sortent avec le code 0.
- État résultant : après « Lancer », le comportement est celui du CLI équivalent (aperçu compris si la case est cochée) ; après « Annuler », aucun fichier n'existe.
- Surface atteignable : fenêtre lanceur (souris et clavier).

**F8 — Reprendre un projet existant (nouveau)**
- Déclencheur : `-r PROJECT` en ligne de commande, ou « Reprendre un projet existant » rempli dans le lanceur (F7).
- Préconditions : `PROJECT` est un projet `.kdenlive` au format de document « 1.1 » lisible (sinon E9).
- Actions système : lecture seule du projet (D12) ; restauration des plans, des statuts et de la musique ; recalcul des coupes et des transitions ; si l'aperçu est actif, la fenêtre d'aperçu s'ouvre pré-remplie avec l'état restauré ; Confirmer écrit une nouvelle version `_vNN` (écriture atomique de §2.5).
- État résultant : après Confirmer, un nouveau fichier `.kdenlive` existe et le projet source est inchangé octet par octet ; après Annuler, rien n'est écrit.
- Surface atteignable : ligne de commande (`-r`), fenêtre lanceur, fenêtre d'aperçu.

Libellés français du lanceur : `Lancer un montage`, `Parcourir…`, `Reprendre un projet existant`, `Aléatoire`, `Graine`, `Aperçu avant écriture`, `Lancer`, `Annuler`.

### 2.10 États d'erreur (E1–E10)

E1–E8 sont ceux de la v1.1.1. Nouveaux :

| Id | Condition | Message exact (sortie standard, anglais) | Code |
|---|---|---|---|
| E9 | projet repris illisible ou invalide (MD-7) | `Cannot resume: '<chemin>' is not a readable Kdenlive project.` | 0 sans aperçu, 2 avec aperçu |
| E10 | aucun argument mais pas d'affichage ou pas de `tkinter` (MD-3) | `No display available: falling back to the default CLI run.` puis run CLI par défaut de la v1.1.1 | codes de §2.6 |

E9 n'écrit aucun fichier et n'affiche aucune trace Python.

### 2.11 Critères d'acceptation (AC-1..AC-21)

AC-1..AC-16 de la v1.1.1 restent valables, avec un amendement explicite :

- **AC-13 est amendé (MD-6)** : `python auto_beat.py --help` liste désormais exactement `-h`, `-d/--dir`, `-m/--music`, `-o/--output`, `--seed`, `-p/--preview` **et** `-r/--resume` — une seule option ajoutée en v1.2.0, aucune retirée.

Nouveaux critères :

| Id | Critère |
|---|---|
| AC-17 | Dispatch : `python auto_beat.py` sans argument ouvre le lanceur quand l'affichage est disponible ; avec au moins un argument, le lanceur n'est jamais appelé ; `import auto_beat` n'importe pas `tkinter`. |
| AC-18 | `python auto_beat.py --help` liste exactement les sept options de §2.1 (AC-13 amendé) ; `--seed abc` et une option inconnue sont refusés avec le code 2. |
| AC-19 | Lanceur : cinq groupes de champs + « Lancer »/« Annuler » ; case « Aperçu avant écriture » cochée par défaut ; « Annuler », Escape ou fermeture → code 0 et aucun fichier écrit ; aucun pipeline avant « Lancer ». |
| AC-20 | Reprise fidèle : écrire un projet puis le relire redonne les mêmes entrées (plans exclus `None` et overrides de durée compris) ; la reprise écrit une nouvelle version `_vNN` et laisse le projet source inchangé octet par octet. |
| AC-21 | Sécurité (MD-9) : tout DOCTYPE/ENTITY est rejeté, les ressources `scheme:` ne sont jamais décodées, chaque `-i` ffmpeg est passé avec `-protocol_whitelist file,pipe`, les noms dérivés du XML sont réduits au basename. |

Nouveaux contrôles d'acceptation du lot :

| Id | Contrôle |
|---|---|
| AC-P9 | Le dispatch et la surface CLI sont sûrs : AC-17 et AC-18. |
| AC-P10 | Le lanceur est utilisable et non destructif : AC-19. |
| AC-P11 | La reprise est fidèle et sûre : AC-20 et AC-21. |

### 2.12 Correspondance AC → AC-P (étendue)

La correspondance de la v1.1.1 (AC-1..AC-16 → AC-P1..AC-P8) est inchangée et étendue :

| Critère | Contrôle |
|---|---|
| AC-17 | AC-P9 |
| AC-18 | AC-P9 |
| AC-19 | AC-P10 |
| AC-20 | AC-P11 |
| AC-21 | AC-P11 |

### 2.13 Règles normatives épinglées (MD-1..MD-10)

Chaque décision matérielle du plan est épinglée ici comme clause RFC 2119, avec son contrôle d'acceptation :

| Id | Règle | Contrôle |
|---|---|---|
| MD-1 | « Repartir d'un projet » DOIT être une reprise en lecture seule : le projet source n'est jamais modifié ; Confirmer écrit une nouvelle version `_vNN`. | AC-20 |
| MD-2 | Le lanceur NE DOIT s'ouvrir que si `len(sys.argv) == 1` ; tout argument conserve le comportement CLI v1.1.1. | AC-17 |
| MD-3 | Sans argument et sans affichage, le script DOIT basculer sur le run CLI par défaut avec la notice E10 (choix prudent et réversible ; alternative exit 3 + E7 citée, non retenue). | AC-17 |
| MD-4 | Une reprise DOIT restaurer plans `(index, début, durée)`, statuts gardé/exclu et musique ; les coupes et transitions sont recalculées, jamais relues du XML. | AC-20 |
| MD-5 | Le lanceur DOIT proposer les cinq groupes de champs et les deux boutons de D13, avec « Aperçu avant écriture » coché par défaut. | AC-19 |
| MD-6 | `-r/--resume PROJECT` est la seule option CLI ajoutée ; AC-13 est amendé en conséquence (décision opérateur enregistrée, non bloquante en dev). | AC-18 |
| MD-7 | Un projet repris illisible ou invalide DOIT produire E9 : message anglais, code 0 sans aperçu / 2 avec aperçu, rien d'écrit, pas de trace. | AC-20, AC-21 |
| MD-8 | La version cible est v1.2.0. | — |
| MD-9 | Les règles de sécurité de §2.14 (SEC-1..SEC-5) sont normatives et DOIVENT être en place avant l'implémentation. | AC-21 |
| MD-10 | MD-3 et MD-6 restent des décisions opérateur explicites (options alternatives citées, choix prudent retenu) ; rien ne bloque en dev. | — |

### 2.14 Règles de sécurité normatives (MD-9, pin ITSO)

| Id | Règle | Contrôle |
|---|---|---|
| SEC-1 | Le parseur de reprise DOIT rejeter (fail-closed) tout document contenant un DOCTYPE ou une ENTITY, avec un plafond de taille sur le fichier lu. | AC-21 |
| SEC-2 | Toute ressource relue depuis le XML DOIT être un chemin absolu, existant, à extension média, sans scheme (`scheme:` n'est jamais décodé). | AC-21 |
| SEC-3 | Tout `-i` passé à ffmpeg DOIT être accompagné de `-protocol_whitelist file,pipe`. | AC-21 (AC-14) |
| SEC-4 | Tout composant de chemin dérivé du XML DOIT être réduit à son basename avant usage. | AC-21 |
| SEC-5 | La sortie d'une reprise DOIT rester dans le dossier des vidéos choisi, sauf `-o` complet explicite. | AC-20 |

## 3. `retag_date.py`

Inchangé en v1.2.0 (§3 de la v1.1.0).

## 4. Ce que ce document ne couvre pas (modifié)

- « Persistance de la sélection dans un fichier » est **re-scopé dans le périmètre** via le canal de reprise `.kdenlive` (D12) : le projet `.kdenlive` lui-même est le seul fichier de persistance.
- Le reste de §4 de la v1.1.0 est inchangé : pas de changement des algorithmes de rythme et de transition, `retag_date.py` inchangé, pas de changement du format de document Kdenlive, aucune nouvelle dépendance tierce à l'exécution.

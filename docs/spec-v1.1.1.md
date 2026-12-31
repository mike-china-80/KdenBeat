# Spécification évoluée — montage_beat v1.1.1

Ce document décrit le comportement visé par la version 1.1.1. Il reprend `docs/spec-v1.1.0.md` et n'en diffère que par les sections listées ci-dessous : tout comportement non mentionné comme modifié reste celui de la v1.1.0. Comme dans la v1.1.0, ce document décrit des comportements, jamais des numéros de ligne.

Les mots-clés DOIT, NE DOIT PAS et PEUT sont à lire au sens de la RFC 2119.

## 1. Périmètre (modifié)

- **Python ≥ 3.9 est requis** (utilisation de `cancel_futures` à l'arrêt des pools de threads). Une boucle d'annulation de secours (`future.cancel()`) garde le code fonctionnel sur Python 3.8, mais la version supportée est 3.9+.
- Le reste de §1 de la v1.1.0 est inchangé.

## 2. `auto_beat.py`

### 2.2 Bloc `CONFIGURATION` (modifié)

| Constante | Valeur | Sens |
|---|---|---|
| `FFMPEG` | inchangé (v1.1.0) | exécutable ffmpeg |
| `FFPLAY` | `ffplay` du PATH, sinon `C:\Program Files\kdenlive\bin\ffplay.exe` | exécutable ffplay utilisé par l'aperçu |

`FFMPEG` et `FFPLAY` sont résolus **une seule fois** en chemins absolus au chargement du module : un résultat provenant du dossier courant ou du dossier des rushs est rejeté. Le chemin absolu de `FFPLAY` est passé à l'aperçu en paramètre.

### 2.5 Format de sortie et versionnage (modifié)

- L'écriture du projet est **atomique** : le contenu est d'abord écrit dans un fichier temporaire situé dans le même dossier que la destination, puis déplacé sur la destination finale (`os.replace`). La pré-vérification d'existence et le versionnage `_vNN` de la v1.1.0 sont conservés : un projet existant n'est jamais écrasé.
- Conséquence : une interruption pendant l'écriture ne laisse aucun fichier `.kdenlive` (ni temporaire, ni partiel) dans le dossier de destination.
- La longueur de chaque clip écrit est **bornée à la durée de la vidéo source** (la v1.1.0 ne bornait que le début du clip).

### 2.6 Comportement de sortie (modifié)

- Messages console (anglais) : inchangés, plus la ligne d'interruption ci-dessous.
- **Interruption (Ctrl+C) pendant l'analyse parallèle des vidéos** : les tâches non encore démarrées sont annulées, le pool est arrêté sans attendre les workers (`shutdown(wait=False, cancel_futures=True)` — un worker bloqué dans un décodage natif ne doit pas retarder la sortie), le message anglais `Analysis interrupted: no project written.` est affiché sur la sortie standard, aucun fichier projet n'est écrit, et le script se termine avec le **code 130**. `main()` vide les flux (`flush`) puis quitte immédiatement par `os._exit(130)`. Cette règle s'applique **avec et sans `-p`** : le chemin sans aperçu et le chemin d'aperçu partagent la même analyse parallèle.
- Les autres règles de §2.6 (erreurs d'entrée douces en code 0 sans `-p`, trace Python + code non nul pour une erreur d'analyse non gérée) sont inchangées.

### 2.8 Décisions de conception de l'aperçu (D1–D10)

D1–D7 sont ceux de la v1.1.0. Nouvelles décisions :

| Id | Décision |
|---|---|
| D8 | **Contrat d'interruption** (étend D7) : Ctrl+C pendant l'analyse parallèle annule les tâches en attente, arrête le pool sans attendre, affiche `Analysis interrupted: no project written.` (anglais) et sort avec le code **130**, avec ou sans `-p`. Aucun fichier projet n'est écrit. |
| D9 | **Lecture d'un extrait** : le lecteur principal est `ffplay`, appelé en liste d'arguments `ffplay -autoexit -ss <début> -t <durée> -i <chemin>` avec `-protocol_whitelist file,pipe` (jamais `shell=True` ; le chemin de la source reste la valeur de `-i`, même pour un nom de fichier commençant par `-`). `-t <durée>` vaut la durée effective courante du plan (override compris). Repli si `ffplay` est indisponible : un MP4 temporaire de l'extrait dans le dossier temporaire de l'aperçu, ouvert par le lecteur du système. Si aucun lecteur n'existe, le bouton est désactivé avec le texte « Lecture indisponible ». Les lecteurs lancés sont enregistrés et terminés (terminate puis kill) sur tous les chemins de sortie, y compris `Remplacer` et `Tout régénérer`, avant l'arrêt du pool et la suppression du dossier temporaire. |
| D10 | **Redimensionnement d'un plan = override de durée, pas de déplacement de coupe** : les positions de coupe restent fixées sur la grille des temps musicaux. Un plan raccourci laisse un `<blank>` ; un plan allongé ne peut déborder que dans un emplacement suivant exclu, sinon il est borné. Pas de 0,5 s, minimum 0,5 s. Les plans exclus ne sont pas redimensionnables. |

Hors périmètre de la v1.1.1 : changement des algorithmes de rythme et de transition, `retag_date.py`, format de document Kdenlive, persistance de la sélection dans un fichier. **Le choix d'une commande de lecture dans l'interface (D9) sort de la liste « Hors périmètre » de la v1.1.0 et entre dans le périmètre.**

### 2.9 Flux d'aperçu (F1–F6)

F1–F4 sont ceux de la v1.1.0, avec les précisions suivantes.

**F2 — Parcourir les plans (modifié)**
- L'ordre de tabulation est explicitement défini, par carte : `Garder → Exclure → Remplacer → Lire → − → durée → +`, puis la barre d'actions globale. Le focus visible vient du comportement par défaut de la boîte à outils.
- Un contrôle désactivé le signale **par son texte**, pas par la seule couleur.
- Les vignettes sont chargées sans jamais bloquer le fil de l'interface (`root.after`, avec garde contre les générations périmées) : aucun `.result()` synchrone sur le fil tkinter.

**F5 — Lire l'extrait d'un plan (nouveau)**
- Déclencheur : **Lire** sur une carte (fonctionne aussi sur un plan Exclu).
- Actions système : lecture bornée à `[début, début + durée effective courante]` selon D9 ; une seule lecture à la fois (démarrer une autre lecture arrête la précédente) ; tout changement d'état sur la carte en cours de lecture (±, Garder, Exclure) arrête la lecture, et la prochaine lecture repart bornée à la nouvelle durée effective. À la fin naturelle de l'extrait, le libellé repasse à « Lire ».
- Le son lu est celui de la **vidéo source**, pas celui de la musique.
- État résultant : l'extrait est joué ou arrêté ; rien n'est écrit.

**F6 — Allonger / réduire un plan (nouveau)**
- Déclencheur : **−** ou **+** sur une carte (infobulles « Réduire de 0,5 s » / « Allonger de 0,5 s »).
- Actions système : la durée effective du plan change par pas de 0,5 s, bornée à [0,5 s, max], où max = min(durée restante de la source − 0,5 s, règle de l'emplacement de D10). Les boutons sont désactivés aux bornes et sur les plans exclus (état visible par le texte). La largeur du rectangle de la timeline suit la durée effective.
- **Remplacer** conserve la durée courante mais la re-borne contre la nouvelle source ; **Garder** après **Exclure** et **Tout régénérer** réinitialisent les overrides (durée = intervalle de coupe).
- État résultant : la durée effective est mise à jour ; rien n'est écrit.

**F4 — Confirmer ou annuler (modifié)**
- Confirmer écrit le projet avec les seuls plans Gardés, en appliquant les durées effectives de F6 (écriture atomique de §2.5, mode `x` et versionnage `_vNN` conservés). Le contrat de retour de l'aperçu est une liste de triplets `(index, début, durée)` ou `None` (plan exclu) ; `write_project` accepte aussi les 2-uplets historiques `(index, début)` de la v1.1.0.

Libellés français de la fenêtre : `Garder`, `Exclure`, `Remplacer`, `Tout régénérer`, `Confirmer`, `Annuler`, `Lire`, `Arrêter`, `Lecture indisponible`, `−`, `+`.

### 2.10 États d'erreur de l'aperçu (E1–E8)

E1–E7 sont ceux de la v1.1.0. Nouveau :

| Id | Condition | Comportement | Code |
|---|---|---|---|
| E8 | aucun lecteur disponible (`ffplay` et ouverture système indisponibles) | Ce n'est **pas** un code de sortie : le bouton `Lire` de chaque carte est désactivé avec le texte « Lecture indisponible » | — (aperçu inchangé) |

Un Ctrl+C pendant l'aperçu relève de D8 (code 130) et la suppression du dossier temporaire des vignettes reste garantie (teardown de §2.9).

### 2.11 Critères d'acceptation de l'aperçu (AC-11..AC-16)

AC-1..AC-10 de la v1.1.0 restent valables. Nouveaux critères :

| Id | Critère |
|---|---|
| AC-11 | Ctrl+C pendant l'analyse parallèle : message `Analysis interrupted: no project written.`, code 130, aucun fichier `.kdenlive` écrit, arrêt du pool sans attendre (`wait=False`, `cancel_futures=True`), avec et sans `-p`. |
| AC-12 | Interruption pendant l'écriture du projet : aucun fichier `.kdenlive` (ni temporaire) n'est laissé ; un projet existant n'est jamais écrasé. |
| AC-13 | `python auto_beat.py --help` liste toujours `-d`, `-m`, `-o`, `--seed` et `-p`/`--preview` (aucune option ajoutée ni retirée en v1.1.1). |
| AC-14 | `Lire` joue exactement `[début, début + durée effective]` : argv `ffplay` en liste avec `-autoexit`, `-ss`, `-t`, `-i`, `-protocol_whitelist file,pipe`, jamais `shell=True` ; fonctionne sur un plan exclu ; une seule lecture à la fois ; « Lecture indisponible » si aucun lecteur (E8). |
| AC-15 | `−`/`+` modifient la durée effective par pas de 0,5 s, bornée à [0,5 s, max] ; boutons désactivés aux bornes et si exclu ; `Remplacer` re-borne sur la nouvelle source ; `Garder` après `Exclure` et `Tout régénérer` réinitialisent les durées. |
| AC-16 | Le projet écrit reflète les durées effectives : clip borné à la source, `<blank>` pour un plan raccourci, aucun chevauchement pour un plan allongé ; les 2-uplets historiques restent acceptés. |

Nouveaux contrôles d'acceptation du lot :

| Id | Contrôle |
|---|---|
| AC-P6 | L'interruption est sûre : AC-11 et AC-12 (code 130, arrêt non bloquant, écriture atomique). |
| AC-P7 | La lecture est sûre et bornée : AC-14 (forme de la commande, repli, lecteur unique, E8). |
| AC-P8 | Le redimensionnement est borné et écrit fidèlement : AC-15 et AC-16. |

### 2.12 Correspondance AC → AC-P (étendue)

La correspondance de la v1.1.0 (AC-1..AC-10 → AC-P1..AC-P5) est inchangée et étendue aux nouveaux critères :

| Critère | Contrôle |
|---|---|
| AC-11 | AC-P6 |
| AC-12 | AC-P6 |
| AC-13 | AC-P4 |
| AC-14 | AC-P7 |
| AC-15 | AC-P8 |
| AC-16 | AC-P8 |

## 3. `retag_date.py`

Inchangé en v1.1.1 (§3 de la v1.1.0).

## 4. Ce que ce document ne couvre pas

Inchangé (§4 de la v1.1.0).

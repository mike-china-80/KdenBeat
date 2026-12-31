# Spécification évoluée — montage_beat v1.1.0

Ce document décrit le comportement visé par la version 1.1.0. Il reprend `docs/spec-v1.0.0-current.md` (v1.0.0 = HEAD avant évolution) et n'en diffère que par les sections d'aperçu (§1, §2.1, §2.6, §2.7 et les nouvelles §2.8 à §2.12) : tout comportement non mentionné comme modifié reste celui de la v1.0.0. Les incréments suivants (code, tests, README) doivent se conformer à ce document.

Les numéros de version du logiciel (v1.0.0) sont distincts du format de document Kdenlive « 1.1 » écrit dans le projet généré et de la numérotation `_vNN` des fichiers de sortie.

Les mots-clés DOIT, NE DOIT PAS et PEUT sont à lire au sens de la RFC 2119.

## 1. Périmètre

Le dépôt contient deux scripts Python indépendants, plus un module d'interface chargé à la demande (`preview_ui.py`, tkinter de la bibliothèque standard) :

| Script | Rôle |
|---|---|
| `auto_beat.py` | Génère un projet Kdenlive (`.kdenlive`) : plans de rushs GoPro calés sur le rythme d'une musique. |
| `retag_date.py` | Réécrit la date d'enregistrement stockée dans des vidéos MP4. Inchangé en v1.1.0. |
| `preview_ui.py` | Fenêtre d'aperçu des plans sélectionnés, ouverte seulement par `auto_beat.py --preview`. |

Dépendances de `auto_beat.py` (voir `requirements.txt`, inchangé) : OpenCV (`cv2`), `librosa`, `numpy`, et un exécutable `ffmpeg`. L'aperçu n'ajoute aucune dépendance d'exécution tierce : il utilise `tkinter` (bibliothèque standard). `pytest` est une dépendance de développement uniquement (`requirements-dev.txt`).

## 2. `auto_beat.py`

### 2.1 Interface en ligne de commande

Commande : `python auto_beat.py [-h] [-d DIR] [-m MUSIC] [-o OUTPUT] [--seed SEED] [-p]`

Description affichée par l'aide : `GoPro montage cut on the beat, for Kdenlive.` L'aide est en anglais.

| Option | Argument | Rôle (texte d'aide) | Valeur par défaut |
|---|---|---|---|
| `-h`, `--help` | aucun | affiche l'aide et quitte | — |
| `-d`, `--dir` | `DIR` | folder containing the videos | `C:\202612_ski` (constante `WORKING_FOLDER`) |
| `-m`, `--music` | `MUSIC` | MP3 name in that folder, or full path | `Kaiser Chiefs - Na Na Na Na Naa (Official Video).mp3` (constante `MUSIC_FILE`) |
| `-o`, `--output` | `OUTPUT` | project name or full path | aucune valeur : projet numéroté dans le dossier des vidéos |
| `--seed` | `SEED` (entier) | random seed, to reproduce the shot selection | `None` : tirage aléatoire comme en v1.0.0 |
| `-p`, `--preview` | aucun | open the preview window to review the selected shots before writing the project | désactivé |

Il n'existe aucune autre option ni aucun argument positionnel. Les défauts de `-d` et `-m` sont affichés dans l'aide sous la forme `(default: ...)`; `-o`, `--seed` et `-p` n'affichent pas de défaut. Les textes d'aide de `--seed` et `-p` ci-dessus sont ceux que `--help` DOIT afficher. Sans `-p` ni `--seed`, le comportement est celui de la v1.0.0.

Exemples copiables :

```bash
python auto_beat.py
python auto_beat.py --dir "D:\ski_2027" --music "LonelyBoy.mp3"
python auto_beat.py --dir "D:\GoPro\ski2024\total" --music "bloc-party-banquet.mp3" -o "..\export\ski2024"
python auto_beat.py --preview
python auto_beat.py -p --seed 42 --dir "D:\ski_2027" --music "LonelyBoy.mp3"
```

### 2.2 Bloc `CONFIGURATION`

Ces constantes en tête de `auto_beat.py` fixent les paramètres du pipeline. Elles ne sont pas modifiables en ligne de commande.

| Constante | Valeur | Sens |
|---|---|---|
| `WORKING_FOLDER` | `C:\202612_ski` | dossier des rushs par défaut |
| `MUSIC_FILE` | `Kaiser Chiefs - Na Na Na Na Naa (Official Video).mp3` | musique par défaut |
| `OUTPUT_NAME` | `montage_ski_beat` | radical des projets numérotés `_v01`, `_v02`… |
| `FPS` | `59.94` | cadence des rushs (59.94 ou 29.97) |
| `WIDTH`, `HEIGHT` | `3840`, `2160` | résolution 4K UHD du projet |
| `BEATS_PER_SHOT` | `4` | temps musicaux par plan |
| `DISSOLVE_FRAMES` | `12` | durée du fondu court (≈ 0,2 s) |
| `TRANSITIONS` | `True` | `False` : coupes franches uniquement |
| `LUMAS` | dossier `data/kdenlive/lumas/HD` situé à côté de l'exécutable `kdenlive` (trouvé dans le PATH, sinon `C:\Program Files\kdenlive\bin`) | motifs de volet |
| `WIPES` | `linear_x.pgm`, `radial.pgm`, `clock.pgm`, `bi-linear_x.pgm`, `linear_y.pgm` | motifs de volet utilisés, en rotation |
| `PARALLEL_ANALYSES` | `10` | vidéos analysées en même temps |
| `FFMPEG` | `ffmpeg` du PATH, sinon `C:\Program Files\kdenlive\bin\ffmpeg.exe` | exécutable ffmpeg |

### 2.3 Paramètres du pipeline

| Étape | Règle |
|---|---|
| Découpe rythmique | Un plan couvre 4 temps (`BEATS_PER_SHOT`). Une coupe n'est gardée que si elle tombe au moins 0,8 s après la précédente. |
| Dernier plan | Si la fin de la musique est à plus de 1,0 s de la dernière coupe, la durée totale devient une coupe finale. |
| Transitions | Une transition par coupe, choisie selon l'énergie RMS du plan suivant comparée au précédent. Seuils : percentiles 33 et 66 des énergies des plans. |
| Montée de la musique | Si l'énergie du plan suivant dépasse ×1,25 celle du plan précédent : volet de 18 images, motif pris dans `WIPES` en rotation. |
| Partie intense | Sinon, si l'énergie est au moins égale au percentile 66 : coupe franche (0 image). |
| Partie calme | Sinon, si l'énergie est au plus égale au percentile 33 : fondu long de 36 images. |
| Entre-deux | Sinon : fondu court de `DISSOLVE_FRAMES` = 12 images. |
| Moments d'action | Seules les images clés des vidéos sont décodées (réduites en 160×90 niveaux de gris). Le score d'une image clé est la différence moyenne absolue avec la précédente. Les 50 % meilleurs scores sont gardés, au moins un. |
| Décodage | Essai avec le GPU NVIDIA (`-hwaccel cuda`); si ffmpeg échoue ou ne renvoie rien, nouvel essai sur CPU (message console). Un échec CPU lève `RuntimeError` (« ffmpeg could not read <chemin> »). |
| Filtre du catalogue | Seules les vidéos de plus de 3,0 s entrent dans le catalogue. |
| Fenêtre de plan | Un plan ne peut commencer à un instant `t` d'une vidéo que si `t` + durée du plan est inférieur à la durée de la vidéo moins 0,5 s. |

Si `TRANSITIONS` vaut `False`, aucune transition n'est calculée et tous les plans s'enchaînent en coupe franche.

### 2.4 Règle d'ordre

1. Les vidéos du dossier sont les fichiers `*.MP4` et `*.mp4` du dossier uniquement (sous-dossiers ignorés). Les doublons de casse sont fusionnés.
2. Le tri est chronologique : d'abord la date de création lue dans les métadonnées de la vidéo (`creation_time`), les vidéos sans date venant en dernier. La date Windows du fichier n'est pas utilisée.
3. À date égale, ou sans date, le tri suit le numéro GoPro `GXccnnnn` / `GHccnnnn` (cc = chapitre, nnnn = enregistrement) : ordre `GX010720`, `GX020720`, `GX030720`, puis `GX010721`. Le préfixe `J_` ne change pas l'ordre. Les autres noms de fichier viennent après les noms GoPro, triés par nom.
4. Les vidéos mises bout à bout forment une ligne de temps découpée en autant de tranches égales que de plans. Chaque plan est tiré parmi les moments d'action de sa tranche, sans recouvrir la fin du plan précédent. Sans moment d'action utilisable, le plan commence au début de la tranche (borné pour tenir dans la vidéo).

### 2.5 Format de sortie et versionnage

- Le fichier produit est un projet Kdenlive au format de document « 1.1 » : une piste vidéo V1 (son des rushs coupé), une piste musique A1, un fond noir, 4K UHD 59,94 i/s.
- Les transitions sont des mixages `luma` (volet, avec motif) ou `dissolve` (fondu), à cheval sur la coupe. La longueur du mixage est limitée par les images disponibles de part et d'autre et par le tiers de la durée des plans voisins ; en dessous de 2 images de demi-mixage, la coupe reste franche.
- Sans `-o`, le projet est créé dans le dossier des vidéos sous le nom `montage_ski_beat_vNN.kdenlive`, où NN est le plus grand numéro existant + 1, sur deux chiffres (`_v01`, `_v02`…).
- Avec `-o`, le chemin est relatif au dossier des vidéos (`--dir`), pas au dossier courant ; un chemin complet est conservé. L'extension `.kdenlive` est ajoutée si absente. Le dossier de destination est créé au besoin.
- Si le fichier demandé existe déjà, un numéro de version `_vNN` est ajouté à son nom ; un projet existant n'est jamais écrasé (ouverture en mode `x`).
- La numérotation `_vNN` des sorties est indépendante de la version du logiciel.

### 2.6 Comportement de sortie

- Messages console (anglais) : analyse du rythme, nombre de plans détectés sur la durée, progression de l'analyse des vidéos, puis `Done! Open '<chemin>' in Kdenlive.`
- Erreurs d'entrée non fatales : un dossier introuvable, l'absence de vidéo `.MP4`, ou une musique introuvable affichent un message sur la sortie standard, puis le script se termine avec le code 0 sans rien écrire.
- Une erreur d'analyse non gérée (par exemple `RuntimeError` de ffmpeg) fait échouer le script avec une trace Python et un code non nul.
- Sans `-p`, aucune interaction avec l'utilisateur : le script ne pose aucune question. Avec `-p`, la seule interaction est la fenêtre d'aperçu de §2.9 ; les codes de sortie du chemin d'aperçu sont ceux de §2.8 (D7) et §2.10.

### 2.7 Non-déterminisme

La sortie n'est pas déterministe. Le choix du moment d'action de chaque plan est un tirage aléatoire (module `random`, non initialisé) : deux exécutions sur les mêmes données donnent en général des projets différents. L'identifiant du projet et des séquences (UUID) et l'identifiant de document (horodatage) changent aussi à chaque exécution. Sans `--seed`, il n'existe pas de graine. Avec `--seed N`, le tirage des moments d'action est reproductible : deux exécutions sur les mêmes données et la même graine choisissent les mêmes plans (les identifiants UUID et l'horodatage restent différents).

### 2.8 Décisions de conception de l'aperçu (D1–D7)

| Id | Décision |
|---|---|
| D1 | L'interface est une fenêtre `tkinter` (bibliothèque standard, aucune dépendance ajoutée). Une interface web locale, une vidéo rendue, une planche-contact et Kdenlive comme aperçu sont écartés. |
| D2 | La commande de lancement de l'interface est le drapeau `-p`/`--preview` de `auto_beat.py`, combinable avec `-d`, `-m`, `-o` et `--seed`. Il n'y a pas de sous-commande. Sans `-p`, aucune interface n'est ouverte. |
| D3 | `--seed N` initialise le module `random` avant la planification des plans. Défaut `None` : tirage aléatoire comme en v1.0.0. La graine effective est affichée dans la console (`Seed: N`), de sorte que l'aperçu et le projet écrit coïncident. |
| D4 | Les documents sont en français, l'aide CLI reste en anglais. Le logiciel v1.1.0 n'est pas le format de document Kdenlive « 1.1 » ni la numérotation `_vNN` des sorties. |
| D5 | L'aperçu n'est pas destructif : rien n'est écrit avant Confirmer ; les vignettes vont dans un dossier temporaire (`tempfile.mkdtemp`), jamais dans le dossier des rushs ; l'écriture du projet garde le mode `x` et le versionnage `_vNN` de §2.5. |
| D6 | `pytest` est une dépendance de développement uniquement (`requirements-dev.txt`) ; `requirements.txt` est inchangé. |
| D7 | Codes de sortie du chemin d'aperçu : 0 succès ou annulation ; 1 échec dur d'analyse ; 2 erreur d'entrée douce ou erreur d'arguments argparse ; 3 pas d'affichage ou pas de `tkinter`. Le chemin sans `-p` garde les codes de §2.6. |

Hors périmètre de la v1.1.0 : changement des algorithmes de rythme et de transition, `retag_date.py`, format de document Kdenlive, persistance de la sélection dans un fichier, choix d'une commande de lecture dans l'interface.

### 2.9 Flux d'aperçu (F1–F4)

Seul `auto_beat.py -p` ouvre la fenêtre. Les plans affichés sont exactement ceux que la planification des plans de §2.4 produit : leur nombre vaut `len(cuts)-1`.

**F1 — Lancer l'aperçu**
- Déclencheur : l'opérateur exécute `python auto_beat.py --preview` (avec ou sans `-d`, `-m`, `-o`, `--seed`).
- Préconditions : dossier, vidéos `.MP4` et musique présents ; `ffmpeg` disponible ; affichage et `tkinter` disponibles (sinon E1–E7 de §2.10).
- Actions système : analyse du rythme, analyse des vidéos et planification des plans comme en v1.0.0 ; affichage de la graine ; création du dossier temporaire des vignettes ; extraction d'une image 160×90 par plan avec `ffmpeg` ; ouverture de la fenêtre.
- État résultant : la fenêtre « Aperçu des plans — {musique} — {N} plans sur {M} rushs » est ouverte ; aucun fichier de projet n'existe encore.
- Surface atteignable : ligne de commande, puis la fenêtre `tkinter`.

**F2 — Parcourir les plans**
- Déclencheur : la fenêtre est ouverte (après F1).
- Préconditions : la planification a produit au moins un plan.
- Actions système : la fenêtre affiche une timeline (grille des temps musicaux, repères de coupe, segments numérotés) et une liste défilante de cartes, une par plan, avec vignette 160×90, nom de la source, temps d'entrée et de sortie en `mm:ss.s`, position et durée en temps. Une vignette illisible est remplacée par un substitut sans interrompre l'affichage. Le statut d'un plan (Gardé ou Exclu) est indiqué par un texte, pas par la couleur seule.
- État résultant : l'opérateur voit tous les plans, tous au statut Gardé ; rien n'est écrit.
- Surface atteignable : fenêtre d'aperçu (souris et clavier, ordre de tabulation défini).

**F3 — Choisir les plans**
- Déclencheur : l'opérateur actionne **Garder**, **Exclure** ou **Remplacer** sur un plan, ou **Tout régénérer**.
- Préconditions : F2 affichée.
- Actions système : Garder et Exclure changent le statut du plan ; Remplacer retire un nouveau moment d'action dans la même tranche, en respectant `--seed`, et recalcule la vignette ; Tout régénérer refait un tirage de tous les plans. Ces actions ne touchent ni le disque du projet ni le dossier des rushs.
- État résultant : la liste des plans retenus est mise à jour ; la fenêtre reste ouverte.
- Surface atteignable : boutons de chaque carte et barre d'actions globale.

**F4 — Confirmer ou annuler**
- Déclencheur : l'opérateur actionne **Confirmer** ou **Annuler** (ou ferme la fenêtre, équivalent à Annuler).
- Préconditions : fenêtre ouverte ; pour Confirmer, au moins un plan Gardé.
- Actions système : Confirmer écrit le projet avec les seuls plans Gardés (écriture en mode `x`, nom versionné selon §2.5), affiche `Done! Open '<chemin>' in Kdenlive.`, supprime le dossier temporaire et sort avec le code 0. Annuler supprime le dossier temporaire, n'écrit aucun fichier et sort avec le code 0.
- État résultant : après Confirmer, un fichier `.kdenlive` existe ; après Annuler, le dossier des vidéos est inchangé.
- Surface atteignable : boutons Confirmer et Annuler de la fenêtre.

Libellés français de la fenêtre : `Garder`, `Exclure`, `Remplacer`, `Tout régénérer`, `Confirmer`, `Annuler`.

### 2.10 États d'erreur de l'aperçu (E1–E7)

Avec `-p`, les erreurs d'entrée douces de §2.6 sortent avec le code 2 au lieu de 0 (D7). Les messages sont ceux de la v1.0.0 lorsqu'ils existent.

| Id | Condition | Message exact (sortie standard, anglais) | Code |
|---|---|---|---|
| E1 | dossier introuvable | `Folder '<dossier>' not found!` | 2 |
| E2 | aucune vidéo `.MP4` | `No .MP4 video found in the folder!` | 2 |
| E3 | musique introuvable | `Music file '<chemin>' not found!` | 2 |
| E4 | `ffmpeg` introuvable | `ffmpeg not found: install it or add it to the PATH.` | 2 |
| E5 | catalogue vide (aucune vidéo de plus de 3,0 s) | `No usable video: every video is 3.0s or shorter.` | 1 |
| E6 | zéro coupe détectée | `No shot detected: the music is too short.` | 1 |
| E7 | pas d'affichage ou pas de `tkinter` | `Preview unavailable: no display or tkinter.` | 3 |

Un argument invalide (par exemple `--seed abc`) est refusé par argparse avec le code 2. Un échec de vignette n'est pas une erreur : un substitut est affiché (F2). Une erreur d'analyse non gérée (§2.6) reste une trace Python avec un code non nul.

### 2.11 Critères d'acceptation de l'aperçu (AC-1..AC-10)

| Id | Critère |
|---|---|
| AC-1 | `python auto_beat.py --help` liste `--seed` et `-p`/`--preview` avec les textes d'aide de §2.1. |
| AC-2 | Sans `-p` ni `--seed`, la sortie et le code de sortie sont ceux de la v1.0.0 et `import auto_beat` n'importe pas `tkinter`. |
| AC-3 | Avec `-p`, la fenêtre liste exactement `len(cuts)-1` plans. |
| AC-4 | Avec la même `--seed`, l'aperçu et le projet écrit contiennent les mêmes plans. |
| AC-5 | Exclure un plan puis Confirmer écrit un projet avec N−1 clips vidéo. |
| AC-6 | Annuler (ou fermer la fenêtre) ne crée aucun fichier et sort avec le code 0. |
| AC-7 | Avant Confirmer, aucun fichier n'est écrit dans le dossier des vidéos. |
| AC-8 | Les erreurs E1–E7 affichent le message exact de §2.10 et sortent avec le code indiqué. |
| AC-9 | Une vignette illisible affiche un substitut et ne fait pas échouer l'aperçu. |
| AC-10 | Confirmer applique le versionnage `_vNN` et ne remplace jamais un projet existant. |

Contrôles d'acceptation du lot d'aperçu :

| Id | Contrôle |
|---|---|
| AC-P1 | La fenêtre liste exactement `len(cuts)-1` plans, et l'aperçu coïncide avec le projet écrit sous `--seed`. |
| AC-P2 | Exclure puis Confirmer donne N−1 clips dans le XML ; Confirmer versionne sans écraser. |
| AC-P3 | Annuler ne crée aucun fichier ; rien n'est écrit avant Confirmer. |
| AC-P4 | Les chemins E1–E7 affichent le message exact et sortent avec les codes 2, 1 et 3 de D7 ; `--help` documente les nouvelles options ; sans `-p`, le comportement v1.0.0 est inchangé. |
| AC-P5 | Les vignettes ne vivent que dans le dossier temporaire ; un échec de vignette montre un substitut sans planter ; le dossier des rushs reste intact. |

### 2.12 Correspondance AC-1..AC-10 → AC-P1..AC-P5

Chaque critère AC-x est exécuté par exactement un contrôle AC-P. La correspondance est une fonction totale sur AC-1..AC-10 et surjective sur AC-P1..AC-P5 (une injection stricte est impossible : 10 sources pour 5 cibles).

| Critère | Contrôle |
|---|---|
| AC-1 | AC-P4 |
| AC-2 | AC-P4 |
| AC-3 | AC-P1 |
| AC-4 | AC-P1 |
| AC-5 | AC-P2 |
| AC-6 | AC-P3 |
| AC-7 | AC-P3 |
| AC-8 | AC-P4 |
| AC-9 | AC-P5 |
| AC-10 | AC-P2 |

## 3. `retag_date.py`

### 3.1 Interface en ligne de commande

Commande : `python retag_date.py [-h] [-d DIR] [-o OUTPUT | --apply | --restore] [file]`

Description affichée par l'aide : `Set the recording date of MP4 videos to now.`

| Option ou argument | Rôle (texte d'aide) | Valeur par défaut |
|---|---|---|
| `file` (positionnel, facultatif) | a single MP4 video to process | aucun : tous les MP4 du dossier |
| `-h`, `--help` | affiche l'aide et quitte | — |
| `-d`, `--dir DIR` | folder containing the videos | `C:\202612_ski` (constante `WORKING_FOLDER`) |
| `-o`, `--output OUTPUT` | name of the dated copy (needs a video file) | aucune valeur |
| `--apply` | write the new date | désactivé |
| `--restore` | put the original dates back | désactivé |

`-o`, `--apply` et `--restore` s'excluent mutuellement. `-o` sans fichier est refusé par argparse (« --output needs a video file », code 2).

Exemples copiables :

```bash
python retag_date.py video.mp4
python retag_date.py video.mp4 --apply
python retag_date.py video.mp4 --restore
python retag_date.py video.mp4 -o new.mp4
```

### 3.2 Sémantique

Seuls les champs de date des boîtes MP4 `mvhd`, `tkhd` et `mdhd` (création et modification, contenues dans `moov`, `trak`, `mdia`) sont réécrits, sur place, sans réencodage. Les données GoPro sont conservées. La nouvelle date est la date et l'heure locales courantes, sans microsecondes (origine MP4 : 1er janvier 1904).

| Mode | Effet |
|---|---|
| Sans option | Simulation : affiche pour chaque vidéo `nom: ancienne date -> nouvelle date`, ne modifie rien, puis indique qu'il faut relancer avec `--apply`. |
| `--apply` | Écrit la nouvelle date. Avant la modification de chaque vidéo, les valeurs d'origine sont enregistrées dans `retag_backup.json` dans le dossier des vidéos ; une vidéo déjà sauvegardée garde ses toutes premières valeurs. |
| `--restore` | Remet les dates d'origine lues dans `retag_backup.json`. Sans sauvegarde : message `No backup found: '<chemin>'`. Une vidéo absente du dossier est ignorée (`not found, skipped`). |
| `-o NOM` (avec un fichier) | Copie la vidéo sous un autre nom et date la copie seule ; l'original n'est pas modifié. Un nom sans dossier va à côté de la vidéo ; sans extension, celle de la vidéo est ajoutée. Si la copie existe déjà, rien n'est fait. |

Sans fichier, toutes les vidéos `*.mp4` et `*.MP4` du dossier (`--dir`) sont traitées. Avec un fichier, le dossier est celui du fichier et seul ce fichier est traité. Une vidéo sans champ de date est signalée et ignorée (`no date found`).

### 3.3 Comportement de sortie

- Messages sur la sortie standard, en anglais.
- Fichier ou dossier introuvable : message (`File '<chemin>' not found!` ou `Folder '<chemin>' not found!`) puis sortie avec le code 0, sans rien modifier.
- Seule une erreur d'arguments détectée par argparse produit un code non nul (2).

## 4. Ce que ce document ne couvre pas

Il ne décrit pas le comportement de Kdenlive lui-même ni l'installation de l'environnement, documentés dans `README.md`.

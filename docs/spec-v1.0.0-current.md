# Spécification actuelle — montage_beat v1.0.0

Ce document décrit uniquement le comportement observable aujourd'hui (v1.0.0 = HEAD actuel du dépôt, avant toute évolution). Il sert de base de comparaison à `docs/spec-v1.1.0.md`.

Les numéros de version du logiciel (v1.0.0) sont distincts du format de document Kdenlive « 1.1 » écrit dans le projet généré et de la numérotation `_vNN` des fichiers de sortie.

Les mots-clés DOIT, NE DOIT PAS et PEUT sont à lire au sens de la RFC 2119.

## 1. Périmètre

Le dépôt contient deux scripts Python indépendants :

| Script | Rôle |
|---|---|
| `auto_beat.py` | Génère un projet Kdenlive (`.kdenlive`) : plans de rushs GoPro calés sur le rythme d'une musique. |
| `retag_date.py` | Réécrit la date d'enregistrement stockée dans des vidéos MP4. |

Dépendances de `auto_beat.py` (voir `requirements.txt`) : OpenCV (`cv2`), `librosa`, `numpy`, et un exécutable `ffmpeg`.

## 2. `auto_beat.py`

### 2.1 Interface en ligne de commande

Commande : `python auto_beat.py [-h] [-d DIR] [-m MUSIC] [-o OUTPUT]`

Description affichée par l'aide : `GoPro montage cut on the beat, for Kdenlive.` L'aide est en anglais.

| Option | Argument | Rôle (texte d'aide) | Valeur par défaut |
|---|---|---|---|
| `-h`, `--help` | aucun | affiche l'aide et quitte | — |
| `-d`, `--dir` | `DIR` | folder containing the videos | `C:\202612_ski` (constante `WORKING_FOLDER`) |
| `-m`, `--music` | `MUSIC` | MP3 name in that folder, or full path | `Kaiser Chiefs - Na Na Na Na Naa (Official Video).mp3` (constante `MUSIC_FILE`) |
| `-o`, `--output` | `OUTPUT` | project name or full path | aucune valeur : projet numéroté dans le dossier des vidéos |

Il n'existe aucune autre option ni aucun argument positionnel. Les défauts de `-d` et `-m` sont affichés dans l'aide sous la forme `(default: ...)`; `-o` n'affiche pas de défaut.

Exemples copiables :

```bash
python auto_beat.py
python auto_beat.py --dir "D:\ski_2027" --music "LonelyBoy.mp3"
python auto_beat.py --dir "D:\GoPro\ski2024\total" --music "bloc-party-banquet.mp3" -o "..\export\ski2024"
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
- Aucune interaction avec l'utilisateur : le script ne pose aucune question.

### 2.7 Non-déterminisme

La sortie n'est pas déterministe. Le choix du moment d'action de chaque plan est un tirage aléatoire (module `random`, non initialisé) : deux exécutions sur les mêmes données donnent en général des projets différents. L'identifiant du projet et des séquences (UUID) et l'identifiant de document (horodatage) changent aussi à chaque exécution. Il n'existe pas de graine.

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

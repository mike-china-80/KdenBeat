# Guide Complet : Installation de Kdenlive (RTX 5080) & Montage GoPro Automatique sur le Rythme (`auto_beat.py`)

Ce guide récapitule l'installation propre de **Kdenlive** sous Windows 11, l'activation de l'accélération GPU (**NVIDIA RTX 5080 16 Go**), et l'utilisation du script Python **`auto_beat.py`** pour monter automatiquement tes vidéos de ski au rythme de la musique.

---

## 1. Installation de Kdenlive sous Windows 11

### Éviter le blocage Windows (Smart App Control)
La version du Microsoft Store (`Firawynix-Kdenlive`) tourne dans un bac à sable qui bloque l'accès au GPU et aux scripts Python. Il faut installer la version officielle :

1. **Désactiver le Contrôle intelligent des applications :**
   * Ouvre **Sécurité Windows** (*Windows Security*) > **Contrôle des applications et du navigateur** (*App & browser control*).
   * Clique sur **Paramètres du Contrôle intelligent des applications** (*Smart App Control settings*) et passe sur **Désactivé** (*Off*). *(Windows Defender Antivirus reste actif).*
2. **Installer Kdenlive officiel :**
   * Télécharge l'installateur officiel (`kdenlive-26.12.0.exe` ou version supérieure) depuis [kdenlive.org](https://kdenlive.org).
   * Lance l'installation normalement.

---

## 2. Configuration matérielle & IA (RTX 5080 - 16 Go VRAM)

### A. Stabilité & Performances 4K 60fps (GoPro)
Avec une RTX 5080, la lecture 4K/5.3K est fluide en natif. Désactiver ou limiter les proxies évite tout plantage à l'importation :
1. Va dans **Settings > Configure Kdenlive > Proxy Clips** et décoche **Enable proxy clips**.
2. Va dans **Settings > Configure Kdenlive > Environment** et passe **Concurrent threads** sur **`1`**.
3. À l'importation du premier rush GoPro, clique sur **Switch** lorsque Kdenlive propose d'adapter le projet au profil du clip (`4K UHD 2160p 59.94 fps`).

### B. Activation des plugins IA sur GPU (CUDA)
1. Va dans **Settings > Configure Kdenlive > Plugins**.
2. **Détourage & Suivi d'objet (SAM2) :**
   * Dans l'onglet **Object Detection**, clique sur **GPU Support**, sélectionne **CUDA 12.8** (ou **13.4**) et clique sur **Apply**.
   * Attends que `Plugin size` passe à ~3,2 GiB, rafraîchis la liste **Device** et sélectionne **`cuda` (NVIDIA GeForce RTX 5080)**.
   * Choisis le modèle **`Sam2.1_hiera_large`** et clique sur **Download models**.
3. **Sous-titrage automatique (Whisper) :**
   * Dans l'onglet **Speech To Text**, sélectionne **Whisper**, active le GPU, choisis le modèle **`large-v3`** ou **`turbo`** et clique sur **Download**.

### C. Exportation ultra-rapide (NVENC)
* Lors du rendu (**Project > Render**), ouvre la catégorie **Hardware Accelerated (experimental)** et sélectionne **NVENC H264 VBR** (le plus compatible).
* Les préréglages marqués d'une croix rouge (VAAPI, VideoToolBox) ne sont pas disponibles sur cette machine.

---

## 3. Préparation & Utilisation de `auto_beat.py`

### A. Installation des dépendances Python
Python **≥ 3.9** est requis. Ouvre **PowerShell** ou l'**Invite de commandes** sous Windows et installe les bibliothèques listées dans [requirements.txt](requirements.txt), depuis le dossier du projet :

```bash
pip install -r requirements.txt
```

### B. Le script `auto_beat.py`
Le code est dans [auto_beat.py](auto_beat.py). Le dossier, la musique et la sortie se passent en paramètres :

| Paramètre | Rôle | Valeur par défaut |
|---|---|---|
| `-d`, `--dir` | dossier des rushs GoPro, sans les sous-dossiers | aucun : dérivé du projet repris avec `-r`, sinon le dossier de travail intégré |
| `-m`, `--music` | nom du MP3 dans ce dossier, ou chemin complet ; répète `-m` pour enchaîner plusieurs morceaux | `Kaiser Chiefs - Na Na Na Na Naa (Official Video).mp3` |
| `-o`, `--output` | nom ou chemin complet du projet à créer | `montage_ski_beat_vXX.kdenlive` dans le dossier des rushs |
| `--seed` | graine entière pour reproduire la sélection des plans | aucune (tirage aléatoire) |
| `-p`, `--preview` | ouvre la fenêtre d'aperçu des plans avant d'écrire le projet | désactivé |
| `-r`, `--resume` | reprend un projet `.kdenlive` existant en lecture seule, puis écrit une nouvelle version | aucune |
| `-l`, `--shot-length` | durée moyenne d'un plan en secondes (0,8 à 30) : plus elle est courte, plus il y a d'extraits | 4 temps de la musique |
| `-v`, `--version` | affiche la version sur une seule ligne (`montage_beat v1.6.0`, lue dans [VERSION](VERSION)) et sort avec le code 0, avant tout autre traitement | aucune |

```bash
python auto_beat.py --dir "D:\ski_2027" --music "LonelyBoy.mp3"
```

#### Sans aucun argument : le lanceur graphique
Lancé **sans aucun argument**, `python auto_beat.py` ouvre la fenêtre « Lancer un montage » (tkinter, déjà fourni avec Python) :

* six groupes de champs : **« Durée moyenne d'un plan »** (vide = 4 temps), **dossier** (texte + « Parcourir… »), **musique** (texte + « Parcourir… », navigation ou saisie libre), **« Reprendre un projet existant »** (sélecteur de fichier `.kdenlive`), tirage **« Aléatoire »** (défaut) avec **« Graine »** entière optionnelle, **« Aperçu avant écriture »** cochée par défaut ;
* trois boutons : **« Lancer »** exécute le montage avec les paramètres saisis (aucune action de pipeline avant ce clic) ; **« Annuler »** — ou Escape, ou la fermeture de la fenêtre — ferme sans rien écrire et sort avec le code 0 ; **« À propos »** affiche la version lue dans le fichier [VERSION](VERSION) (`montage_beat`, `Version : v1.6.0`) sans rien écrire ;
* avec un projet repris valide dans « Reprendre un projet existant », **« Lancer »** est actif **sans saisir ni dossier ni musique** : ces deux champs sont pré-remplis en lecture seule avec « repris du projet » dans les légendes des groupes (dossier dérivé du projet, musique restaurée) ; vider la reprise réengage la saisie obligatoire.

Dès qu'un argument est présent (`-h`, `-d`, `-m`, `-o`, `--seed`, `-p`, `-r`, `-l`, `-v`), le lanceur n'est jamais ouvert et le comportement est celui de la ligne de commande. `-v`/`--version` affiche la version et termine immédiatement :

```bash
python auto_beat.py -v        # affiche : montage_beat v1.6.0  (code 0)
``` Sans argument mais sans affichage (ou sans `tkinter`), le script affiche `No display available: falling back to the default CLI run.` puis effectue le run CLI par défaut de la 1.1.1.

#### Le lecteur et la durée moyenne (depuis la 1.6.0)
Dans l'aperçu, **« Lire »** ouvre un lecteur sur le **rush original**, au début de l'extrait retenu. La partie retenue se déplace ou se redimensionne à la souris sur une frise zoomée, sous laquelle le rush complet est affiché en vignettes. Clavier : Espace (lecture/pause), ←/→ (une image), Maj+←/→ (une seconde), I et O (entrée et sortie), Origine, Entrée (valide), Échap (annule). Le son est la musique du montage, le son du rush, ou rien. **« Valider la partie »** applique le choix ; un plan exclu est réintégré.

Le nombre d'extraits se règle par la durée moyenne d'un plan : `-l 2` sur la ligne de commande, le champ du lanceur, ou **« Redécouper »** dans l'aperçu (les réglages des plans sont alors perdus, après confirmation). La durée est enregistrée dans le projet et reprise avec `-r`.

#### Reprendre un projet existant (`--resume`)
Avec `-r` (ou « Reprendre un projet existant » dans le lanceur), le projet `.kdenlive` indiqué est lu **sans jamais être modifié** : les plans `(index, début, durée)`, les statuts gardé/exclu et la musique sont restaurés (les coupes et les transitions sont recalculées), et si l'aperçu est actif la fenêtre s'ouvre pré-remplie. **Confirmer** écrit alors une **nouvelle** version `_vNN` — le projet source reste inchangé octet par octet ; **Annuler** n'écrit rien.

**Depuis la 1.3.0, `-r` seul suffit : ni le dossier ni la musique ne sont à saisir.** La musique est restaurée du projet (`chain_music`) et le dossier des rushs est dérivé du parent commun des vidéos du projet (repli sur le dossier du fichier `.kdenlive` ; si la dérivation échoue, E9, rien n'est écrit). Dans le lanceur, un projet repris valide rend « Lancer » cliquable sans saisir dossier ni musique, et pré-remplit ces deux champs en lecture seule avec « repris du projet » dans les légendes.

```bash
python auto_beat.py -r montage_ski_beat_v01.kdenlive
python auto_beat.py -r montage_ski_beat_v01.kdenlive -p --seed 42
```

Un projet illisible ou invalide produit le message anglais `Cannot resume: '<chemin>' is not a readable Kdenlive project.`, n'écrit aucun fichier, n'affiche aucune trace Python, et sort avec le code 0 (code 2 avec `-p`).

Exemple avec un projet de sortie en chemin relatif :

```bash
python auto_beat.py --dir "D:\GoPro\ski2024\total" --music "bloc-party-banquet.mp3" -o "export\ski2024"
```

Un chemin relatif passé à `-o` part du dossier des vidéos (`--dir`, ou du dossier dérivé de la reprise), pas du dossier courant : le projet créé est ici `D:\GoPro\ski2024\total\export\ski2024.kdenlive`. Un `-o` relatif qui se résout hors de ce dossier (par exemple avec `..`) est rejeté avant toute écriture ; un `-o` en chemin complet absolu reste accepté.

Chaque génération crée une nouvelle version dans ce dossier (`montage_ski_beat_v01.kdenlive`, `_v02`...), sans écraser les précédentes. Avec `-o`, le dossier de destination est créé au besoin ; si le fichier existe déjà, un numéro de version est ajouté.

### Aperçu des plans (`--preview`)
Avant d'écrire le projet, tu peux passer en revue les plans sélectionnés dans une fenêtre (tkinter, déjà fourni avec Python, aucune dépendance en plus) :

```bash
python auto_beat.py --preview
python auto_beat.py -p --seed 42 --dir "D:\ski_2027" --music "LonelyBoy.mp3"
```

La fenêtre montre une timeline et une carte par plan (vignette, source, temps d'entrée et de sortie). Pour chaque plan, **Garder**, **Exclure** ou **Remplacer** — les deux boutons restent présents sur chaque carte et le bouton actif porte un marqueur texte (`✓ Garder` / `✗ Exclure`), tout comme la timeline (`{n}✓` sur un plan gardé, `{n}✗` sur un plan exclu) : l'état n'est jamais indiqué par la seule couleur. Avant l'aperçu, avec un écran, une fenêtre « Préparation du montage » indique l'avancement en quatre étapes et propose « Annuler » (aucun projet écrit, code 130). **Tous les plans sont gardés par défaut** ; exclure un plan déclenche un remplissage automatique des seuls slots exclus pour couvrir la longueur de la chanson quand c'est possible (les plans nouvellement générés sont eux-mêmes excluables) ; **Tout régénérer** refait un tirage de tous les plans, après confirmation (second clic dans les 5 s). **Confirmer** écrit le projet avec les seuls plans gardés ; **Annuler** (ou fermer la fenêtre) n'écrit rien. Aucun fichier n'est créé avant la confirmation. S'il reste un trou, une boîte de dialogue propose deux choix — combler puis écrire, ou Annuler (choix par défaut) ; si la couverture de la chanson reste impossible, le message « Couverture impossible : … » s'affiche et l'écriture est bloquée. Grâce à la réallocation, la piste vidéo écrite ne contient **jamais de trou** quand au moins un plan est gardé.

Chaque coupe de la timeline est ornée d'un marqueur de transition dans une bande de slack étiquetée — **C** = coupe sèche, **F** = fondu (court 0,2 s / long 0,6 s), **B** = balayage (0,3 s) — avec la légende affichée sous la timeline. Chaque transition peut glisser dans sa bande (± la moitié de sa durée) autour de la coupe : le timing entre transitions n'est pas strict, tandis que les plans restent calés sur la grille de beats.

Chaque carte permet aussi de :

* **Lire** / **Arrêter** : joue exactement l'extrait du plan (de son entrée à entrée + durée) avec `ffplay`, ou à défaut via le lecteur du système. Le son lu est celui de la **vidéo source**, pas celui de la musique. Cela fonctionne aussi sur un plan exclu, une seule lecture est active à la fois, et si aucun lecteur n'est disponible le bouton est désactivé (« Lecture indisponible ») ;
* La fenêtre s'ouvre agrandie sur tout l'écran.
* **◀** / **▶** : décale le début et la fin du plan de 0,5 s dans la vidéo, sans changer sa durée ni sa place sur le rythme.
* **Exclure** retire le plan de son emplacement et déclenche le remplissage automatique de cet emplacement (réallocation du temps sur les autres captures) ; l'extrait exclu n'est jamais retiré pour cet emplacement (jusqu'à « Tout régénérer »), et s'il n'existe aucun autre extrait l'emplacement reste exclu avec le message « Trou restant » : il n'y a plus de comportement spécial à la troisième exclusion, et les exclusions ne sont jamais réinitialisées ;
* **À propos** (bouton de la barre d'actions, après « Annuler ») : affiche la version lue dans [VERSION](VERSION).
* **Combler les trous** : redonne à chaque plan sa durée complète et remplit les emplacements vides, de préférence avec un extrait filmé entre les deux plans voisins.
* **Frise :** clique sur le **+** vert d'un trou pour le remplir ; glisse un bloc sur un autre pour les échanger (ou sur un trou pour l'y déplacer) ; **Zoom +** / **Zoom −** (ou Ctrl + molette) avec l'ascenseur horizontal.
* **Barres rouges :** glisse-en une pour avancer ou reculer la coupe. Glisse un bloc dans le trou qui le précède pour le coller au précédent. La molette fait défiler la frise. Une coupe déplacée n'est pas retrouvée en reprenant le projet avec `-r`.
* **Ajouter un morceau…** : enchaîne une chanson après la musique actuelle. Tous les plans sont alors retirés au sort sur la nouvelle durée, **les réglages faits dans la fenêtre sont perdus** : ajoute les morceaux avant de retoucher. Le mélange est enregistré dans le dossier des vidéos (`mix_….flac`).
* **−** / **+** autour de la durée : allonge ou réduit le plan par pas de **0,5 s** (minimum 0,5 s). **Remplacer** re-borne la durée sur la nouvelle source ; **Garder** après **Exclure** et **Tout régénérer** réinitialisent les durées. Deux boutons **Avant** / **Après**, placés après `+`, choisissent la direction de l'allongement : **Après** (défaut) augmente la durée à début fixe ; **Avant** recule le début à fin fixe et augmente la durée d'autant, plafonné à début 0 s — le pas partiel restant est absorbé dans la durée et un marqueur `(début)` s'affiche — et sans jamais chevaucher un plan gardé. L'option active porte un marqueur texte (`✓ Avant` / `✓ Après`), jamais la seule couleur. **−** rogne toujours la fin, quelle que soit la direction. La direction revient à **Après** (début tiré restauré) sur « Garder » après « Exclure », « Remplacer », « Tout régénérer » et à l'ouverture d'une reprise ; elle n'est jamais écrite dans le projet.

Avec `--seed N`, la sélection est reproductible : la graine est affichée dans la console (`Seed: N`). Sans `--preview` ni `--seed`, le script se comporte comme en 1.0.0. Si aucun affichage ou `tkinter` n'est disponible, le script s'arrête avec le code 3. Un **Ctrl+C** pendant l'analyse des vidéos annule les tâches en attente, affiche `Analysis interrupted: no project written.` et se termine avec le **code 130**, sans écrire de projet.

Spécifications : [version actuelle 1.6.0](docs/spec-v1.6.0.md), [version 1.5.2](docs/spec-v1.5.2.md), [version 1.5.1](docs/spec-v1.5.1.md), [version 1.5.0](docs/spec-v1.5.0.md), [version 1.4.1](docs/spec-v1.4.1.md) (recheck soldé en 1.5.0, voir §6), [version 1.4.0](docs/spec-v1.4.0.md), [version 1.3.0](docs/spec-v1.3.0.md), [version 1.2.0](docs/spec-v1.2.0.md), [version 1.0.0](docs/spec-v1.0.0-current.md), [version 1.1.0](docs/spec-v1.1.0.md) et [version 1.1.1](docs/spec-v1.1.1.md). Historique : [CHANGELOG.md](CHANGELOG.md).

### C. Lancer le script
1. Place tes fichiers `.MP4` de GoPro et le fichier audio dans `C:\202612_ski`.
2. Exécute dans le terminal, depuis le dossier du projet :
   ```bash
   python auto_beat.py
   ```
   Sans argument, la fenêtre « Lancer un montage » s'ouvre : choisis le dossier et la musique, puis clique sur **« Lancer »**. Avec des arguments, la ligne de commande s'exécute directement (le lanceur n'est jamais ouvert).
3. Le script affiche le nom du projet généré, par exemple **`montage_ski_beat_v01.kdenlive`**.

Le script utilise le `ffmpeg` fourni avec Kdenlive et la carte NVIDIA pour analyser les vidéos. Il produit :

* des plans calés sur le rythme, dans l'ordre chronologique, d'après la date de création enregistrée dans chaque vidéo par la caméra (et non la date Windows, qui est celle de la copie) ;
* des transitions choisies selon l'intensité de la musique (coupe franche, fondu court ou long, volet) ;
* une piste musique, avec le son des rushs GoPro coupé.

---

## 4. Importation et Finitions dans Kdenlive

### Ouvrir le montage généré
* **En tant que projet complet :** Ouvre Kdenlive > **File > Open** > sélectionne la version voulue de **`montage_ski_beat_vXX.kdenlive`**.
* **En tant que séquence dans un projet existant :** **Project > Add Clip or Folder** > sélectionne la version voulue de **`montage_ski_beat_vXX.kdenlive`**.

### Retoucher les transitions
Les transitions sont déjà en place : tu peux les modifier ou les supprimer directement sur la timeline. Pour n'avoir que des coupes franches, mets `TRANSITIONS = False` dans [auto_beat.py](auto_beat.py).

### Exporter la vidéo
1. Ouvre **Project > Render**.
2. Dans **Output file**, choisis un fichier dans un **sous-dossier** `export` du dossier des rushs, par exemple `C:\202612_ski\export\montage_ski_beat_v01.mp4` (crée le dossier `export` la première fois). Reprends le numéro de version du projet pour ne pas écraser un export précédent.

   > **Important :** n'exporte jamais directement dans `C:\202612_ski`. Le script prend tous les `.MP4` de ce dossier : un montage exporté serait réutilisé comme un rush à la génération suivante. Les sous-dossiers, eux, sont ignorés.
3. Dans **Presets**, ouvre **Hardware Accelerated (experimental)** et sélectionne **NVENC H264 VBR**.
4. Coche **More options** et monte la qualité.
5. Laisse **Full project** coché et clique sur **Render to File**.

### Qualité de l'image après export
Le préréglage **NVENC H264 ABR** limite par défaut le débit à 6 Mbit/s, contre environ 60 Mbit/s pour les rushs GoPro. C'est trop peu pour de la 4K à 60 images/s, surtout avec la neige et les mouvements rapides.

* **Recommandé :** **NVENC H264 VBR**, avec **More options** coché et une qualité élevée.
* **Si tu préfères ABR :** coche **More options** et mets le débit au maximum proposé, **30000 kbit/s**.
* **Taille du fichier :** pour un montage d'environ 3 minutes, compte plusieurs centaines de Mo, voire plus d'un Go en qualité élevée.
* **YouTube :** garde une qualité élevée, car la plateforme recompresse la vidéo.

Si l'image reste mauvaise, note ce que tu vois (flou, blocs, couleurs ternes ou saccades) : les couleurs ternes et les saccades ont une autre cause que le débit.

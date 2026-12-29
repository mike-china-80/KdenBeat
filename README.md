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
* Lors du rendu (**Project > Render**), ouvre la catégorie **Hardware Accelerated (NVENC)** et sélectionne **MP4-H264/AAC (NVENC)** ou **MP4-H265/HEVC (NVENC)**.

---

## 3. Préparation & Utilisation de `auto_beat.py`

### A. Installation des dépendances Python
Ouvre **PowerShell** ou l'**Invite de commandes** sous Windows et installe les bibliothèques listées dans [requirements.txt](requirements.txt), depuis le dossier du projet :

```bash
pip install -r requirements.txt
```

### B. Le script `auto_beat.py`
Le code est dans [auto_beat.py](auto_beat.py). Les réglages se trouvent en tête du fichier :

* `WORKING_FOLDER` : dossier des rushs GoPro (`C:\202612_ski`), sans les sous-dossiers.
* `MUSIC_FILE` : fichier audio (`bloc-party-banquet.mp3`).
* `OUTPUT_FILE` : projet généré (`montage_ski_beat.kdenlive`), créé dans `WORKING_FOLDER`.

### C. Lancer le script
1. Place tes fichiers `.MP4` de GoPro dans `C:\202612_ski` et le fichier audio dans le dossier du projet.
2. Exécute dans le terminal, depuis le dossier du projet :
   ```bash
   python auto_beat.py
   ```
3. Le fichier **`montage_ski_beat.kdenlive`** est généré automatiquement.

---

## 4. Importation et Finitions dans Kdenlive

### Ouvrir le montage généré
* **En tant que projet complet :** Ouvre Kdenlive > **File > Open** > sélectionne **`montage_ski_beat.kdenlive`**.
* **En tant que séquence dans un projet existant :** **Project > Add Clip or Folder** > sélectionne **`montage_ski_beat.kdenlive`**.

### Ajouter les transitions automatiques entre tous les plans
1. Sélectionne tous les clips vidéo sur la timeline (**Ctrl + A**).
2. Va dans **Timeline > Current Track > Add Mix to All Clips** pour créer instantanément un fondu enchaîné entre chaque coupe musicale.

### Ajuster le son & exporter
1. Coupe ou baisse le son d'origine des rushs GoPro sur la piste vidéo (icône haut-parleur à gauche de la piste `V1`) pour laisser ressortir la musique.
2. Exporte ta vidéo via **Project > Render > Hardware Accelerated (NVENC) > MP4-H264/AAC (NVENC)**.

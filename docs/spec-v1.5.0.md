# Spécification évoluée — montage_beat v1.5.0

> Cette version reprend la v1.4.1 **après recheck** : la checklist §6 de la [spécification 1.4.1](spec-v1.4.1.md) est soldée (run ACP `87c7178fd4ce`), avec les preuves enregistrées dans [docs/tasks/v1.5.0.md](tasks/v1.5.0.md).

Ce document reprend `docs/spec-v1.4.1.md` et n'en diffère que par les sections ci-dessous : tout comportement non mentionné reste celui de la v1.4.1.

Les mots-clés DOIT, NE DOIT PAS et PEUT sont à lire au sens de la RFC 2119.

## 1. Demandes de l'opérateur (verbatim)

- « 1.5.0 »
- « on verifie que tout est bien délivré et je rechech 1.4.1 »
- « je veux un about qui donnes la version et en commande ligne -v »
- « je veux que 3 exclusions sucessive ne fassent plus ce comportement étrange qui reinit les exclusions »
- « je voudrais lors de l'eclusion d'une partie de vidéo que le temps soit réalloué a d'autre capture pour garder le temps total sur la durée de la chanson mais qu'il n'y ai jamais de trou dans la vidéo générée. »

## 2. `auto_beat.py`

### 2.1 Version affichée (nouveau — D33, MD-23/MD-24, SEC-8/SEC-9)

- **D33 (nouveau)** : le fichier `VERSION` placé à côté du module est l'unique source de vérité de la version. `read_version(path=None)` lit ce fichier (chemin dérivé de `__file__`, jamais influencé par l'utilisateur), valide le contenu contre `^v\d+\.\d+\.\d+$` et renvoie `"unknown"` si le fichier est absent ou invalide. `APP_VERSION = read_version()` est calculé à l'import.
- **`-v`/`--version`** : option argparse `action="version"`, ajoutée en dernier dans `build_parser()` ; elle affiche exactement une ligne sur stdout — `montage_beat v1.5.0` — et sort avec le code 0, en court-circuitant tous les autres arguments ; stderr reste vide, aucune fenêtre ne s'ouvre, rien n'est écrit. La règle du lanceur sans argument (D11/D13) est inchangée : `-v` est un argument explicite, le lanceur ne s'ouvre jamais.
- **AC-13 / AC-18 (amendés)** : `python auto_beat.py --help` liste désormais exactement **huit** options — `-h`, `-d/--dir`, `-m/--music`, `-o/--output`, `--seed`, `-p/--preview`, `-r/--resume` **et** `-v/--version`. Le texte d'aide de la CLI reste en anglais (une seule langue par surface).
- **SEC-8 / SEC-9 (nouvelles)** : la chaîne de version NE DOIT PAS entrer dans les arguments d'un sous-processus (test de régression `test_version_string_never_enters_a_subprocess_argv`) ; le chemin du fichier `VERSION` est dérivé de `__file__` et n'est jamais un paramètre utilisateur.

### 2.2 Écriture sans trou (amendé — D36, MD-27)

- **D36 (nouveau, MD-27)** : `write_project` exécute une passe de couverture avant l'émission de la playlist : l'intervalle de chaque emplacement exclu est recouvert par le prolongement du clip placé précédent (borné aux images de la source, le début étant ramené si besoin), et un emplacement exclu en tête étire le premier clip gardé jusqu'à la position 0. La piste V1 ne contient donc **aucun `<blank>`** dès qu'au moins un plan est gardé et que les sources sont assez longues ; les clips restent contigus image par image (`pos[i+1] == pos[i] + len[i]`), sans chevauchement, et la couverture totale gardée égale la durée de la chanson à `HOLE_TOLERANCE` (0,05 s) près.
- Le format du projet `.kdenlive` est inchangé ; la reprise (`-r`) d'un projet réalloué est sans perte (AC-42).

## 3. Lanceur et aperçu (`launcher_ui.py`, `preview_ui.py`)

### 3.1 Décisions (D34–D36)

| Id | Décision |
|---|---|
| D34 (nouveau) | **« À propos »** (MD-25, **amende D13**) : un bouton `À propos` (`messagebox.showinfo`, titre `À propos de montage_beat`, corps `montage_beat\nVersion : vX.Y.Z`) est ajouté **après « Annuler »** dans la barre d'actions du lanceur **et** de l'aperçu ; l'import de `auto_beat` y est paresseux. L'ordre de tabulation du lanceur passe de 12 à **13 slots** (`… → Lancer → Annuler → À propos`), par ajout en queue seulement. Dans l'aperçu, « À propos » arrête d'abord la lecture en cours. |
| D35 (nouveau) | **Plus d'absorption à la troisième exclusion** (MD-26, **amende D24 et AC-38**) : `MAX_EXCLUSIONS`, `ABSORBED`, la branche d'absorption de `exclude()` et le compteur `self.exclusions` (init, `keep()`, `fill_hole()`, `_regenerate_all_now()`) sont supprimés. `exclude()` se réduit à : arrêter la lecture, ajouter l'extrait à `rejected`, `kept[index] = False`, `fill_excluded()`, `refresh_all()`. Exclure le même emplacement 3 fois (ou plus) le laisse exclu, sans jamais réinitialiser les exclusions. `absorb()`/`release()` restent pour les chemins `SHORT_SLOT`. |
| D36 (nouveau) | **« Confirmer » sans jamais écrire de trou** (MD-27, **amende D31 et AC-46**) : avec un trou restant > 0,05 s, la fenêtre propose exactement deux choix — combler puis écrire / Annuler, **Annuler par défaut** — la branche « écrire avec les trous » est supprimée. Si la couverture reste impossible après remplissage (rushs plus courts que la chanson), le message `Couverture impossible : {hole:.1f} s restent sans plan — ajoutez des rushs utilisables.` s'affiche et « Confirmer » est bloqué. |

### 3.2 Flux (nouveau)

- **F14 — Voir la version :** `-v`/`--version` en ligne de commande, ou bouton « À propos » dans le lanceur ou l'aperçu.
- **F15 — Exclure sans réinitialisation :** chaque clic sur « Exclure » marque l'emplacement exclu et déclenche `fill_excluded()` ; aucune limite de trois exclusions, aucune réinitialisation.

## 4. Critères d'acceptation (AC-48..AC-52)

| Id | Critère |
|---|---|
| AC-48 | `-v` et `--version` affichent exactement une ligne stdout `montage_beat vX.Y.Z` (version lue dans `VERSION`), exit 0, stderr vide, rien d'écrit, aucun lancement ; `-v` combiné à d'autres options court-circuite quand même ; `--help` liste exactement 8 options ; `VERSION` absent ou invalide → `montage_beat unknown`. |
| AC-49 | Le bouton « À propos » existe après « Annuler » dans le lanceur et l'aperçu ; la boîte affichée a le titre `À propos de montage_beat` et le corps `montage_beat\nVersion : vX.Y.Z` contenant la chaîne du fichier `VERSION` ; `TAB_SLOTS` du lanceur vaut 13 ; dans l'aperçu, le clic arrête la lecture. |
| AC-50 | Exclure le même emplacement 3× puis 4× le laisse exclu, ne déclenche jamais d'absorption, `exclusions` n'existe plus comme attribut, et `fill_excluded()` s'exécute à chaque clic (MD-26, D24/AC-38 amendés). |
| AC-51 | `write_project` n'émet aucun `<blank>` sur V1 quand ≥1 plan est gardé : emplacement exclu au milieu, en tête ou en queue couvert ; contiguïté `pos[i+1] == pos[i] + len[i]` ; couverture totale == durée de la chanson à 0,05 s près ; même `--seed` deux fois → projet identique octet par octet ; la longueur des clips reste bornée à la source. |
| AC-52 | « Confirmer » avec un trou > 0,05 s affiche le dialogue à deux choix (défaut Annuler) ; « combler puis écrire » remplit puis écrit ; « Annuler » n'écrit rien ; sans trou, l'écriture est directe sans dialogue ; couverture impossible → message `Couverture impossible : …` et aucun projet écrit (D31/AC-46 amendés). |

## 5. Règles normatives épinglées (MD-23..MD-27) et sécurité (SEC-8..SEC-10)

| Id | Règle |
|---|---|
| MD-23 | `VERSION` est la source de vérité unique, lue à l'exécution via `read_version()` (chemin dérivé de `__file__`, validation `^v\d+\.\d+\.\d+$`, repli `"unknown"`). |
| MD-24 | `-v`/`--version` = argparse `action="version"`, une ligne stdout, exit 0, court-circuite tout ; census des options 7 → 8 ; aide CLI en anglais. |
| MD-25 | « À propos » après « Annuler » dans le lanceur et l'aperçu ; `TAB_SLOTS` 12 → 13 ; ordres de tabulation étendus par ajout en queue seulement. |
| MD-26 | L'absorption à la 3ᵉ exclusion (D24/AC-38) et les compteurs d'exclusions sont supprimés : une exclusion = marquer exclu + `fill_excluded()`. |
| MD-27 | Jamais de trou : passe de couverture dans `write_project` (zéro `<blank>` sur V1 si ≥1 plan gardé) ; « Confirmer » à deux choix, couverture impossible bloquée. |
| SEC-8 | La chaîne de version ne figure jamais dans les argv d'un sous-processus. |
| SEC-9 | Le chemin de `VERSION` est dérivé de `__file__`, jamais influencé par l'utilisateur. |
| SEC-10 | libsndfile CVE-2025-52194 via soundfile 0.14.0 (High, hors KEV) : réserve dev **R-2**, bloquante en prod uniquement. |

## 6. Amendements récapitulatifs

- **AC-13 / AC-18** : census des options CLI porté de sept à huit (`-v/--version` ajouté).
- **D13** : le lanceur gagne le bouton « À propos » ; ordre de tabulation 12 → 13 slots.
- **D24 / AC-38** : plus d'absorption à la troisième exclusion ; exclusion = remplissage automatique.
- **D31 / AC-46** : « Confirmer » avec des trous = deux choix (défaut Annuler), plus de « écrire avec les trous » ; couverture impossible bloquée.

## 7. Réservations (dev, non bloquantes)

- **R-1** essai manuel Kdenlive de la réallocation sans trou sur de vrais rushs — propriétaire : opérateur sur la machine de dev Windows ; réouverture : avant le tag `v1.5.0`.
- **R-2** CVE-2025-52194 (SEC-10) — propriétaire : developer ; réouverture : prochain bump de dépendances (bloquant en prod).
- **R-3** la suite pytest n'est mesurable que sur le `.venv` Windows pour le rendu final ; les mesures Linux du bac (baseline `8cd79dd` : 235 passed ; v1.5.0 : 260 passed) sont enregistrées dans [docs/tasks/v1.5.0.md](tasks/v1.5.0.md) — propriétaire : tester/documentalist.

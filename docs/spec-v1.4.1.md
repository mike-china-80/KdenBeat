# Spécification évoluée — montage_beat v1.4.1

> ⚠️ **Développement géré en dehors d'ACP à l'origine — recheck effectué en v1.5.0.**
> Ces évolutions n'avaient pas suivi la chaîne de la console d'orchestration (ACP) : pas de spécification préalable, pas de tâches, pas de revue indépendante, pas de registre de décisions ni de note de release. Ce document avait été rédigé **après** l'implémentation, par l'agent qui a écrit le code. La liste du §6 a été soldée lors du run ACP `87c7178fd4ce` (v1.5.0) : chaque item est coché avec sa preuve, ou réservé avec son propriétaire et sa condition de réouverture — voir §6 et [docs/tasks/v1.5.0.md](tasks/v1.5.0.md).

Ce document reprend `docs/spec-v1.4.0.md` et n'en diffère que par les sections ci-dessous : tout comportement non mentionné reste celui de la v1.4.0.

Les mots-clés DOIT, NE DOIT PAS et PEUT sont à lire au sens de la RFC 2119.

## 1. Demandes de l'opérateur (verbatim)

- « je dois pouvoir ajouter un autre morceau, bouger les début fin ou les marge s'auto-aligne ici j'ai un trou de 3s a combler et je ne sais pas le faire »
- « soit plus intelligents 3 exclusions font que l'in retire cette partie et soit on alonge soit on reprends quelques chose entre 2 autres parties »
- « aussi démarrage en full screen »
- « ajouter un plus dans un trou des possibilité de dépalcement des bloques »
- « un zoom sur ces bloque un ascenseur horizontal »

Retours après la première livraison :

- « je ne peux tjs pas bouger la barre ni la vidéo 29 etc »
- « je vais avori un trou dans le montage »

## 2. `auto_beat.py`

- `-m/--music` PEUT être répété : les morceaux sont joués dans l'ordre donné. Une seule occurrence garde le comportement v1.4.0. La liste des options de `--help` est inchangée.
- Plusieurs morceaux sont joints par ffmpeg (48 kHz stéréo) en `mix_<empreinte>.flac` dans le dossier des vidéos ; un mélange existant est réutilisé, jamais écrasé ; un fichier partiel est supprimé en cas d'échec. Chaque `-i` DOIT rester précédé de `-protocol_whitelist file,pipe` (SEC-3/B-1).
- Les coupes, les transitions, le projet et la reprise voient ce mélange comme une musique unique.
- Les transitions calculées DOIVENT être transmises à l'aperçu (correction : la frise n'affichait que des coupes franches).

## 3. Aperçu (`preview_ui.py`)

### 3.1 Décisions (D21–D32)

| Id | Décision |
|---|---|
| D21 | **Ouverture agrandie** : la fenêtre s'ouvre maximisée, barre de titre conservée. |
| D22 | **Décaler un extrait** : `◀` / `▶` déplacent le début et la fin de 0,5 s dans la source, à durée et position musicale inchangées, bornés à `0 ≤ début` et `début + durée ≤ durée source − 0,5 s`. L'ordre de tabulation par carte passe de 9 à **11 stops** (`… → Avant → Après → ◀ → ▶`), ce qui amende D18. |
| D23 | **Combler les trous** : chaque emplacement exclu ou vide reçoit un extrait, chaque plan raccourci retrouve la durée de son emplacement (début reculé si la source finit trop tôt). Les plans allongés sur des emplacements voisins sont conservés. |
| D24 | **Troisième exclusion d'un même emplacement** : le plan gardé précédent est allongé à sa place. Sans plan précédent, ou si sa source est trop courte, le comportement d'exclusion normal s'applique. « Garder » rend l'emplacement et raccourcit le plan allongé. Un extrait refusé n'est plus proposé pour cet emplacement par le tirage entre voisins. |
| D25 | **Tirage entre voisins** (`+` et « Combler les trous ») : l'extrait est pris entre la fin du plan gardé précédent et le début du suivant, de préférence sur un moment d'action. Faute de place, repli sur le tirage de l'emplacement. |
| D26 | **Frise** : `+` dans chaque trou ; glisser un bloc sur un autre les échange, sur un trou le déplace (les coupes ne bougent pas) ; un clic sur un bloc montre sa carte ; zoom ×1 à ×20 (boutons ou Ctrl + molette) avec ascenseur horizontal (Maj + molette). |
| D27 | **Ajouter un morceau** : après confirmation, la fenêtre se ferme, le mélange est créé, les coupes sont recalculées et l'aperçu rouvre avec un **tirage entièrement neuf**. Les réglages de la session sont perdus. |
| D28 | **Barres et blocs déplaçables** (correctif après livraison) : glisser une barre rouge déplace la coupe (durée minimale 0,5 s de chaque côté), ce qui **amende** la règle héritée « jamais un déplacement de coupe » ; glisser un bloc dans le trou qui le précède le colle au bloc précédent ; un `+` apparaît aussi dans le trou d'un plan raccourci ; la molette sur la frise la fait défiler. Les coupes déplacées ne sont appliquées qu'à « Confirmer » et **ne sont pas restaurées par `-r`**. |
| D29 | **Jamais de chevauchement** : un plan gardé s'arrête au plus au plan gardé suivant ; un emplacement vide affiche sa propre longueur ; une barre déplacée conserve la couverture des emplacements vides par le plan allongé. |
| D30 | **Petit emplacement vide** (moins de 1 s) : le `+` et « Combler les trous » allongent le plan précédent au lieu de tirer un plan minuscule ; sans plan précédent ou source trop courte, tirage normal. |
| D31 | **« Confirmer » avec des trous** : la fenêtre demande Oui (combler puis écrire), Non (écrire avec les trous) ou Annuler. |
| D32 | **Arrondi** : dans `write_project`, la longueur d'un plan est l'écart entre l'image de fin et l'image de position, pour ne plus laisser de trou d'une image. |

Le message « Trou restant » est recalculé après chaque modification.

### 3.2 Flux (F11–F13)

- **F11 — Fermer un trou :** clic sur `+` (un emplacement) ou « Combler les trous » (tous).
- **F12 — Réorganiser :** glisser-déposer un bloc gardé sur la frise.
- **F13 — Enchaîner un morceau :** « Ajouter un morceau… » → confirmation → choix du fichier → nouvel aperçu.

## 4. Critères d'acceptation (AC-34..AC-47) — tous **à vérifier**

| Id | Critère |
|---|---|
| AC-34 | `-m a.mp3 -m b.mp3` produit un projet dont la musique dure la somme des deux morceaux et qui s'ouvre dans Kdenlive sans avertissement. |
| AC-35 | La fenêtre s'ouvre maximisée et toutes les commandes d'une carte restent visibles. |
| AC-36 | `◀` / `▶` ne changent ni la durée ni la position, et la vignette suit le nouveau début. |
| AC-37 | Après « Combler les trous », aucun trou ne subsiste quand les sources le permettent. |
| AC-38 | À la troisième exclusion, le plan précédent couvre l'emplacement ; le projet écrit ne contient ni vide ni chevauchement. |
| AC-39 | Échange et déplacement de blocs : le projet écrit respecte la frise affichée. |
| AC-40 | Zoom et ascenseur : le clic et le glisser-déposer visent le bon bloc à tout niveau de zoom. |
| AC-41 | « Ajouter un morceau » puis « Confirmer » écrit un projet avec les deux morceaux. |
| AC-42 | La reprise (`-r`) d'un projet contenant un plan allongé sur plusieurs emplacements, ou un mélange, restitue l'état confirmé. |
| AC-43 | Une barre rouge et un bloc se déplacent à la souris ; le projet écrit suit les coupes déplacées. |
| AC-44 | Après toute suite de modifications, aucun plan gardé ne chevauche un autre. |
| AC-45 | Après « Combler les trous », un emplacement vide de moins de 1 s est couvert par le plan précédent. |
| AC-46 | « Confirmer » avec un trou pose la question de D31 et chaque réponse a l'effet annoncé. |
| AC-47 | Un projet écrit sans exclusion ne contient aucun trou, même d'une image. |

## 5. Points d'attention connus

1. **Écriture avant confirmation :** le mélange `.flac` est créé dans le dossier des rushs dès l'ajout, même si l'aperçu est ensuite annulé. Cela contredit l'intention « l'aperçu n'écrit rien dans le dossier des vidéos ». À arbitrer.
2. **Accessibilité :** le `+` de la frise et le glisser-déposer n'ont pas d'équivalent clavier (« Combler les trous » couvre seulement le remplissage).
3. **Chronologie :** un échange de blocs la rompt volontairement ; le repli de D25 peut aussi la rompre.
4. **Lanceur graphique :** un seul morceau possible.
5. **`-r` :** `-m` reste ignoré à la reprise.
6. **Aucun nouveau test automatisé** pour D21–D32. D29 et D30 ont été exercés par un script jetable (modifications aléatoires sur 60 montages fictifs, sans anomalie), non versé au dépôt. Deux tests existants ont été modifiés : l'un déclare les boutons `left` / `right`, l'autre simule la fenêtre d'aperçu.
7. **Tests :** 3 échecs présents avant ces changements (`test_resolve_binary_rejects_relative_results`, `test_round_trip_legacy_2tuples`, `test_default_folder_single_video`). `test_p3_generate_rejects_escaping_output_before_any_write` était instable parce qu'il ouvrait une vraie fenêtre ; il la simule désormais.
8. **Version :** `VERSION` est `v1.4.1` et le README pointe vers ce document.

## 6. Vérifications avant livraison de la v1.4.1 — soldées dans le run ACP `87c7178fd4ce` (v1.5.0)

Preuves enregistrées verbatim dans [docs/tasks/v1.5.0.md](tasks/v1.5.0.md) (baseline `pytest -q` mesurée sur `8cd79dd`, correspondance AC-34..AC-47 → tests, audit ITSO de la jonction ffmpeg). Chaque item est coché avec sa preuve ou réservé avec propriétaire et condition de réouverture ; aucun item n'est laissé sans disposition.

- [x] **Revue de code indépendante de `auto_beat.py` et `preview_ui.py`** — soldée par la chaîne ACP du run `87c7178fd4ce` : plan-review approuvé, tâches P1–P4 avec revues tester et ITSO indépendantes sur la branche `task/v1.5.0`. Preuve : commits `e8b54e3`, `7263488`, `c331773`, `a636968` et merges associés. Propriétaire : team_lead ; réouverture : tout changement de ces fichiers hors run ACP.
- [x] **Revue sécurité de l'appel ffmpeg de jonction des morceaux** — audit ITSO **CLEAN** : `combine_music` (`auto_beat.py:557`) place `-protocol_whitelist file,pipe` immédiatement avant chaque `-i` (`:573`) ; les six sites `-i` du dépôt sont épinglés par `test_ffmpeg_i_always_carries_protocol_whitelist` (test_auto_beat.py) et `test_regression_B1_whitelist_immediately_before_every_i_at_all_five_sites` (test_preview_ui.py), tous deux verts. Propriétaire : itso.
- [x] **Tests automatisés pour AC-34..AC-47** — correspondance AC → nom de test enregistrée dans [docs/tasks/v1.5.0.md](tasks/v1.5.0.md) §Evidence ; les AC sans test dédié (interactions glisser-déposer, zoom) restent couverts par l'essai manuel réservé ci-dessous. Suite mesurée : **260 passed** (Python 3.14.4, bac Linux). Propriétaire : tester.
- [x] **Analyse des trois échecs du point 7** — `test_resolve_binary_rejects_relative_results`, `test_round_trip_legacy_2tuples`, `test_default_folder_single_video` : échecs préexistants, spécifiques au `.venv` Windows (note de release v1.4.1 : « 232 passed, 3 failed », Python 3.14.5 Windows). Dans le bac Linux (Python 3.14.4), la baseline `8cd79dd` donne **235 passed, 0 failed** et la suite courante **260 passed, 0 failed** : les trois tests y passent. Disposition : non bloquants, sous surveillance sur le `.venv` Windows (réservation R-3). Propriétaire : tester ; réouverture : premier run `.venv` Windows enregistré verbatim dans la note de tâche suivante.
- [x] Cause de l'instabilité du point 7 corrigée. (déjà le cas à la relivraison)
- [ ] **Réservé R-1 — Essai manuel sur de vrais rushs, puis ouverture des projets produits dans Kdenlive (AC-34 à AC-47)** : non exécutable dans un bac sans affichage. Propriétaire : **opérateur sur la machine de dev Windows** ; condition de réouverture : essai manuel sur de vrais rushs avant le tag `v1.5.0`.
- [x] **Arbitrage des points 1 à 3 du §5** — enregistré dans [docs/tasks/v1.5.0.md](tasks/v1.5.0.md) §Evidence : point 1 (le mélange `.flac` est écrit dès l'ajout du morceau, avant confirmation) accepté tel quel en dev — c'est un cache réutilisé et jamais écrasé ; point 2 (pas d'équivalent clavier au `+` de la frise ni au glisser-déposer) accepté comme limitation connue ; point 3 (un échange de blocs rompt volontairement la chronologie) accepté par conception (D25/D28). Propriétaire : team_lead (dev rule 10).
- [x] `VERSION`, README, CHANGELOG et [note de release](releases/v1.4.1.md) alignés. (fait à la relivraison ; réalignés sur `v1.5.0` en v1.5.0)
- [x] **Reprise de ces changements dans le suivi ACP** — fait : run `87c7178fd4ce`, tâches P1-version-cli, P2-about-gui, P3-no-absorb-reset, P4-no-gap-reallocation, P5-v141-recheck-docs, branche `task/v1.5.0` ; registre des décisions [run-87c7178fd4ce](tasks/run-87c7178fd4ce-decisions.md).

# Spécification évoluée — montage_beat v1.5.2

> Hotfix de l'exclusion, développé **en dehors d'ACP** : à vérifier.

Ce document reprend `docs/spec-v1.5.1.md` et n'en diffère que par les sections ci-dessous.

## 1. Demandes de l'opérateur (verbatim)

- « t'as pas corrigé le exclude comme il faut il ne fonctionne plus correctement »
- « tu crées le hotfix et delivre » ; « le dernier hot fix n'est pas correct 1.5.1 » ; « toi tu crées v1.5.2 »

## 2. Cause

En 1.5.1, le remplacement d'un plan exclu n'était cherché que parmi les moments d'action de la tranche de l'emplacement, sans repli. Mesure sur un catalogue simulé (10 vidéos de 60 s, 40 plans de 4 s, 12 exclusions sur 10 tirages, soit 120 exclusions) : emplacement laissé vide 115 fois avec 2 moments d'action par vidéo, 82 fois avec 5, 12 fois avec 15. Avec le correctif : 2, 1 et 0.

## 3. Comportement

- **D41 (amende D37, D-5 et AC-54)** : si le remplissage automatique ne propose rien de nouveau pour l'emplacement exclu, un extrait est tiré entre les deux plans gardés voisins : moment d'action d'abord, sinon n'importe quel point de cet intervalle. La chronologie est conservée.
- **D42** : un extrait qui chevauche un extrait exclu de l'emplacement (même vidéo, débuts distants de moins que la durée de l'emplacement) n'est pas proposé.
- **D43 (amende D15)** : une exclusion ne remplit que l'emplacement qui vient d'être exclu ; les exclusions précédentes restent.
- Si l'intervalle entre les voisins ne contient rien d'autre, l'emplacement reste exclu avec le message « Trou restant » (comblé à l'écriture, MD-27).

## 4. Critères d'acceptation

| Id | Critère |
|---|---|
| AC-58 | Sans moment d'action, trois exclusions successives donnent à chaque fois un extrait sans chevauchement avec le refusé, placé avant le plan suivant. |
| AC-59 | Sans autre extrait possible entre les voisins, l'emplacement reste exclu. |
| AC-60 | Exclure un plan laisse exclus les emplacements exclus auparavant. |
| AC-61 | Un moment d'action chevauchant un extrait refusé n'est pas tiré. |

## 5. Points à vérifier

- [ ] Revue indépendante de `preview_ui.py` et `auto_beat.py`.
- [ ] Essai manuel sur de vrais rushs.
- [ ] Les tests existants de l'exclusion neutralisent le tirage entre voisins (`make_window(redraw=False)`) : à valider.
- Le tirage entre voisins n'est pas rendu identique par `--seed` entre deux sessions d'exclusions différentes.
- « Remplacer » ne tient pas compte des extraits exclus (inchangé).

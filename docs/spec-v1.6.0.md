# Spécification évoluée — montage_beat v1.6.0

> Développée **en dehors d'ACP** : à vérifier.

Ce document reprend `docs/spec-v1.5.2.md` et n'en diffère que par les sections ci-dessous.

## 1. Demandes de l'opérateur (verbatim)

- « ajoutes en 1.6.0 le fait que la lecture ouvre un lecteur qui lit original avec au momemnt de la selection et qui permet de choisir la partie retenue en la changeant avec la vidéo compette fait au mieux le plus poussé »
- « aussi en 1.6.0 mes le meiileur designer sur UX et aussi sur UI (il font le review de tout »
- « ajoutes aussi que l'on doit pouvoir chosir /faire varié le nombre d'extract via le temps moyen de prise »

## 2. Lecteur (`player_ui.py`)

- **D44** : « Lire » ouvre une fenêtre modale agrandie qui décode le rush original par un tube ffmpeg (`-protocol_whitelist file,pipe` avant chaque `-i`), avec NVDEC puis repli processeur. La lecture externe reste le repli de l'aperçu sans lecteur.
- **D45** : la partie retenue dure de 0,5 s à la place disponible avant le plan gardé suivant, et s'arrête 0,5 s avant la fin du rush. Glisser le milieu la déplace ; les poignées E et S la redimensionnent.
- **D46** : deux frises (environ 20 s autour de la partie, puis le rush complet avec vignettes), avec les autres plans du même rush et les extraits refusés ; les mêmes images qu'un autre plan sont signalées par un texte.
- **D47** : son au choix : musique du montage à la position du plan (défaut, en boucle), son du rush, muet.
- **D48** : valider applique entrée et durée et réintègre un plan exclu ; annuler après un changement demande confirmation.

## 3. Durée moyenne d'un plan

- **D49** : `-l SECONDES` (0,8 à 30), champ du lanceur (vide = 4 temps), « Redécouper » dans l'aperçu. Les coupes sont posées sur les temps les plus proches de la durée demandée, avec au moins 0,8 s entre deux coupes.
- **D50** : la valeur est enregistrée dans le projet (`kdenlive:docproperties.montage_beat_shot_length`) et relue avec `-r` quand `-l` est absent.
- La ligne de commande compte désormais 8 options (9 avec `-h`) et le lanceur 14 arrêts de tabulation.

## 4. Autres changements

- **D51** : « Garder » sur un plan gardé ne fait rien (amende D2).
- **D52** : « Annuler » dans l'aperçu confirme si l'état a changé.

## 5. Revue des designers

Appliqué : les points du lecteur, les défauts relevés à la relecture, la hauteur de la fenêtre de préparation.

Non traité, à arbitrer :
- « Entrée » annule encore l'analyse (comportement spécifié en 1.5.1) : les deux designers recommandent de le retirer.
- « Combler les trous » ramène à la durée de l'emplacement un plan raccourci, ou qui ne couvre qu'en partie l'emplacement suivant ; le lecteur l'annonce.
- Aperçu : deux boutons « Confirmer », frise peu contrastée et sans équivalent clavier, focus qui sort de l'écran, application non déclarée DPI (texte flou à 150 %).
- Lanceur et messages : codes « C-R » affichés, « Graine » en double, succès et erreurs en console seulement.
- Lecteur : pas d'aimantation sur les temps, de zoom réglable ni d'annulation pas à pas.

## 6. Points à vérifier

- [ ] Essai manuel complet sur de vrais rushs, son compris.
- [ ] Ouverture dans Kdenlive d'un projet redécoupé.
- [ ] Revue de code et sécurité indépendantes.

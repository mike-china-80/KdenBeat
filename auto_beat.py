import os
import glob
import random
import xml.etree.ElementTree as ET
from xml.dom import minidom
import cv2
import librosa
import numpy as np

# ================= CONFIGURATION =================
DOSSIER_VIDEOS = r"C:\202612_ski"               # Dossier contenant tes rushs GoPro (.MP4)
FICHIER_MUSIQUE = "bloc-party-banquet.mp3"    # Nom exact de ton fichier audio
FICHIER_SORTIE = "montage_ski_beat.kdenlive"

FPS = 59.94                        # Cadence de tes rushs GoPro (59.94 ou 29.97)
LARGEUR, HAUTEUR = 3840, 2160      # Résolution 4K UHD (ou 1920, 1080)
BEATS_PAR_PLAN = 4                 # Nombre de temps musicaux par clip (ex: 4 = 1 mesure)
DUREE_TRANSITION_IMAGES = 12       # Durée des fondus enchaînés (12 images ≈ 0.2s)
# =================================================

def analyser_beats(audio_path, beats_par_plan):
    print(f"Analyse du rythme de {audio_path}...")
    y, sr = librosa.load(audio_path, sr=None)
    duree_totale = librosa.get_duration(y=y, sr=sr)
    _, beat_frames = librosa.beat.beat_track(y=y, sr=sr)
    beat_times = librosa.frames_to_time(beat_frames, sr=sr)

    # Regrouper les beats (ex: toutes les 4 pulsations pour un rythme dynamique)
    coupes = [0.0]
    for i in range(beats_par_plan, len(beat_times), beats_par_plan):
        if beat_times[i] - coupes[-1] >= 0.8:  # Évite les plans trop courts (< 0.8s)
            coupes.append(float(beat_times[i]))
    if duree_totale - coupes[-1] > 1.0:
        coupes.append(float(duree_totale))
    return coupes, duree_totale

def trouver_moments_action(video_path):
    """Repère les segments où ça bouge le plus (descente rapide vs attente)"""
    cap = cv2.VideoCapture(video_path)
    fps = cap.get(cv2.CAP_PROP_FPS) or FPS
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    duree = total_frames / fps

    step = int(fps * 0.5)  # Échantillonne 2 fois par seconde pour aller vite
    scores = []
    prev_gray = None

    for f in range(0, total_frames, step):
        cap.set(cv2.CAP_PROP_POS_FRAMES, f)
        ret, frame = cap.read()
        if not ret:
            break
        small = cv2.resize(frame, (160, 90))
        gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
        if prev_gray is not None:
            diff = np.mean(cv2.absdiff(gray, prev_gray))
            scores.append((f / fps, diff))
        prev_gray = gray
    cap.release()

    # Garder le top 50% des moments les plus dynamiques
    scores.sort(key=lambda x: x[1], reverse=True)
    meilleurs_temps = [t for t, _ in scores[:max(1, len(scores) // 2)]]
    return duree, meilleurs_temps

def sec_to_frames(sec):
    return int(round(sec * FPS))

def generer_kdenlive():
    # set() : sous Windows, *.MP4 et *.mp4 trouvent les mêmes fichiers
    videos = sorted(set(glob.glob(os.path.join(DOSSIER_VIDEOS, "*.MP4")) +
                        glob.glob(os.path.join(DOSSIER_VIDEOS, "*.mp4"))))
    if not videos:
        print("Aucune vidéo .MP4 trouvée dans le dossier !")
        return
    if not os.path.exists(FICHIER_MUSIQUE):
        print(f"Fichier musique '{FICHIER_MUSIQUE}' introuvable !")
        return

    coupes, duree_audio = analyser_beats(FICHIER_MUSIQUE, BEATS_PAR_PLAN)
    print(f"{len(coupes)-1} plans rythmés détectés sur {duree_audio:.1f}s.")

    catalogue = []
    for v in videos:
        print(f"Analyse de l'action dans {os.path.basename(v)}...")
        duree_v, action_times = trouver_moments_action(v)
        if duree_v > 3.0:
            catalogue.append({"path": os.path.abspath(v), "duree": duree_v, "action": action_times})

    # Construction du fichier XML MLT / Kdenlive
    mlt = ET.Element("mlt", LC_NUMERIC="C", producer="main_bin", version="7.28.0")
    ET.SubElement(mlt, "profile", description="4K UHD 59.94 fps", width=str(LARGEUR),
                  height=str(HAUTEUR), progressive="1", sample_aspect_num="1",
                  sample_aspect_den="1", display_aspect_num="16", display_aspect_den="9",
                  frame_rate_num="60000", frame_rate_den="1001", colorspace="709")

    # Producers (sources vidéo + audio)
    for idx, item in enumerate(catalogue):
        prod = ET.SubElement(mlt, "producer", id=f"vid_{idx}")
        ET.SubElement(prod, "property", name="resource").text = item["path"]

    prod_audio = ET.SubElement(mlt, "producer", id="audio_music")
    ET.SubElement(prod_audio, "property", name="resource").text = os.path.abspath(FICHIER_MUSIQUE)

    # Playlists (piste vidéo et piste musique)
    pl_vid = ET.SubElement(mlt, "playlist", id="playlist_video")
    pl_aud = ET.SubElement(mlt, "playlist", id="playlist_audio")
    ET.SubElement(pl_aud, "entry", producer="audio_music", **{"in": "0", "out": str(sec_to_frames(duree_audio))})

    # Sélection des clips sur chaque intervalle musical
    for i in range(len(coupes) - 1):
        duree_plan = coupes[i + 1] - coupes[i]
        frames_plan = sec_to_frames(duree_plan)
        if frames_plan <= 1:
            continue

        vid = catalogue[i % len(catalogue)]  # Alterne entre tes différents rushs GoPro
        candidats = [t for t in vid["action"] if t + duree_plan < vid["duree"] - 0.5]
        debut_sec = random.choice(candidats) if candidats else max(0.0, (vid["duree"] - duree_plan) / 2)

        in_f = sec_to_frames(debut_sec)
        out_f = in_f + frames_plan - 1
        ET.SubElement(pl_vid, "entry", producer=f"vid_{i % len(catalogue)}", **{"in": str(in_f), "out": str(out_f)})

    # Assemblage final (Tractor)
    tractor = ET.SubElement(mlt, "tractor", id="main_tractor")
    ET.SubElement(tractor, "track", producer="playlist_video")
    ET.SubElement(tractor, "track", producer="playlist_audio", hide="video")

    # Sauvegarde propre
    xml_str = minidom.parseString(ET.tostring(mlt)).toprettyxml(indent="  ")
    with open(FICHIER_SORTIE, "w", encoding="utf-8") as f:
        f.write(xml_str)
    print(f"\nTerminé ! Ouvre '{FICHIER_SORTIE}' dans Kdenlive.")

if __name__ == "__main__":
    generer_kdenlive()
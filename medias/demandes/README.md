# Demandes aux outils vidéo

Un fichier `medias/demandes/<nom>.txt` = une commande, exécutée sur GitHub par le workflow « Outils vidéo ».
Le fichier est retiré une fois traité. En cas d'échec, `<nom>.error.txt` contient la fin de l'erreur.
Les lignes qui commencent par `#` sont ignorées.

| Commande | Résultat |
|---|---|
| `transcrire posts/<dossier>/reel.mp4` | `reel.srt` (sous-titres d'une ligne) et `reel.mots.json` (mot à mot, pour les sous-titres Hyperframes), à côté de la vidéo |
| `transcrire <fichier> --modele medium --contexte "Nvidia, SpaceX"` | Idem, plus précis (plus lent) ; `--contexte` aide Whisper à écrire les noms propres |
| `telecharger <url>` | Vidéo MP4 (1080p max) + fiche `.info.json` (auteur, licence, source) dans `medias/` |
| `telecharger <url> --audio` | Audio seul (M4A) |
| `sous-titrer posts/<dossier>/reel.mp4` | `reel.sous-titres.mp4` : la vidéo au format Reel avec sous-titres animés mot à mot (+ `reel.srt`, `reel.mots.json`) |
| `sous-titrer <vidéo> --transcription <vidéo>.mots.json` | Idem avec une transcription corrigée à la main (Whisper n'est pas relancé) |
| `hyperframes posts/<dossier>/hyperframes` | Rendu MP4 de la composition (`rendu.mp4` dans ce dossier, ou `--sortie <fichier.mp4>`) |

⚠️ yt-dlp : seulement des contenus qu'on a le droit de réutiliser (les nôtres, licence libre, domaine public),
et toujours créditer l'auteur (la fiche `.info.json` garde la source). Fichiers limités à 95 Mo (limite GitHub).
YouTube bloque souvent les serveurs de GitHub (« Sign in to confirm you're not a bot ») : l'erreur apparaît alors dans le `.error.txt`.

# Savoir Paraître : bot de posts Instagram

@savoirparaitre · « L'actu tech, sans le bruit. »

Chaque matin, le bot :
1. lit les flux RSS des sites tech (`config.json` → `feeds`) ;
2. demande à Claude (API Anthropic) de choisir l'actu du jour, de recouper les articles et de rédiger le visuel et la description
   (en format « post » : toutes les infos sont dans la description — faits clés, ce que ça change, question, source, hashtags) ;
3. cherche une photo de fond libre de droits : **Wikimedia Commons** (personnes, produits, lieux précis), puis **Unsplash**, puis **Pexels** (ambiances). Le crédit photo est ajouté automatiquement ;
4. génère le visuel en JPEG 1080×1350 selon la DA « Savoir Paraître » (planche identité Instagram) :
   - format **post** (par défaut) : une image « Post actu — titre choc » (photo + voile Nuit, ou fond Nuit sans photo) ;
   - format **carrousel** (option `"format": "carrousel"` dans `config.json`) : couverture, un point par slide sur fond Papier, slide de fin ;
5. l'enregistre dans `posts/` et, en mode auto, **le publie sur Instagram**.

Coût : GitHub Actions est gratuit pour un dépôt public. L'API Claude coûte environ quelques centimes par post. Unsplash et Pexels sont gratuits.

---

## 🆓 Mode gratuit (actif en ce moment)
Pas de clé API : chaque matin vers 7 h 47, une **tâche planifiée Claude** (comprise dans l'abonnement) choisit l'actu,
rédige le post et le dépose dans `queue/`. Le workflow **« Rendre les posts rédigés »** se lance alors tout seul :
photo (Wikimedia, Unsplash, Pexels), visuel DA Savoir Paraître, rangement dans `posts/`. La tâche Claude t'envoie
ensuite l'image et la description prêtes à publier.

Le workflow « Post du jour » (version API Claude) est en pause : voir le commentaire en haut de `.github/workflows/daily.yml`.

---

## ⚡ Test gratuit en 5 minutes (aucune clé, aucun paiement)
1. Crée un dépôt GitHub et envoies-y les fichiers (voir étape 1 ci-dessous ; un dépôt privé suffit pour le test).
2. Onglet **Actions** → « Test gratuit » → **Run workflow**.
3. Au bout de 2 minutes environ, clique sur le run, puis sur **post-test** en bas de page pour télécharger :
   `avec_photo/slide_1.jpg`, `sans_photo/slide_1.jpg` et `description.txt` (la description qui accompagne le post).

Le test utilise un texte d'exemple déjà écrit (pas l'API Claude) et une **vraie photo trouvée sur Wikimedia Commons**. Si tu as ajouté les clés Unsplash et Pexels, il les utilise aussi.

---

## Mise en place (environ 45 min, une seule fois)

### 1. Le dépôt GitHub
1. Crée un compte sur github.com si besoin, puis un **nouveau dépôt public** (ex. `INSTAGbot`).
   Il doit être public pour qu'Instagram puisse lire les images. Le dépôt ne contient aucune clé secrète.
2. Envoie tous les fichiers de ce dossier dans le dépôt (bouton « Add file → Upload files », en gardant le dossier `.github`).

### 2. Les clés API (Settings → Secrets and variables → Actions → *New repository secret*)
| Secret | Où l'obtenir |
|---|---|
| `ANTHROPIC_API_KEY` | console.anthropic.com → API Keys (ajoute quelques € de crédit) |
| `UNSPLASH_ACCESS_KEY` | unsplash.com/developers → New Application → « Access Key » |
| `PEXELS_API_KEY` | pexels.com/api → « Your API Key » |
| `IG_USER_ID` | voir étape 3 |
| `IG_ACCESS_TOKEN` | voir étape 3 |

Wikimedia ne demande pas de clé. Remplace seulement l'email de contact dans `config.json` → `user_agent` (c'est leur règle d'usage).

### 3. Instagram (pour la publication automatique)
1. Passe le compte Instagram en **compte professionnel** (Créateur ou Entreprise) et relie-le à une **Page Facebook**.
2. Sur developers.facebook.com, crée une app de type « Entreprise » et ajoute le produit **Instagram Graph API**.
3. Dans l'Explorateur de l'API Graph, génère un jeton avec les permissions `instagram_basic`, `instagram_content_publish`, `pages_show_list` et `pages_read_engagement`, puis convertis-le en **jeton longue durée**.
4. Récupère l'ID du compte Instagram : requête `me/accounts`, puis `{page-id}?fields=instagram_business_account`.
5. Enregistre ces deux valeurs en secrets `IG_USER_ID` et `IG_ACCESS_TOKEN`.

⚠️ Un jeton longue durée expire au bout d'environ **60 jours**. Pense à le renouveler, ou crée un « utilisateur système » dans Meta Business Suite pour obtenir un jeton qui n'expire pas.

### 4. Choisir le mode (Settings → Secrets and variables → Actions → onglet *Variables*)
- **Sans variable : mode validation (recommandé au début).** Le bot prépare le post chaque matin sans le publier.
  Pour le voir, ouvre le dossier `posts/` du dépôt ou télécharge le fichier joint au run (onglet Actions).
  Si le post te convient : onglet **Actions → « Publier un post validé » → Run workflow**, et colle le nom du dossier (ex. `posts/2026-12-02_spyware_appstore`).
- **Variable `PUBLISH_MODE` = `auto` : 100 % automatique.** Le bot publie lui-même chaque matin.

### 5. Premier essai
Onglet **Actions → « Post du jour » → Run workflow**. Au bout de 2 à 3 minutes, le dossier du post apparaît dans `posts/`.

---

## Personnaliser
- **Nom et pseudo** : `config.json` → `brand` et `handle`.
- **Heure** : `.github/workflows/daily.yml` → ligne `cron`. L'heure est en UTC : `40 6` donne 7 h 40 à Paris en hiver.
  Pour 2 posts par jour, ajoute une seconde ligne `- cron: "40 16 * * *"`.
- **Autre thème** (finance, faits divers…) : duplique le dépôt, puis change `theme`, `theme_description` et `feeds` dans `config.json`.
  Les règles de prudence (pas de conseil financier, présomption d'innocence, pas de nom de victime) sont déjà dans le prompt (`bot/writer.py`).
- **Sources photo** : `image_sources_order`. Avec `photo_dans_slides: false`, la photo n'apparaît que sur la couverture.
- **DA** : couleur Signal dans `accent` (planche : `#3D8BFF`, variantes `#3DDC97` ou `#FF7A3D`), phrase de fin dans
  `fin_titre` / `fin_mot_cle`. Les gabarits sont dans `bot/render.py` (palette Nuit, Encre, Brume, Papier ;
  titres Archivo condensé, texte Inter, tags JetBrains Mono).

## Outils de production vidéo
Quatre outils complètent la chaîne des Reels :

| Outil | Rôle |
|---|---|
| **FFmpeg** | Montage, encodage, extraction audio (déjà utilisé par les Reels et les films) |
| **yt-dlp** | Téléchargement d'une vidéo ou d'un son depuis une URL (contenus libres de droits ou à nous) |
| **Whisper** (faster-whisper) | Transcription : sous-titres `.srt` et horodatage mot à mot |
| **Hyperframes** | Vidéos écrites en HTML + GSAP, rendues en MP4 (motion design, sous-titres animés) |

Installation (une commande, sans risque à relancer) : `bash outils/installer.sh`, puis vérification avec
`python -m bot.outils verifier`, ou essai complet avec `python -m bot.outils essai`.

Usage :
```
python -m bot.outils transcrire posts/<dossier>/reel.mp4      # reel.srt + reel.mots.json
python -m bot.outils telecharger <url> [--audio]              # dans medias/
python -m bot.outils hyperframes <projet> [--sortie x.mp4]    # rendu d'une composition
```
Sur GitHub : déposer la commande dans `medias/demandes/<nom>.txt` (workflow « Outils vidéo », voir
`medias/demandes/README.md`). Lancer ce workflow à la main (Run workflow) fait un essai complet des 4 outils.

### Sous-titres animés
`python -m bot.outils sous-titrer posts/<dossier>/reel.mp4` crée `reel.sous-titres.mp4` : la vidéo au format Reel
(1080×1920 ; une vidéo horizontale est posée sur un fond flou d'elle-même), le son d'origine, et des sous-titres
de 2-3 mots où le mot prononcé ressort. Étapes conseillées pour un résultat soigné :
1. `python -m bot.outils transcrire <vidéo> --contexte "noms propres attendus"` ;
2. corriger à la main les mots mal entendus dans `<vidéo>.mots.json` (garder les horaires) ;
3. `python -m bot.outils sous-titrer <vidéo> --transcription <vidéo>.mots.json`.

**L'aspect évolue avec la DA** : tout se règle dans `outils/hyperframes/theme.css` (police, taille, couleurs,
ombre, position, effet sur le mot prononcé, flou du fond, variante « plaque »), sans toucher au code.
La couleur du mot prononcé suit l'`accent` de `config.json`, comme les posts. `--projet <dossier>` garde le projet
Hyperframes pour essayer un nouveau style en direct (`cd <dossier> && npx hyperframes preview`).

### Films stylisés : skill Lemo-Opuscar
Le skill Claude [Lemo-Opuscar](https://github.com/lemomo-ai/lemo-opuscar) (installé dans `.claude/skills/lemo-opuscar/`,
version notée dans `skills-lock.json`) fait réaliser à Claude un court film entièrement en code, dans l'un de ses
~100 styles (aquarelle, ukiyo-e, briefing satellite, vue éclatée de produit…). Il suffit de le demander dans une
session Claude sur ce dépôt, par exemple : « Fais un film de 30 s en style Satellite Briefing sur … ».
Au premier usage, il télécharge sa bibliothèque de styles dans `~/lemo-opuscar` et ses paquets (quelques secondes).
Il demande **FFmpeg 7 ou plus** : `outils/installer.sh` installe pour cela FFmpeg 8.1 (version statique officielle).
Mise à jour : `npx skills update lemo-opuscar`.

Whisper utilise le modèle `small` par défaut (466 Mo, téléchargé une fois depuis Hugging Face) ; `--modele medium`
est plus précis. Le fichier `.mots.json` s'importe tel quel dans un projet Hyperframes
(`npx hyperframes transcribe reel.mots.json`) pour des sous-titres animés mot à mot.

## Garde-fous intégrés
- Le bot ne garde que les photos sous licence libre (CC0, CC BY, CC BY-SA, domaine public), écarte les logos et crédite chaque photo sur la couverture et dans la légende.
- Il respecte les règles d'Unsplash (signalement du téléchargement, crédit du photographe).
- Il n'utilise que des faits présents dans les articles fournis. Le fichier `caption.txt` liste les sources pour que tu puisses vérifier.
- Il ne reprend pas deux fois le même article (`posts/history.json`).

## Test local (sans réseau)
```
pip install -r requirements.txt
python tests/offline_test.py
```

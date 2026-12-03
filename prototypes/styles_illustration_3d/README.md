# Prototype — styles « illustration animée » et « 3D légère » (03/12/2026)

Test non publié sur le thème du faux SMS de colis (voix Hugo : voix/test_styles/).
Validé par l'utilisateur : **illustration** (personnages simples inventés) et **3D légère** (three.js).
Rejeté : la version mixte.

- `ui.js` : écran du téléphone dessiné sur un canvas (notification, SMS, alerte, écran rassurant).
- `illu.js` : salon de nuit, personnage, gros plan main/pouce (SVG animé).
- `scene3d.js` : téléphone, colis, triangle d'alerte, bouclier en 3D (three.js, rendu WebGL logiciel).
- `main.js` / `index.html` : orchestration et sous-titres DA (Anton, mots-clés bleus).
- `render.py` : rendu image par image avec Playwright (`python3 render.py illu|3d`).

three.js n'est pas versionné ici : cloner https://github.com/mrdoob/three.js (dossiers build/ et examples/jsm/)
ou l'installer avec npm, puis adapter l'importmap de `index.html`.
Prochaine étape prévue : bibliothèque réutilisable (personnages, décors, objets 3D) pilotée par le script du Reel,
puis alternance des deux styles sur les Reels pour mesurer lequel plaît le plus.

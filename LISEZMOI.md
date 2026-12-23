# Maison Ravel : mode d'emploi

Site de démonstration d'un restaurant fictif, et base à réutiliser pour un vrai restaurant.

**La règle d'or** : on modifie `site.js` et le dossier `contenu/`, puis on lance la génération. On ne touche jamais au dossier `public/` : il est réécrit à chaque fois.

```bash
python3 outils/build.py
```

Pour voir le site sur son ordinateur (adresse http://localhost:8080) :

```bash
python3 outils/serveur.py
```

Ouvrir `public/index.html` d'un double-clic ne marche pas : il faut passer par cette commande.

## Adapter ce site à un autre restaurant en 5 étapes

### 1. Nom et coordonnées : `site.js`
Changer le nom, la ville, l'adresse, le téléphone (deux formats : lisible et `+33…`), l'email, les horaires, le SIRET et le médiateur. Pour un vrai restaurant :
- mettre `"indexation": true`, sinon Google n'affichera pas le site ;
- mettre `"demonstration": false` : les mentions « restaurant fictif » disparaissent de l'en-tête et du pied des pages ;
- retirer aussi les notes de fiction écrites dans les textes : `adresse.note` dans `site.js`, `lieu.note` et `infos.accesNote` dans `contenu/textes.json`, `origineViandes` dans `contenu/carte/plats.json`, et le premier paragraphe de `contenu/mentions-legales.md` ;
- remplacer tous les `[À COMPLÉTER : …]` (rechercher ce texte dans `site.js` et `contenu/`).

### 2. La carte : `contenu/carte/`
- `plats.json` : un plat = nom, prix, description, détail, allergènes, végétarien (`true` ou `false`), image.
- `menus.json` : menus dégustation et accords mets et vins.
- `boissons.json` : boissons.
- Allergènes possibles : gluten, crustacés, œufs, poisson, arachides, soja, lait, fruits à coque, céleri, moutarde, sésame, sulfites, lupin, mollusques.
- Changer de mois : le réglage `"mois"` de `site.js`. Les titres et le calendrier (`contenu/saisons.json`) suivent. Le reste des textes est dans `contenu/textes.json`.

### 3. Les images : `photos/` et `contenu/images.json`
1. Déposer les photos (JPG, 2400 px de large) dans `photos/`.
2. Dans `contenu/images.json`, mettre le nom du fichier, décrire la photo dans `alt`, régler `position` (partie à garder visible, par exemple `"50% 80%"`), et effacer `source` et `credit`.
3. Lancer :

```bash
python3 outils/photos.py
```

La grande scène de l'accueil demande 3 photos du même plat, appareil fixe. Dans `contenu/textes.json`, `centreX`, `centreY` et `largeur` disent où est l'assiette (0 à 1 : une part de la largeur ou de la hauteur). Sans ces photos, mettre `"actif": false` : la scène est retirée.

La première fois sur un nouvel ordinateur, installer l'outil photo :

```bash
python3 -m venv outils/.venv && outils/.venv/bin/pip install pillow
```

### 4. Le thème et le mouvement : `site.js`
- `"theme"` : `"sapin"` (vert profond), `"grenat"` ou `"ardoise"`.
- `"motion": { "intensite": … }` : `"expressif"`, `"sobre"` ou `"aucun"`.
- Pour un nouveau thème : modifier les couleurs en haut de `source/style.css`. La génération refuse un contraste trop faible.

### 5. Mise en ligne : Cloudflare Pages
1. Mettre l'adresse du site dans `"url"` de `site.js`, puis régénérer.
2. Envoyer le projet sur GitHub, puis dans Cloudflare : Workers et Pages, créer un projet Pages relié au dépôt.
3. Commande de build : laisser vide. Dossier de sortie : `public`.
4. Réservation : mettre l'adresse du service qui reçoit les demandes dans `"endpoint"`. Tant qu'elle est vide, le formulaire dit qu'il n'est pas branché. Le service reçoit du JSON et doit accepter les appels venant du site (CORS). Ne jamais écrire de clé secrète ici. Compléter ensuite `contenu/confidentialite.md`.

## Si la génération s'arrête
Elle explique le problème en français (virgule oubliée, titre trop long, lien cassé, allergène inconnu…) et laisse l'ancien site en place.

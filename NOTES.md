# Notes de construction

## Maquette : quelle source fait foi
Deux sources existent et se contredisent :
- le prototype `maison-ravel-prototype-v6.html` (dossier `maquette site/`, le plus récent) ;
- la planche « Maison Ravel · maquette » sur claude.ai (plus ancienne : polices Besley et Karla, rendus 3D, thèmes Estuaire, Potager, Criée, autres plats).

Choix : **le v6 fait foi** pour couleurs, polices, thèmes, plats, textes et mouvements. La planche sert pour ce que le v6 ne dessine pas : formulaire et ses 5 états, menu du téléphone, infos pratiques, pages légales, boissons, accords mets et vins. Ces éléments sont habillés avec les couleurs et polices du v6.

## Ajouts et écarts par rapport au v6
- Téléphone : l'en-tête montre « Menu » (planche) au lieu de deux liens, car il y a plus de pages.
- Ordinateur : lien « Infos pratiques » ajouté au menu.
- Pied de page plus complet (adresse, alcool, médiateur, pages légales).
- Bord des champs et des filtres un peu plus foncé (`--field`) : contraste minimum de 3 pour 1.
- Photos qui se découvrent : cachées avant leur animation. Dans le v6, elles apparaissaient, disparaissaient, puis revenaient.
- Emplacement « plan d'accès » de la planche : remplacé par la photo de la rue, faute de vraie adresse.
- Ouverture : attend la photo 1 s au maximum (2,5 s dans le v6). Elle joue à l'arrivée sur l'accueil depuis l'extérieur ; rien n'est stocké dans le navigateur pour le savoir.
- « Origine des viandes » ajoutée sous la carte (obligation des restaurants), marquée fictive.

## Mouvement
- Aucune bibliothèque. `source/app.js` et CSS, uniquement `transform` et `opacity`.
- Les valeurs du prototype sont des variables dans `source/style.css` (bloc 3). `SITE.motion.intensite` les multiplie : `sobre` = durées × 0,7 et amplitudes × 0,5 ; `aucun` = page fixe.
- La scène de l'assiette suit le défilement en JavaScript, comme le prototype : les animations CSS liées au défilement ne savent pas garder l'assiette au même endroit sur trois photos de cadrages différents.
- Mouvement réduit, sans JavaScript, ou script en panne : la scène devient une section normale, tout est lisible.
- Passage de page : `@view-transition`. Sans prise en charge par le navigateur, la page change normalement.

## Améliorations acceptées le 23/12/2026 (écarts avec la maquette)
- Allergies : une case d'accord apparaît dès que le champ est rempli. Donnée de santé, accord explicite obligatoire (RGPD, article 9).
- Moteurs de recherche : `"indexation": false` dans `site.js`. Le site reste ouvert par lien, depuis le portfolio par exemple. Pour un vrai restaurant, remettre `true`.
- Carré d'agneau : « panais fumé » remplace « aubergine fumée », hors saison en décembre. La photo ne change pas.
- Accueil : les photos 2 et 3 de la scène se chargent au premier défilement (530 Ko au départ avant, 259 Ko après). Si l'une manque, la précédente reste affichée.

## Barre et menu refaits le 23/12/2026 (demande d'Abdel, écart avec la maquette)
- La barre du haut reste visible partout. Son fond apparaît dès qu'on descend (`colle` sur `<html>`, 24 px). Hauteur : `--barre`.
- Téléphone : bouton « Menu » à deux traits, menu plein écran avec photo de la salle, horaires, téléphone, réservation. La photo ne se charge qu'à l'ouverture et disparaît sur les écrans très bas.
- Ordinateur : les liens restent dans la barre. « Réserver » passe dans la barre et remplace le bouton flottant.
- « Infos pratiques » devient « Infos et contact » dans le menu.
- La grande scène de l'accueil tient compte de la barre (`G.hb` dans `source/app.js`).

## Contrôles du 23/12/2026
- Intensités `sobre`, `expressif` et `aucun` générées et testées en 390 et 1440 : aucune erreur, aucun débordement.
- Tests faits sous Chromium. Safari et Firefox ne sont pas testés.
- L'outil de contraste signale l'en-tête clair de l'accueil : faux positif, il ne voit pas la photo sombre dessous.

## Hébergement (documentation Cloudflare Pages lue le 23/12/2026)
- Cloudflare retire tout seul `.html` des adresses : les liens sont écrits sans.
- `_headers` : quand deux règles visent le même en-tête, les valeurs sont collées avec une virgule. D'où un `Cache-Control` par dossier seulement.
- `404.html` à la racine : sans lui, Cloudflare renverrait l'accueil pour toute adresse inconnue.
- Mise en ligne réelle : Cloudflare Workers (fichiers statiques), comme les autres sites. Réglage dans `wrangler.jsonc`, publication à chaque `git push`.
- À vérifier après la première mise en ligne : `/index.html` doit mener à `/`.

### Affichage dans le portfolio (iframe)
`"cadreAutorise"` dans `site.js` : seul https://abdelben.fr peut afficher ce site dans une fenêtre (`frame-ancestors`). Vide = personne. Ne pas ajouter `X-Frame-Options` : il bloquerait aussi le portfolio.
Adresse prévue : https://restaurant.abdelben.fr

## Contenu fictif
Restaurant, adresse, chef, équipe, fournisseurs : inventés. Le téléphone 05 36 49 12 34 est dans une tranche réservée à la fiction. L'email finit par `.example`, qui ne peut pas exister.

## Polices
Marcellus et Hanken Grotesk, licence SIL Open Font License 1.1, textes dans `source/polices/`. Fichiers extraits du prototype.

## Photos
Licence Unsplash, téléchargées une fois, hébergées sur le site. Originaux dans `photos/` (hors du dépôt).

- Canard nappé : Urban Gyllström, https://unsplash.com/photos/MaWMfm-HCqQ
- Huîtres : Cathrine Skovly, https://unsplash.com/photos/PbbYN1Oaw78
- Dressage, troisième photo : Alfonso Betancourt, https://unsplash.com/photos/u3OOrE2jeHg
- Carottes rôties : Adam Jaime, https://unsplash.com/photos/oFljzK61O1s
- Poisson : Nima Naseri, https://unsplash.com/photos/RAUGKcReU8A
- Carré d’agneau : Hans Westbeek, https://unsplash.com/photos/449qWYYxEdo
- Risotto : Max Griss, https://unsplash.com/photos/D9fAmtjC284
- Crème brûlée : Orkun Orcan, https://unsplash.com/photos/xQFLBRdch_k
- Tarte meringuée : Alex Lvrs, https://unsplash.com/photos/aX_ljOOyWJY
- Fondant au chocolat : Agatha Landau, https://unsplash.com/photos/bq32j7wPwXY
- Dressage, première photo : Alfonso Betancourt, https://unsplash.com/photos/Bq44jpoeFf4
- Dressage, deuxième photo : Alfonso Betancourt, https://unsplash.com/photos/q4nWGwVM2Vk
- Salle : Miguel Joya, https://unsplash.com/photos/GJzCc1IfP5g
- Piliers de pierre : Oliver Guhr, https://unsplash.com/photos/EjHiN2KxTO4
- Four à bois : Ambitious Studio, Rick Barrett, https://unsplash.com/photos/4GNyMaoOV8c
- Marché : Peter Wendt, https://unsplash.com/photos/-r5KSMkyoSc
- Rue de Bordeaux : Josef Kali, https://unsplash.com/photos/BpqrHGSvzVo

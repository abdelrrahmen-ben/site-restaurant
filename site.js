// ============================================================
//  RÉGLAGES DU SITE. C'est le fichier à modifier en premier.
//  Après chaque changement : python3 outils/build.py
//  Règles : garder les guillemets droits "…" et les virgules.
//  Une ligne qui commence par // est une note, elle est ignorée.
// ============================================================
const SITE = {
  "nom": "Maison Ravel",
  "ville": "Bordeaux",
  "cuisine": "Cuisine de saison",
  "gammePrix": "€€€",

  // true = site de démonstration : la mention « restaurant fictif » s'affiche partout.
  "demonstration": true,
  "mentionDemo": "Site de démonstration, restaurant fictif",

  // Adresse publique, sans barre finale. Exemple : "https://monsite.pages.dev"
  // Vide = pas d'adresse canonique, pas de plan de site.
  "url": "https://restaurant.abdelben.fr",
  // Seul site autorisé à afficher celui-ci dans une fenêtre (iframe). Vide = personne.
  "cadreAutorise": "https://abdelben.fr",
  // false = demander à Google de ne pas afficher le site.
  "indexation": false,

  "telephone": "05 36 49 12 34",
  "telephoneLien": "+33536491234",
  "email": "reservation@maisonravel.example",
  "adresse": {
    "rue": "12, quai des Sardines",
    "codePostal": "33000",
    "ville": "Bordeaux",
    "note": "(adresse fictive)"
  },

  // jours : 1 = lundi … 7 = dimanche
  "horaires": {
    "joursOuverts": [2, 3, 4, 5, 6],
    "services": [
      { "nom": "midi", "debut": "12:00", "fin": "13:30" },
      { "nom": "soir", "debut": "19:30", "fin": "21:30" }
    ],
    "resume": "Du mardi au samedi, 12 h à 13 h 30 et 19 h 30 à 21 h 30.",
    "lignes": [
      ["Mardi à samedi, midi", "12 h à 13 h 30"],
      ["Mardi à samedi, soir", "19 h 30 à 21 h 30"],
      ["Dimanche et lundi", "Fermé"]
    ]
  },

  // Mois de la carte, de 1 à 12. Change les titres et le calendrier des saisons.
  "mois": 12,

  // Trois thèmes au choix : "sapin" (vert profond), "grenat", "ardoise"
  "theme": "sapin",

  // "expressif" (comme la maquette), "sobre" (plus court, plus discret), "aucun"
  "motion": { "intensite": "expressif" },

  "reservation": {
    // Adresse du service qui reçoit les demandes. Vide = service non branché.
    // Ne jamais mettre de clé secrète ici : ce réglage est visible par tous.
    "endpoint": "",
    "couvertsMax": 8,
    // Un créneau toutes les 30 minutes
    "pasMinutes": 30
  },

  "mediateur": "[À COMPLÉTER : nom et adresse du médiateur de la consommation]",
  "siret": "[À COMPLÉTER : SIRET]"
};

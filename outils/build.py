#!/usr/bin/env python3
"""Génère le site dans public/ à partir de site.js, contenu/ et source/.

    python3 outils/build.py

Ne modifiez jamais public/ à la main : tout y est réécrit à chaque lancement.
En cas d'erreur, rien n'est écrit : l'ancien site reste en place.
"""
import base64, hashlib, html, json, re, shutil, sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse

RACINE = Path(__file__).resolve().parent.parent
PUBLIC = RACINE / 'public'
MOIS = ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre']
ALLERGENES = {'gluten', 'crustacés', 'œufs', 'poisson', 'arachides', 'soja', 'lait', 'fruits à coque', 'céleri', 'moutarde', 'sésame', 'sulfites', 'lupin', 'mollusques'}
THEMES = ('sapin', 'grenat', 'ardoise')
# intensité : (multiplicateur des durées, multiplicateur des amplitudes)
INTENSITES = {'expressif': (1, 1), 'sobre': (.7, .5), 'aucun': (1, 1)}
ERREURS, ALERTES = [], []


def stop(msg):
    sys.exit('\nERREUR : ' + msg + '\nRien n\'a été modifié.')


# ---------- lecture des réglages et des contenus ----------
def lire_json(texte, nom):
    try:
        return json.loads(texte)
    except json.JSONDecodeError as e:
        stop(f'{nom}, ligne {e.lineno} : virgule ou guillemet manquant (ou en trop). Détail : {e.msg}.')


def lire_site():
    brut = (RACINE / 'site.js').read_text('utf-8')
    # on garde le nombre de lignes pour que les messages d'erreur soient justes
    sans_notes = re.sub(r'^\s*//.*$', '', brut, flags=re.M)
    m = re.search(r'const SITE\s*=\s*(\{.*\})\s*;?\s*$', sans_notes, re.S)
    if not m:
        stop('site.js : le bloc « const SITE = { … }; » est introuvable.')
    avant = sans_notes[:m.start(1)].count('\n')
    return lire_json('\n' * avant + re.sub(r',(\s*[}\]])', r'\1', m.group(1)), 'site.js')


def contenu(nom):
    return lire_json((RACINE / 'contenu' / nom).read_text('utf-8'), 'contenu/' + nom)


SITE = lire_site()
T, IMAGES, SAISONS = contenu('textes.json'), contenu('images.json'), contenu('saisons.json')
CARTE, MENUS, BOISSONS = contenu('carte/plats.json'), contenu('carte/menus.json'), contenu('carte/boissons.json')
if not (RACINE / 'source/images/tailles.json').exists():
    stop('les photos ne sont pas prêtes. Lancez d\'abord : python3 outils/photos.py')
TAILLES = json.loads((RACINE / 'source/images/tailles.json').read_text())
PLATS = {p['id']: p for p in CARTE['plats']}
MOTION = SITE['motion']['intensite']
if SITE['theme'] not in THEMES:
    stop(f'site.js, "theme" : choisir parmi {", ".join(THEMES)}.')
if MOTION not in INTENSITES:
    stop(f'site.js, "intensite" : choisir parmi {", ".join(INTENSITES)}.')
URL = SITE['url'].rstrip('/')
MOIS_NOM = MOIS[SITE['mois'] - 1]


# ---------- petites aides ----------
def prix(n):
    if not n:
        return 'offerte'
    return (str(n) if n == int(n) else f'{n:.2f}'.replace('.', ',')) + '\u00a0€'


JETONS = {
    'nom': SITE['nom'], 'ville': SITE['ville'], 'cuisine': SITE['cuisine'], 'mois': MOIS_NOM,
    'de_mois': ('d\'' if MOIS_NOM[0] in 'ao' else 'de ') + MOIS_NOM,
    'menu_min': prix(min(m['prix'] for m in MENUS['menus'])), 'menu_max': prix(max(m['prix'] for m in MENUS['menus'])),
    'couverts_max': str(SITE['reservation']['couvertsMax']), 'telephone': SITE['telephone'], 'email': SITE['email'],
    'siret': SITE['siret'], 'mediateur': SITE['mediateur'],
    'etat_reservation': '' if SITE['reservation']['endpoint'] else 'Sur ce site, le service de réservation n\'est pas branché : ce que vous tapez dans le formulaire n\'est envoyé nulle part.',
}


def jetons(s):
    def r(m):
        if m.group(1) not in JETONS:
            stop(f'jeton inconnu {{{m.group(1)}}} dans un texte. Jetons possibles : {", ".join(JETONS)}.')
        return JETONS[m.group(1)]
    return re.sub(r'\{([a-z_]+)\}', r, s)


def typo(s):
    """Apostrophes et espaces insécables à la française."""
    s = s.replace("'", '’')
    s = re.sub(r' ([:;?!€»])', '\u00a0\\1', s).replace('« ', '«\u00a0')
    s = re.sub(r'(\d) (h|cl)\b', '\\1\u00a0\\2', s)
    s = re.sub(r'\bh (\d)', 'h\u00a0\\1', s)
    return re.sub(r'\b0\d(?: \d\d){4}\b', lambda m: m.group(0).replace(' ', '\u00a0'), s)


def t(s):
    return html.escape(typo(jetons(s)), quote=False)


def a(s):
    return html.escape(typo(jetons(s)), quote=True)


def en_ligne(s):
    return re.sub(r'\[([^\]]+)\]\((https?://[^)]+)\)', r'<a href="\2" rel="noopener noreferrer">\1</a>', t(s))


def md(nom):
    out = []
    for ligne in jetons((RACINE / 'contenu' / nom).read_text('utf-8')).splitlines():
        if ligne.startswith('## '):
            out.append(f'<h2>{t(ligne[3:])}</h2>')
        elif ligne.strip():
            out.append(f'<p>{en_ligne(ligne)}</p>')
    return '\n'.join(out)


def img(nom, sizes, lazy=True, alt=None, attrs='', classe=True, differe=False):
    if nom not in IMAGES:
        stop(f'image « {nom} » absente de contenu/images.json.')
    if nom not in TAILLES:
        stop(f'image « {nom} » pas encore préparée. Lancez : python3 outils/photos.py')
    f, d = IMAGES[nom], TAILLES[nom]
    src = f'/images/{nom}-{[l for l in d["largeurs"] if l <= 800][-1] if d["largeurs"][0] <= 800 else d["largeurs"][0]}.webp'
    srcset = ', '.join(f'/images/{nom}-{l}.webp {l}w' for l in d['largeurs'])
    texte = a(f['alt'] if alt is None else alt)
    c = f' class="p-{nom}"' if classe is True else (f' class="{classe}"' if classe else '')
    lz = ' loading="lazy" decoding="async"' if lazy else ''
    s = f'data-src="{src}" data-srcset="{srcset}"' if differe else f'src="{src}" srcset="{srcset}"'
    return f'<img{c} {s} sizes="{sizes}" width="{d["l"]}" height="{d["h"]}" alt="{texte}"{lz}{attrs}>'


def cadre(nom, sizes, forme=''):
    return f'<div class="cadre{" " + forme if forme else ""}"><div>{img(nom, sizes)}</div></div>'


def tel():
    return f'<a href="tel:{SITE["telephoneLien"]}">{t(SITE["telephone"])}</a>'


def horaires():
    return '<dl class="horaires">' + ''.join(f'<div><dt>{t(j)}</dt><dd>{t(h)}</dd></div>' for j, h in SITE['horaires']['lignes']) + '</dl>'


def adresse(br=False):
    d = SITE['adresse']
    sep = '<br>' if br else ', '
    return f'{t(d["rue"])}{sep}{d["codePostal"]} {t(d["ville"])}' + (('<br>' if br else ' ') + t(d['note']) if d.get('note') else '')


RES = '<a class="btn" href="/reserver">Réserver une table</a>'
NAV = [('/', 'Accueil', 'Accueil'), ('/carte', 'La carte', 'La carte'), ('/lieu', 'Le lieu', 'Le lieu et l\'équipe'), ('/infos', 'Infos et contact', 'Infos et contact')]


# ---------- pages ----------
def accueil():
    x = T['accueil']
    titre = ''.join(f'<span class="masque"><span>{t(l)}{" " if i < len(x["titre"]) - 1 else ""}</span></span>' for i, l in enumerate(x['titre']))
    o = [f'''<section class="hero sombre"><div class="ph">{img(x["image"], "(min-width:900px) 76vw, 100vw", lazy=False, attrs=' fetchpriority="high"', classe="heros")}</div>
<div class="copy"><h1>{titre}</h1><p class="apres">{t(x["intro"])}</p><div class="ctas apres">{RES}<a class="lien" href="/carte">Voir la carte</a></div></div></section>''']
    s = x['scene']
    if s['actif']:
        if len(s['photos']) != 3 or len(s['etapes']) != 3:
            stop('contenu/textes.json : la scène de l\'accueil demande exactement 3 photos et 3 étapes. Sinon, mettre "actif": false.')
        plat = PLATS[s['plat']]
        photos = ''.join(img(p['image'], '(min-width:900px) 130vw, 160vw', attrs=f' data-cx="{p["centreX"]}" data-cy="{p["centreY"]}" data-w="{p["largeur"]}"', classe=f'f{i}') for i, p in enumerate(s['photos'], 1))
        coins = ''.join(f'<svg class="cn" viewBox="0 0 24 24" aria-hidden="true"><path d="{d}"/></svg>' for d in ('M-2 -2H24V0A24 24 0 0 0 0 24H-2Z', 'M26 -2V24H24A24 24 0 0 0 0 0V-2Z', 'M26 26H0V24A24 24 0 0 0 24 0H26Z', 'M-2 26V0H0A24 24 0 0 0 24 24V26Z'))
        etapes = ''.join(f'<div class="cap"><h3>{t(e["titre"])}</h3><p>{t(e["texte"])}</p></div>' for e in s['etapes'])
        o.append(f'''<section class="geste sombre" aria-label="{a(s["nom"])}"><div class="pin"><div class="lead"><h2>{"<br>".join(t(l) for l in s["titre"])}</h2></div>
<div class="win"><div class="inv">{photos}<div class="scrim"></div></div></div>{coins}{etapes}
<div class="fin"><h3>{t(plat["nom"])}</h3><p>{t(plat["description"])}</p><span class="prix">{prix(plat["prix"])}</span></div></div></section>''')
    v = PLATS[x['platVedette']]
    o.append(f'<section class="dire"><p>{t(x["phrase"])}</p></section>')
    o.append(f'<section class="sig">{cadre(v["image"], "(min-width:900px) 58vw, 100vw")}<div class="tx"><h2>{t(v["nom"])}</h2><p>{t(v["description"])}</p><span class="prix">{prix(v["prix"])}</span></div></section>')
    u = x['suite']
    cartes = ''.join(f'<li class="card"><div>{img(PLATS[i]["image"], "(min-width:900px) 620px, 78vw")}</div><p><span>{t(PLATS[i]["nom"])}</span> <span>{prix(PLATS[i]["prix"])}</span></p></li>' for i in u['plats'])
    o.append(f'<section class="strip" aria-label="{a("Plats {de_mois}")}"><div class="sp"><div class="sh"><h2>{t(u["titre"])}</h2><a class="lien" href="/carte">{t(u["lien"])}</a></div><ul class="tr" tabindex="0" aria-label="Plats, défilement horizontal">{cartes}</ul><div class="pg" aria-hidden="true"><i></i></div></div></section>')
    rangs = ''
    for p in SAISONS['produits']:
        barre = ''.join('<i class="{}"></i>'.format(('d' if m == SITE['mois'] else 'on') if m in p['mois'] else '') for m in range(1, 13)).replace(' class=""', '')
        etat = 'de saison' if SITE['mois'] in p['mois'] else 'hors saison'
        rangs += f'<div class="row"><b>{t(p["nom"])}</b><div class="bar" role="img" aria-label="{a(p["nom"] + ", " + etat + " en {mois}")}">{barre}</div></div>'
    o.append(f'<section class="season sombre"><h2>{t(SAISONS["titre"])}</h2><div class="mon" aria-hidden="true" data-mois="{SITE["mois"]}">{MOIS_NOM.capitalize()}</div><div><div class="months" aria-hidden="true">{"".join(f"<span>{m[0].upper()}</span>" for m in MOIS)}</div><div class="cal">{rangs}<div class="col-zone" aria-hidden="true"><div class="col"></div></div></div></div></section>')
    o.append(f'<section class="room" aria-label="La salle"><div>{img(x["salle"], "100vw")}</div></section>')
    d = x['four']
    o.append(f'<section class="duo sombre">{cadre(d["image"], "(min-width:900px) 54vw, 100vw")}<div class="tx"><h2>{t(d["titre"])}</h2><p>{t(d["texte"])}</p><a class="lien" href="/lieu">{t(d["lien"])}</a></div></section>')
    o.append(f'<section class="book sombre"><h2>{t(x["reserver"])}</h2><p>Demandez en ligne, ou appelez le {tel()}.</p>{RES}</section>')
    return '\n'.join(o)


def allergenes(liste, veg=False):
    inconnus = set(liste) - ALLERGENES
    if inconnus:
        stop(f'allergène inconnu : {", ".join(inconnus)}. Les 14 possibles : {", ".join(sorted(ALLERGENES))}.')
    s = t('Allergènes : ' + ', '.join(liste) + '.') if liste else 'Aucun des 14 allergènes à déclarer.'
    return f'<span class="al">{s}{" <strong>Végétarien</strong>" if veg else ""}</span>'


def carte():
    x = T['carte']
    menus = ''.join(f'<div><dt>{t(m["nom"])}</dt><dd>{prix(m["prix"])}</dd><dd class="d">{t(m["description"])}' + (f'<br>{t("Accords mets et vins :")} {prix(m["accord"])} en plus.' if m.get('accord') else '') + '</dd></div>' for m in MENUS['menus'])
    filtres = [('tout', 'Tout')] + [(r['id'], r['nom']) for r in CARTE['rubriques']] + [('v', 'Végétarien')]
    boutons = ''.join(f'<button type="button" data-f="{i}" aria-pressed="{"true" if i == "tout" else "false"}">{t(n)}</button>' for i, n in filtres)
    liste = ''
    for r in CARTE['rubriques']:
        liste += f'<h2 data-cat="{r["id"]}">{t(r["nom"])}</h2>'
        for p in (p for p in CARTE['plats'] if p['rubrique'] == r['id']):
            photo = f'<div class="dp">{img(p["image"], "100vw")}</div>' if p.get('image') else ''
            liste += f'''<article class="dish" data-cat="{r["id"]}" data-veg="{int(p["vegetarien"])}" data-p="{p["id"]}"><h3><button type="button" aria-expanded="false" aria-controls="d-{p["id"]}"><span class="top"><span class="nm">{t(p["nom"])}</span> <span class="pr">{prix(p["prix"])}</span></span> <span class="ds">{t(p["description"])}</span> {allergenes(p["allergenes"], p["vegetarien"])}</button></h3><div class="more" id="d-{p["id"]}">{photo}<p>{t(p["detail"])}</p></div></article>'''
    vues = [p for p in CARTE['plats'] if p.get('image')]
    photos = ''.join(img(p['image'], '(min-width:900px) 48vw, 1px', alt='', attrs=f' data-k="{p["id"]}"', classe=f'p-{p["image"]}' + (' on' if i == 0 else ''), differe=i > 0) for i, p in enumerate(vues))
    acc = MENUS['accords']
    boissons = ''.join(f'<li><span>{t(b["nom"])}</span><span class="pr">{prix(b["prix"])}</span>' + (f'<small>{t(", ".join(filter(None, [b["detail"], "allergènes : " + ", ".join(b["allergenes"]) if b["allergenes"] else ""])))}</small>' if b['detail'] or b['allergenes'] else '') + '</li>' for b in BOISSONS['boissons'])
    for b in BOISSONS['boissons']:
        allergenes(b['allergenes'])
    return f'''<section class="page carte"><div class="hd"><h1>{t(x["titre"])}</h1><p><span class="tactile">{t(x["aideTactile"])}</span><span class="souris">{t(x["aideSouris"])}</span></p>
<dl class="mn">{menus}</dl><div class="choix" role="group" aria-label="Filtrer la carte">{boutons}</div></div>
<div class="show" aria-hidden="true">{photos}</div>
<div class="rt"><p id="compte" class="petit" role="status">{len(CARTE["plats"])} plats affichés</p><div id="liste">{liste}</div>
<div class="annexes"><div class="annexe"><p class="petit">{t("Prix TTC, service compris.")} {t(CARTE["origineViandes"])}</p></div>
<div class="annexe"><h2>{t(acc["titre"])}</h2><p>{t(acc["texte"])}</p></div>
<div class="annexe"><h2>{t(BOISSONS["titre"])}</h2><ul>{boissons}</ul><p class="petit">{t(ALCOOL)}</p></div></div></div></section>'''


ALCOOL = 'L\'abus d\'alcool est dangereux pour la santé. À consommer avec modération.'


def creneaux():
    o, pas = '', SITE['reservation']['pasMinutes']
    m = lambda h: int(h[:2]) * 60 + int(h[3:])
    for s in SITE['horaires']['services']:
        o += f'<optgroup label="{a(s["nom"].capitalize())}">'
        for x in range(m(s['debut']), m(s['fin']) + 1, pas):
            o += f'<option value="{x // 60:02d}:{x % 60:02d}">{x // 60}\u00a0h' + (f'\u00a0{x % 60:02d}' if x % 60 else '') + '</option>'
        o += '</optgroup>'
    return o


def reserver():
    x, r = T['reserver'], SITE['reservation']
    if r['endpoint'] and not r['endpoint'].startswith('https://'):
        stop('site.js, "endpoint" : l\'adresse doit commencer par https://')
    err = lambda n: f'<span class="erreur" id="e-{n}" hidden></span>'
    couverts = ''.join(f'<option{" selected" if n == 2 else ""}>{n}</option>' for n in range(1, r['couvertsMax'] + 1))
    note = '' if r['endpoint'] else f'<p class="petit">{t("Démonstration : le service de réservation n’est pas branché, rien ne sera envoyé.")}</p>'
    return f'''<section class="res" data-sans-dock><div class="tx"><h1>{t(x["titre"])}</h1>
<noscript><p>{t("Le formulaire a besoin de JavaScript. Pour réserver, appelez le")} {tel()}.</p></noscript>
<div id="avis" class="avis-form" role="alert" tabindex="-1" hidden><strong></strong><p data-pour="erreur">{t("Vos informations sont conservées. Réessayez, ou appelez le")} {tel()} du mardi au samedi.</p><p data-pour="debranche">{t("Site de démonstration : rien n’a été envoyé et rien n’est réservé. Sur un vrai site, on appellerait le")} {tel()}.</p></div>
<form id="reservation" method="post" novalidate data-endpoint="{html.escape(r["endpoint"])}" data-jours="{",".join(map(str, SITE["horaires"]["joursOuverts"]))}" data-resume="{a(SITE["horaires"]["resume"])}">
<div class="grille trois"><div class="champ"><label for="date">Date</label><input id="date" name="date" type="date" required aria-describedby="e-date">{err("date")}</div>
<div class="champ"><label for="heure">Heure</label><select id="heure" name="heure" required aria-describedby="e-heure"><option value="">Choisir une heure</option>{creneaux()}</select>{err("heure")}</div>
<div class="champ"><label for="couverts">Nombre de couverts</label><select id="couverts" name="couverts" required aria-describedby="e-couverts">{couverts}</select>{err("couverts")}</div></div>
<div class="grille deux"><div class="champ"><label for="nom">Nom</label><input id="nom" name="nom" autocomplete="name" maxlength="80" required aria-describedby="e-nom">{err("nom")}</div>
<div class="champ"><label for="contact">Téléphone ou email</label><input id="contact" name="contact" autocomplete="email" autocapitalize="none" spellcheck="false" maxlength="120" required aria-describedby="e-contact">{err("contact")}</div></div>
<div class="champ"><label for="remarques">Remarques (facultatif)</label><textarea id="remarques" name="remarques" rows="3" maxlength="600"></textarea></div>
<div class="champ"><label for="allergies">Allergies (facultatif)</label><input id="allergies" name="allergies" maxlength="300" autocomplete="off"></div>
<div class="accord" id="accord" hidden><label for="accord_allergies"><input type="checkbox" id="accord_allergies" name="accord_allergies" value="oui" aria-describedby="e-accord_allergies"><span>{t("J'accepte que mes allergies soient transmises à la cuisine.")}</span></label>{err("accord_allergies")}</div>
<div class="piege" aria-hidden="true"><label for="site_web">Ne pas remplir</label><input id="site_web" name="site_web" tabindex="-1" autocomplete="off"></div>
<p class="petit">{t("Vos données servent uniquement à traiter cette réservation. Les allergies sont transmises à la cuisine.")} <a href="/confidentialite">Confidentialité</a></p>
<button class="btn" type="submit" disabled>Envoyer la demande</button>{note}</form>
<div id="fait" class="fait" tabindex="-1" hidden><h2>Demande envoyée</h2><p id="recap"></p><p>{t("Votre table n'est pas encore réservée : nous confirmons par")} <span id="moyen">téléphone</span> avant la veille.</p><a class="btn" href="/carte">Voir la carte</a></div></div>
<aside class="cote" aria-label="Autres façons de réserver"><div class="cadre"><div>{img(x["image"], "(min-width:900px) 420px, 1px")}</div></div><p class="appel">{t(x["appel"])} {tel()}.</p>{horaires()}</aside></section>'''


def lieu():
    x = T['lieu']
    o = [f'<section class="lh"><h1>{t(x["titre"])}</h1><p>{t(x["intro"])}</p>' + (f'<p class="nt0">{t(x["note"])}</p>' if x.get('note') else '') + '</section>',
         f'''<div class="wide">{img(x["image"], "100vw", lazy=False, attrs=' fetchpriority="high"')}</div>''',
         '<dl class="facts">' + ''.join(f'<div><dt>{t(l)}</dt><dd>{t(c)}</dd></div>' for c, l in x['chiffres']) + '</dl>']
    for i, b in enumerate(x['blocs']):
        c = 'bl' + (' sombre' if b.get('sombre') else ' inverse' if i % 2 else '')
        lien = f'<a class="lien" href="{b["lien"][1]}">{t(b["lien"][0])}</a>' if b.get('lien') else ''
        o.append(f'<section class="{c}">{cadre(b["image"], "(min-width:900px) 54vw, 100vw", b.get("forme", ""))}<div class="tx"><h2>{t(b["titre"])}</h2>{"".join(f"<p>{t(p)}</p>" for p in b["textes"])}{lien}</div></section>')
    e = x['equipe']
    o.append(f'<section class="team"><h2>{t(e["titre"])}</h2>' + ''.join(f'<div><h3>{t(p["nom"])}</h3><p>{t(p["texte"])}</p></div>' for p in e['personnes']) + '</section>')
    g = x['galerie']
    noms = {p['image']: p['nom'] for p in CARTE['plats'] if p.get('image')}
    figs = ''.join(f'<figure{" class=w" if f == "large" else ""}><div>{img(n, "(min-width:900px) 620px, 80vw", classe=False)}</div><figcaption>{t(noms.get(n, IMAGES[n]["alt"]))}</figcaption></figure>' for n, f in g['images'])
    o.append(f'<section class="sv"><h2>{t(g["titre"])}</h2><div class="gal" tabindex="0" role="group" aria-label="Plats, défilement horizontal">{figs}</div><div class="track" aria-hidden="true"><div class="thumb"></div></div><div class="gn"><button type="button" data-d="-1">Image précédente</button><button type="button" data-d="1">Image suivante</button></div></section>')
    v = x['venir']
    o.append(f'<section class="venir">{cadre(v["image"], "(min-width:900px) 38vw, 100vw")}<div class="tx"><h2>{t(v["titre"])}</h2><p>{adresse()}.<br>{t(T["infos"]["acces"])}</p>{horaires()}<p>{t("Téléphone :")} {tel()}</p>{RES}</div></section>')
    return '\n'.join(o)


def infos():
    x = T['infos']
    return f'''<div class="infos"><h1>{t(x["titre"])}</h1>
<section><h2>Nous joindre</h2><p class="tel">{tel()}</p><p><a href="mailto:{SITE["email"]}">{SITE["email"]}</a></p>{RES}</section>
<section><h2>Horaires</h2>{horaires()}</section>
<section><h2>Adresse et accès</h2><p>{adresse(True)}</p><p class="doux">{t(x["acces"] + " " + x.get("accesNote", ""))}</p>{cadre(x["image"], "(min-width:900px) 30vw, 100vw")}</section></div>'''


def legal(cle, fichier):
    demo = f'<p class="demo">{t(SITE["mentionDemo"])}</p>' if SITE['demonstration'] else ''
    return f'<article class="legal">{demo}<h1>{t(T[cle]["titre"])}</h1>{md(fichier)}</article>'


def erreur404():
    x = T['erreur404']
    return f'<section class="perdu"><h1>{t(x["titre"])}</h1><p>{t(x["texte"])}</p><a class="btn" href="/carte">Voir la carte</a></section>'


def tete(chemin):
    liens = lambda k: ''.join(f'<a href="{n[0]}"{" aria-current=page" if n[0] == chemin else ""}>{t(n[k])}</a>' for n in NAV)
    reserver = '' if chemin == '/reserver' else '<a class="btn reserver" href="/reserver">Réserver</a>'
    return f'''<a class="evite" href="#contenu">Aller au contenu</a>
<header class="tete"><a class="logo" translate="no" href="/">{t(SITE["nom"])}</a><nav class="nav" aria-label="Pages">{liens(1)}</nav>{reserver}<a class="pastille menu-ouvrir" href="#plan">Menu<i aria-hidden="true"></i></a></header>
<dialog class="menu" aria-label="Menu"><div class="haut"><span class="logo" translate="no">{t(SITE["nom"])}</span><button type="button" class="pastille fermer">Fermer<i aria-hidden="true"></i></button></div><nav aria-label="Menu principal">{liens(2)}</nav><div class="vue">{img("salle", "100vw")}</div><div class="bas"><p>{t(SITE["horaires"]["resume"])}<br>{tel()}</p>{RES}</div></dialog>'''


def pied():
    credits = ''.join(f'<li><a href="{f["credit"]["lien"]}" target="_blank" rel="noopener noreferrer">{t(f["credit"]["titre"])}</a>, {t(f["credit"]["auteur"])}</li>' for f in IMAGES.values() if f.get('credit'))
    credits = f'<details><summary>Crédits photo</summary><ul>{credits}</ul></details>' if credits else ''
    demo = f'<p>{t("Photos d’illustration Unsplash.")} <strong>{t(SITE["mentionDemo"])}</strong></p>' if SITE['demonstration'] else ''
    pages = ''.join(f'<a href="{h}">{t(n)}</a>' for h, n in [('/carte', 'La carte'), ('/lieu', 'Le lieu et l\'équipe'), ('/reserver', 'Réserver'), ('/infos', 'Contact')])
    return f'''<footer class="pied sombre" id="plan"><div class="cols"><div><a class="logo" translate="no" href="/">{t(SITE["nom"])}</a><p>{adresse()}<br>{tel()}</p></div>
<div><p>{t(SITE["horaires"]["resume"])}<br>{t("Prix TTC, service compris.")}</p><nav class="legaux" aria-label="Pied de page">{pages}<a href="/mentions-legales">Mentions légales</a><a href="/confidentialite">Confidentialité</a></nav></div>
<div><p><strong>{t(ALCOOL)}</strong></p><p>{t("Médiateur de la consommation :")} {t(SITE["mediateur"])}</p></div></div>
<div class="fin-pied">{credits}{demo}</div></footer>'''


# ---------- données structurées ----------
def jsonld():
    jours = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
    ouverts = ['https://schema.org/' + jours[j - 1] for j in SITE['horaires']['joursOuverts']]
    def plat(p):
        d = {'@type': 'MenuItem', 'name': typo(p['nom']), 'description': typo(p['description']), 'offers': {'@type': 'Offer', 'price': str(p['prix']), 'priceCurrency': 'EUR'}}
        if p['vegetarien']:
            d['suitableForDiet'] = 'https://schema.org/VegetarianDiet'
        return d
    d = {
        '@context': 'https://schema.org', '@type': 'Restaurant', '@id': URL + '/#restaurant', 'name': SITE['nom'],
        'description': typo(jetons(T['accueil']['intro'])) + (' ' + SITE['mentionDemo'] + '.' if SITE['demonstration'] else ''),
        'url': URL + '/', 'image': URL + '/images/partage.jpg', 'telephone': SITE['telephoneLien'], 'email': SITE['email'],
        'servesCuisine': SITE['cuisine'], 'priceRange': SITE['gammePrix'], 'acceptsReservations': True,
        'address': {'@type': 'PostalAddress', 'streetAddress': SITE['adresse']['rue'], 'postalCode': SITE['adresse']['codePostal'], 'addressLocality': SITE['adresse']['ville'], 'addressCountry': 'FR'},
        'openingHoursSpecification': [{'@type': 'OpeningHoursSpecification', 'dayOfWeek': ouverts, 'opens': s['debut'], 'closes': s['fin']} for s in SITE['horaires']['services']],
        'hasMenu': {'@type': 'Menu', 'name': typo(jetons(T['carte']['titre'])), 'url': URL + '/carte', 'inLanguage': 'fr', 'hasMenuSection': [{'@type': 'MenuSection', 'name': 'Menus dégustation', 'hasMenuItem': [{'@type': 'MenuItem', 'name': m['nom'], 'description': typo(m['description']), 'offers': {'@type': 'Offer', 'price': str(m['prix']), 'priceCurrency': 'EUR'}} for m in MENUS['menus']]}] + [{'@type': 'MenuSection', 'name': r['nom'], 'hasMenuItem': [plat(p) for p in CARTE['plats'] if p['rubrique'] == r['id']]} for r in CARTE['rubriques']]},
        'potentialAction': {'@type': 'ReserveAction', 'target': {'@type': 'EntryPoint', 'urlTemplate': URL + '/reserver', 'inLanguage': 'fr', 'actionPlatform': ['https://schema.org/DesktopWebPlatform', 'https://schema.org/MobileWebPlatform']}, 'result': {'@type': 'FoodEstablishmentReservation', 'name': 'Demande de réservation'}},
    }
    return json.dumps(d, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')


SCRIPT_TETE = "(function(r){r.classList.add('js');if(r.dataset.motion==='aucun'||matchMedia('(prefers-reduced-motion: reduce)').matches)return;r.classList.add('anime');var n=performance.getEntriesByType('navigation')[0];if(document.referrer.indexOf(location.origin+'/')!==0&&(!n||n.type==='navigate'))r.classList.add('ouvre');addEventListener('error',function(e){if(e.target.src&&e.target.src.indexOf('/js/app.js')>0)r.classList.remove('js','anime','ouvre')},true)})(document.documentElement)"

PAGES = {  # clé : (fichier, chemin, fonction, dans le plan du site)
    'accueil': ('index.html', '/', accueil, True), 'carte': ('carte.html', '/carte', carte, True), 'reserver': ('reserver.html', '/reserver', reserver, True),
    'lieu': ('lieu.html', '/lieu', lieu, True), 'infos': ('infos.html', '/infos', infos, True),
    'mentions': ('mentions-legales.html', '/mentions-legales', lambda: legal('mentions', 'mentions-legales.md'), True),
    'confidentialite': ('confidentialite.html', '/confidentialite', lambda: legal('confidentialite', 'confidentialite.md'), True),
    'erreur404': ('404.html', None, erreur404, False),
}


def page(cle, corps, v):
    fichier, chemin, _, index = PAGES[cle]
    x = T[cle]
    canon = f'<link rel="canonical" href="{URL}{chemin}">' if URL and chemin else ''
    robots = '' if index and SITE['indexation'] else '<meta name="robots" content="noindex">'
    og = f'<meta property="og:url" content="{URL}{chemin}"><meta property="og:image" content="{URL}/images/partage.jpg"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta name="twitter:card" content="summary_large_image">' if URL and chemin else ''
    dock = '' if cle == 'reserver' else '<div class="dock"><a class="btn" href="/reserver">Réserver</a></div>'
    ld = f'<script type="application/ld+json">{jsonld()}</script>' if chemin else ''
    couleur = re.search(r'data-theme=' + SITE['theme'] + r'\]\{.*?--night:(#\w+)', (RACINE / 'source/style.css').read_text('utf-8')).group(1)
    return f'''<!doctype html>
<html lang="fr" data-theme="{SITE["theme"]}" data-motion="{MOTION}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{t(x["title"])}</title>
<meta name="description" content="{a(x["description"])}">
{robots}{canon}
<meta property="og:type" content="website"><meta property="og:locale" content="fr_FR"><meta property="og:site_name" content="{a(SITE["nom"])}"><meta property="og:title" content="{a(x["title"])}"><meta property="og:description" content="{a(x["description"])}">{og}
<meta name="theme-color" content="{couleur}">
<script>{SCRIPT_TETE}</script>
<link rel="preload" href="/polices/marcellus-400.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/polices/hanken-400.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/css/style.css?v={v["css"]}">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<script src="/js/app.js?v={v["js"]}" defer></script>
{ld}
</head>
<body{' class="accueil"' if cle == 'accueil' else ''}>
{tete(chemin)}
<main id="contenu" tabindex="-1">
{corps}
</main>
{pied()}
{dock}<div class="voile" aria-hidden="true"></div>
</body>
</html>
'''


# ---------- feuille de style : thème, motion, cadrages ----------
def feuille():
    s = (RACINE / 'source/style.css').read_text('utf-8')
    kd, ka = INTENSITES[MOTION]
    deb, fin = s.index('/* MOTION-DEBUT */'), s.index('/* MOTION-FIN */')
    def mult(m):
        nom, val, unite = m.groups()
        k = kd if nom.startswith('d-') else ka
        if nom == 'm-scene-ecrans':  # hauteur de la grande scène : un peu plus courte en « sobre »
            k = 1 if ka == 1 else .7
        return f'--{nom}:{round(float(val) * k, 4):g}{unite}'
    s = s[:deb] + re.sub(r'--([dm]-[\w-]+):([\d.]+)(ms)?(?=;)', lambda m: mult(_vide(m)), s[deb:fin]) + s[fin:]
    if MOTION == 'aucun':
        s = s[:s.index('/* TRANSITION-DEBUT */')] + s[s.index('/* TRANSITION-FIN */'):]
    x = T['accueil']
    s += '\n/* cadrages venus de contenu/images.json */\n' + ''.join(f'.p-{n}{{object-position:{f["position"]}}}' for n, f in IMAGES.items() if f.get('position', '50% 50%') != '50% 50%')
    s += f'.heros{{object-position:{x["imagePositionTelephone"]}}}@media (min-width:900px){{.heros{{object-position:{x["imagePositionOrdinateur"]}}}}}.col{{grid-column:{SITE["mois"]}}}\n'
    return s


class _vide:
    def __init__(self, m): self.g = (m.group(1), m.group(2), m.group(3) or '')
    def groups(self): return self.g


def favicon():
    c = re.search(r'data-theme=' + SITE['theme'] + r'\]\{(.*?)\}', (RACINE / 'source/style.css').read_text('utf-8')).group(1)
    v = lambda n: re.search(rf'--{n}:(#\w+)', c).group(1)
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" rx="16" fill="{v("panel")}"/><circle cx="16" cy="16" r="9" fill="none" stroke="{v("cu")}" stroke-width="2"/><circle cx="16" cy="16" r="3" fill="{v("cu")}"/></svg>'


# ---------- en-têtes Cloudflare Pages ----------
def entetes(pages):
    empreintes = set()
    for h in pages.values():
        for code in re.findall(r'<script>(.*?)</script>', h, re.S):
            empreintes.add("'sha256-" + base64.b64encode(hashlib.sha256(code.encode()).digest()).decode() + "'")
    e = SITE['reservation']['endpoint']
    o = (' ' + '{0.scheme}://{0.netloc}'.format(urlparse(e))) if e else ''
    csp = '; '.join(["default-src 'none'", "script-src 'self' " + ' '.join(sorted(empreintes)), "style-src 'self'", "img-src 'self'", "font-src 'self'", f"connect-src 'self'{o}", "form-action 'self'", "base-uri 'none'", f"frame-ancestors {SITE.get('cadreAutorise') or chr(39) + 'none' + chr(39)}", "object-src 'none'", "manifest-src 'self'", 'upgrade-insecure-requests'])
    robots = '' if SITE['indexation'] else '\n  X-Robots-Tag: noindex'
    return f'''# Généré par outils/build.py : ne pas modifier à la main.
/*
  Content-Security-Policy: {csp}
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin
  Permissions-Policy: camera=(), microphone=(), geolocation=(), payment=(), usb=(), browsing-topics=()
  Cross-Origin-Opener-Policy: same-origin
  Strict-Transport-Security: max-age=63072000{robots}

/css/*
  Cache-Control: public, max-age=31536000, immutable

/js/*
  Cache-Control: public, max-age=31536000, immutable

/polices/*
  Cache-Control: public, max-age=31536000, immutable

/images/*
  Cache-Control: public, max-age=604800, stale-while-revalidate=86400
'''


# ---------- contrôles ----------
class Lecteur(HTMLParser):
    def __init__(self):
        super().__init__(); self.h1 = 0; self.liens = []; self.ids = []; self.images = []; self.styles = 0; self.titre = ''; self.desc = ''; self._t = False; self.dernier = 0; self.saut = []
    def handle_starttag(self, tag, at):
        d = dict(at)
        if re.fullmatch('h[1-6]', tag):
            n = int(tag[1]); self.h1 += n == 1
            if n > self.dernier + 1: self.saut.append(tag)
            self.dernier = n
        if 'id' in d: self.ids.append(d['id'])
        if 'style' in d or tag == 'style': self.styles += 1
        if tag == 'a': self.liens.append(d.get('href', ''))
        if tag == 'img':
            self.images.append(d)
        if tag == 'meta' and d.get('name') == 'description': self.desc = d['content']
        self._t = tag == 'title'
    def handle_data(self, s):
        if self._t: self.titre += s; self._t = False


def contraste(x, y):
    def l(c):
        v = [int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        v = [c / 12.92 if c <= .03928 else ((c + .055) / 1.055) ** 2.4 for c in v]
        return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]
    x, y = sorted((l(x), l(y)), reverse=True)
    return (x + .05) / (y + .05)


COUPLES = [('ink', 'bg', 4.5), ('ink', 'surf', 4.5), ('soft', 'bg', 4.5), ('soft', 'surf', 4.5), ('acc', 'bg', 4.5), ('nt', 'ink', 4.5), ('nt', 'acc', 4.5), ('nt', 'night', 4.5), ('ns', 'night', 4.5), ('nt', 'panel', 4.5), ('ns', 'panel', 4.5), ('oc', 'cu', 4.5), ('oc', 'nt', 4.5), ('cu', 'panel', 4.5), ('err', 'bg', 4.5), ('err', 'surf', 4.5), ('field', 'bg', 3), ('field', 'surf', 3), ('acc', 'bg', 3), ('cu', 'night', 3), ('sea', 'panel', 3)]


def controles(pages, fichiers):
    chemins = {p[1] for p in PAGES.values() if p[1]}
    titres, descs = {}, {}
    for cle, h in pages.items():
        f = PAGES[cle][0]; l = Lecteur(); l.feed(h)
        if len(l.titre) > 60: ERREURS.append(f'{f} : title de {len(l.titre)} caractères (60 maximum)')
        if len(l.desc) > 155: ERREURS.append(f'{f} : description de {len(l.desc)} caractères (155 maximum)')
        if not l.desc or not l.titre: ERREURS.append(f'{f} : title ou description vide')
        for d, v, n in ((titres, l.titre, 'title'), (descs, l.desc, 'description')):
            if v in d: ERREURS.append(f'{f} : même {n} que {d[v]}')
            d[v] = f
        if l.h1 != 1: ERREURS.append(f'{f} : {l.h1} titre(s) h1, il en faut un seul')
        if l.saut: ERREURS.append(f'{f} : niveau de titre sauté ({", ".join(l.saut)})')
        if l.styles: ERREURS.append(f'{f} : style écrit dans la page, bloqué par la sécurité (CSP)')
        doubles = {i for i in l.ids if l.ids.count(i) > 1}
        if doubles: ERREURS.append(f'{f} : identifiant en double ({", ".join(doubles)})')
        for i in l.images:
            if 'alt' not in i: ERREURS.append(f'{f} : image sans alt')
            elif not i['alt'] and 'data-k' not in i: ERREURS.append(f'{f} : alt vide ({i.get("src")})')
            if not (i.get('width') and i.get('height')): ERREURS.append(f'{f} : image sans dimensions')
            for u in re.findall(r'/images/[\w.-]+', (i.get('srcset') or '') + (i.get('data-srcset') or '') + ' ' + (i.get('src') or '')):
                if u not in fichiers: ERREURS.append(f'{f} : photo absente {u}')
        for u in l.liens:
            if u.startswith('#'):
                if u[1:] not in l.ids: ERREURS.append(f'{f} : ancre cassée {u}')
            elif u.startswith('/'):
                if u.split('#')[0] not in chemins: ERREURS.append(f'{f} : lien cassé {u}')
            elif not re.match(r'(https://|mailto:|tel:\+\d)', u): ERREURS.append(f'{f} : lien douteux « {u} »')
        if re.search(r'(src|srcset|href)="https?://[^"]*\.(js|css|woff2?|jpg|png|webp)', h): ERREURS.append(f'{f} : fichier chargé depuis un autre site')
        if re.search(r'\{[a-z_]+\}', re.sub(r'<script.*?</script>', '', h, flags=re.S)): ERREURS.append(f'{f} : jeton non remplacé')
        n = len(re.findall(r'\[À COMPLÉTER', h))
        if n and cle != 'accueil' and cle in ('mentions', 'confidentialite'): ALERTES.append(f'{f} : {n} [À COMPLÉTER]')
    s = (RACINE / 'source/style.css').read_text('utf-8')
    for th in THEMES:
        v = dict(re.findall(r'--(\w+):(#[0-9A-Fa-f]{6})', re.search(r'\[data-theme=' + th + r'\]\{(.*?)\}', s).group(1)))
        for x, y, mini in COUPLES:
            c = contraste(v[x], v[y])
            if c < mini: ERREURS.append(f'thème {th} : contraste {x} sur {y} = {c:.1f} (minimum {mini})')
    if not URL: ALERTES.append('site.js, "url" vide : pas d\'adresse canonique, de plan de site ni d\'image de partage')
    if not SITE['reservation']['endpoint']: ALERTES.append('réservation non branchée ("endpoint" vide) : le formulaire l\'affiche clairement')


def main():
    css, js = feuille(), (RACINE / 'source/app.js').read_text('utf-8')
    v = {'css': hashlib.sha256(css.encode()).hexdigest()[:10], 'js': hashlib.sha256(js.encode()).hexdigest()[:10]}
    pages = {cle: page(cle, p[2](), v) for cle, p in PAGES.items()}
    images = {f'/images/{x.name}': x for x in (RACINE / 'source/images').iterdir() if x.suffix in ('.webp', '.jpg')}
    controles(pages, images)
    if ERREURS:
        stop(f'{len(ERREURS)} problème(s) à corriger :\n  - ' + '\n  - '.join(ERREURS))
    if PUBLIC.exists():
        shutil.rmtree(PUBLIC)
    for d in ('css', 'js', 'images', 'polices'):
        (PUBLIC / d).mkdir(parents=True)
    ecrire = lambda n, s: (PUBLIC / n).write_text(s, 'utf-8')
    for cle, h in pages.items():
        ecrire(PAGES[cle][0], h)
    ecrire('css/style.css', css); ecrire('js/app.js', js); ecrire('favicon.svg', favicon())
    for x in images.values():
        shutil.copy2(x, PUBLIC / 'images' / x.name)
    for x in (RACINE / 'source/polices').iterdir():
        if x.suffix in ('.woff2', '.txt'):
            shutil.copy2(x, PUBLIC / 'polices' / x.name)
    ecrire('_headers', entetes(pages))
    ecrire('_redirects', '# Une seule adresse pour l\'accueil\n/index.html / 301\n')
    ecrire('robots.txt', 'User-agent: *\nAllow: /\n' + (f'\nSitemap: {URL}/sitemap.xml\n' if URL and SITE['indexation'] else ''))
    if URL and SITE['indexation']:
        ecrire('sitemap.xml', '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join(f'<url><loc>{URL}{p[1]}</loc></url>\n' for p in PAGES.values() if p[3]) + '</urlset>\n')
    print(f'Site généré dans public/ : {len(pages)} pages, thème « {SITE["theme"]} », motion « {MOTION} ». Contrôles réussis.')
    for x in ALERTES:
        print('  À savoir :', x)


main()

#!/usr/bin/env python3
"""Prépare les photos : photos/ (originaux) -> source/images/ (webp, 480 à 1600 px).

    python3 outils/photos.py            prépare ce qui manque ou a changé
    python3 outils/photos.py --tout     refait tout

Une photo absente de photos/ est téléchargée une seule fois depuis « source »
(contenu/images.json). Pour vos propres photos : déposez-les dans photos/.
Outil nécessaire : Pillow (python3 -m venv outils/.venv && outils/.venv/bin/pip install pillow).
"""
import json, os, subprocess, sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
VENV = RACINE / 'outils/.venv/bin/python'
LARGEURS = (480, 800, 1200, 1600)
QUALITE = 74

try:
    from PIL import Image, ImageOps
except ImportError:
    if VENV.exists() and not os.environ.get('RAVEL_VENV'):
        sys.exit(subprocess.run([str(VENV), __file__, *sys.argv[1:]], env={**os.environ, 'RAVEL_VENV': '1'}).returncode)
    sys.exit("Il manque l'outil Pillow. Lancez :\n  python3 -m venv outils/.venv\n  outils/.venv/bin/pip install pillow")


def main():
    fiches = json.loads((RACINE / 'contenu/images.json').read_text('utf-8'))
    sortie = RACINE / 'source/images'
    sortie.mkdir(exist_ok=True)
    tailles_f = sortie / 'tailles.json'
    tailles = json.loads(tailles_f.read_text()) if tailles_f.exists() else {}
    attendus = set()
    for nom, f in fiches.items():
        src = RACINE / 'photos' / f['fichier']
        faits = [sortie / f'{nom}-{l}.webp' for l in tailles.get(nom, {}).get('largeurs', [])]
        frais = faits and all(x.exists() for x in faits) and (not src.exists() or src.stat().st_mtime <= faits[0].stat().st_mtime)
        if frais and '--tout' not in sys.argv:
            attendus |= {x.name for x in faits}
            continue
        if not src.exists():
            if not f.get('source'):
                sys.exit(f"Photo introuvable : photos/{f['fichier']} (image « {nom} »)")
            src.parent.mkdir(exist_ok=True)
            print('Téléchargement :', f['fichier'])
            if subprocess.run(['curl', '-sfL', '-m', '90', f['source'], '-o', str(src)]).returncode:
                sys.exit(f"Téléchargement impossible : {f['source']}")
        im = ImageOps.exif_transpose(Image.open(src)).convert('RGB')
        largeurs = [l for l in LARGEURS if l <= im.width] or [im.width]
        for l in largeurs:
            h = round(im.height * l / im.width)
            im.resize((l, h), Image.LANCZOS).save(sortie / f'{nom}-{l}.webp', quality=QUALITE, method=6)
            attendus.add(f'{nom}-{l}.webp')
        tailles[nom] = {'largeurs': largeurs, 'l': largeurs[-1], 'h': round(im.height * largeurs[-1] / im.width)}
        print('Prête :', nom, largeurs)
    # image de partage (réseaux sociaux) : la photo principale de l'accueil
    heros = json.loads((RACINE / 'contenu/textes.json').read_text('utf-8'))['accueil']['image']
    src, base = RACINE / 'photos' / fiches[heros]['fichier'], sortie / 'partage.jpg'
    if src.exists() and (not base.exists() or base.stat().st_mtime < src.stat().st_mtime or '--tout' in sys.argv):
        ImageOps.fit(Image.open(src).convert('RGB'), (1200, 630), centering=(.5, .45)).save(base, quality=80)
    for x in sortie.glob('*.webp'):
        if x.name not in attendus:
            x.unlink()
    tailles_f.write_text(json.dumps({k: tailles[k] for k in fiches}, indent=1) + '\n')


main()

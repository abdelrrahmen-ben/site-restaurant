/* Maison Ravel, comportements. SOURCE : modifier ici, puis python3 outils/build.py
   Aucune bibliothèque. Seuls transform et opacity bougent. */
(() => {
'use strict';
const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)], root = document.documentElement;
const css = getComputedStyle(root), memo = {}, nb = n => memo[n] ??= parseFloat(css.getPropertyValue(n)) || 0, courbe = n => css.getPropertyValue(n).trim();
const OUT = courbe('--out'), COVER = courbe('--cover');
const fine = matchMedia('(hover: hover) and (pointer: fine)');
const bouge = () => root.classList.contains('anime');
const go = (el, kf, o) => bouge() && el && el.animate ? el.animate(kf, { fill: 'backwards', ...o }) : null;
const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v)), mix = (a, b, t) => a + (b - a) * t, ss = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };

/* 1. Menu du téléphone */
const menu = $('.menu'), ouvrir = $('.menu-ouvrir');
if (menu && menu.showModal) {
  ouvrir.setAttribute('role', 'button'); ouvrir.setAttribute('aria-haspopup', 'dialog');
  const ouvre = e => { e.preventDefault(); menu.showModal(); root.style.overflow = 'hidden'; go(menu, [{ opacity: 0 }, { opacity: 1 }], { duration: nb('--d-barre'), easing: 'ease-out' }); go($('nav', menu), [{ transform: 'translateY(28px)' }, { transform: 'none' }], { duration: nb('--d-page') * .6, easing: OUT }); go($('.vue img', menu), [{ transform: `scale(${1 + nb('--m-photo-zoom')})` }, { transform: 'none' }], { duration: nb('--d-page'), easing: OUT }); };
  const fermer = () => { const f = go(menu, [{ opacity: 1 }, { opacity: 0 }], { duration: nb('--d-filtre-sortie'), easing: 'ease-in', fill: 'forwards' }); if (!f) return menu.close(); f.onfinish = () => { menu.close(); f.cancel(); }; };
  ouvrir.addEventListener('click', ouvre);
  ouvrir.addEventListener('keydown', e => { if (e.key === ' ') ouvre(e); });
  $('.fermer', menu).addEventListener('click', fermer);
  menu.addEventListener('close', () => { root.style.overflow = ''; ouvrir.focus(); });
  matchMedia('(min-width:900px)').addEventListener('change', e => { if (e.matches && menu.open) menu.close(); });
}

/* 2. Accueil : ouverture et mouvements liés au défilement */
const hero = $('.hero .ph img'), geste = $('.geste'), strip = $('.strip'), room = $('.room'), cal = $('.cal'), dockEl = $('.dock');
const win = $('.win'), inv = $('.inv'), F = $$('.inv img'), lead = $('.lead'), caps = $$('.cap'), fin = $('.fin'), scrim = $('.scrim'), CN = $$('.cn');
const tr = $('.tr'), pg = $('.pg i'), roomI = $('.room img'), col = $('.col'), mon = $('.mon');
/* centre et largeur de l'assiette sur chaque photo, pour qu'elle reste au même endroit */
const PL = F.map(f => ({ cx: +f.dataset.cx, cy: +f.dataset.cy, w: +f.dataset.w, r: f.getAttribute('height') / f.getAttribute('width') }));
const MOIS = ['Janvier', 'Février', 'Mars', 'Avril', 'Mai', 'Juin', 'Juillet', 'Août', 'Septembre', 'Octobre', 'Novembre', 'Décembre'];
const M = mon ? +mon.dataset.mois - 1 : 0;
let G = null, cur = 0, raf = 0, dernier = M;

function ouverture() {
  const z = 1 + nb('--m-ouverture-zoom'), t0 = nb('--d-ouverture-attente');
  go($('.hero .ph'), [{ opacity: 0, transform: `scale(${z})` }, { opacity: 1, transform: 'none' }], { duration: nb('--d-ouverture'), easing: courbe('--lumiere') });
  $$('.hero .masque>span').forEach((s, i) => go(s, [{ transform: 'translateY(110%)' }, { transform: 'none' }], { duration: nb('--d-ouverture-titre'), delay: t0 + i * nb('--d-pas-ligne'), easing: OUT }));
  $$('.hero .apres').forEach(el => go(el, [{ opacity: 0 }, { opacity: 1 }], { duration: 400, delay: nb('--d-ouverture-texte'), easing: 'ease-out' }));
}
if (root.classList.contains('ouvre')) {
  const pret = () => { root.classList.remove('ouvre'); if (hero) ouverture(); };
  /* on attend la photo, mais jamais plus d'une seconde */
  hero && hero.decode ? Promise.race([hero.decode().catch(() => {}), new Promise(r => setTimeout(r, 1000))]).then(pret) : pret();
}

const top0 = el => { let y = 0; while (el) { y += el.offsetTop; el = el.offsetParent; } return y; };
function mesure() {
  if (!hero) return;
  const vh = innerHeight, vw = root.clientWidth, fixe = vw >= 900 && bouge();
  if (strip) { strip.style.height = fixe ? (vh + tr.scrollWidth - vw) + 'px' : ''; if (!fixe) tr.style.transform = ''; }
  G = { vh, vw, desk: vw >= 900, fixe, hb: $('.tete').offsetHeight };
  if (geste) { G.st = top0(geste); G.sl = geste.offsetHeight - vh; }
  if (strip) { G.sp = top0(strip); G.sd = tr.scrollWidth - vw; }
  if (room) { G.room = top0(room); G.roomH = room.offsetHeight; }
  if (cal) { G.cal = top0(cal); G.calH = cal.offsetHeight; G.pas = ($('.bar').offsetWidth + 3) / 12; }
}
const voir = (el, o) => { el.style.opacity = o; el.style.visibility = o < .004 ? 'hidden' : 'visible'; };
function scene(y) {
  const p = clamp((y - G.st) / G.sl), { vw, vh, desk, hb } = G, a = ss(.05, .2, p), b = ss(.76, .92, p);
  /* fenêtre : petite, puis grande, puis plein écran */
  const r0 = desk ? [vw * .56, vh * .17, vw * .27, vh * .66] : [vw * .18, vh * .36, vw * .64, vh * .44], r1 = desk ? [vw * .38, hb + 12, vw * .62 - 20, vh - hb - 32] : [12, hb + 8, vw - 24, vh * .60 - hb + 4], r2 = [0, 0, vw, vh];
  const r = r0.map((v, i) => mix(mix(v, r1[i], a), r2[i], b)), sx = r[2] / vw, sy = r[3] / vh;
  win.style.transform = `translate(${r[0].toFixed(2)}px,${r[1].toFixed(2)}px) scale(${sx.toFixed(5)},${sy.toFixed(5)})`;
  inv.style.transform = `scale(${(1 / sx).toFixed(5)},${(1 / sy).toFixed(5)})`;
  CN.forEach((c, i) => { const x = i === 1 || i === 2 ? r[0] + r[2] - 24 : r[0], y2 = i > 1 ? r[1] + r[3] - 24 : r[1]; c.style.transform = `translate(${x.toFixed(2)}px,${y2.toFixed(2)}px)`; c.style.opacity = (1 - ss(.9, .99, b)).toFixed(2); });
  /* même assiette, trois instants : seule la main bouge */
  const X = r[2] * .47, Y = r[3] * mix(.68, .6, b), avance = 1.04 + nb('--m-scene-avance') * ss(0, .8, p); let W = 0;
  PL.forEach(q => { W = Math.max(W, q.w * r[2] * 1.03, q.w * (r[3] - Y) / ((1 - q.cy) * q.r), q.w * Y / (q.cy * q.r), q.w * X / q.cx, q.w * (r[2] - X) / (1 - q.cx)); }); W *= avance;
  const o = [1, ss(.40, .44, p), ss(.59, .63, p)];
  F.forEach((f, i) => { const q = PL[i], w = W / q.w; f.style.transform = `translate(${(X - q.cx * w).toFixed(2)}px,${(Y - q.cy * w * q.r).toFixed(2)}px) scale(${(w / 1000).toFixed(5)})`; f.style.opacity = f.naturalWidth ? o[i] : 0; }); /* photo pas encore reçue : la précédente reste */
  const l = 1 - ss(.02, .08, p); voir(lead, l); lead.style.transform = desk ? 'translateY(-50%)' : '';
  caps.forEach((c, i) => { const s = .19 + i * .195, q = ss(s, s + .035, p) * (1 - ss(s + .165, s + .195, p)); voir(c, q); c.style.transform = `translateY(${desk ? '-50%' : '0'})`; });
  const e = ss(.88, .96, p); voir(fin, e); scrim.style.opacity = (e * .92).toFixed(3);
}
function dessine(y) {
  if (!G) return; const { vh } = G, pres = (t, h) => y + vh * 1.4 > t && y < t + h + vh * .4;
  if (y < vh * 1.1) hero.style.transform = `translate3d(0,${(y * nb('--m-hero-derive')).toFixed(1)}px,0) scale(${(1 + clamp(y / vh) * nb('--m-hero-zoom')).toFixed(4)})`;
  if (geste && pres(G.st, G.sl + vh)) scene(y);
  if (strip && G.fixe && pres(G.sp, G.sd + vh)) { const q = clamp((y - G.sp) / G.sd); tr.style.transform = `translate3d(${(-q * G.sd).toFixed(1)}px,0,0)`; pg.style.transform = `scaleX(${q.toFixed(4)})`; }
  if (cal && pres(G.cal, G.calH)) { const m = clamp((y + vh * .92 - G.cal) / (vh * .5)) * M; col.style.transform = `translate3d(${((m - M) * G.pas).toFixed(1)}px,0,0)`; const n = Math.round(m); if (n !== dernier) { dernier = n; mon.textContent = MOIS[n]; } }
  if (room && pres(G.room, G.roomH)) { const k = clamp((y + vh - G.room) / (vh + G.roomH)); roomI.style.transform = `translate3d(0,${((k - .5) * G.roomH * nb('--m-salle-derive')).toFixed(1)}px,0) scale(${mix(1 + nb('--m-salle-zoom'), 1, ss(0, .65, k)).toFixed(4)})`; }
}
/* le défilement reste natif ; les mouvements le suivent avec un léger amorti */
function boucle() { raf = 0; const y = scrollY, d = y - cur; cur = Math.abs(d) < .4 || Math.abs(d) > innerHeight * 2.5 ? y : cur + d * .14; if (!bouge()) return; if (hero) dessine(cur); if (cur !== y) raf = requestAnimationFrame(boucle); }
const relance = () => { if (!raf) raf = requestAnimationFrame(boucle); };
function dock() {
  root.classList.toggle('colle', scrollY > 24); /* fond de la barre du haut */
  if (!dockEl) return;
  const fige = G && geste && bouge() && scrollY > G.st + G.sl * .9 && scrollY < G.st + G.sl + G.vh * .5;
  dockEl.classList.toggle('in', (!hero || scrollY > innerHeight * .6) && !fige);
}
const charger = () => { if (inv && scrollY > 0) inv.classList.add('pret'); };
F.forEach(f => f.addEventListener('load', () => relance()));
addEventListener('scroll', () => { charger(); if (hero) relance(); dock(); }, { passive: true });
let largeur = innerWidth;
addEventListener('resize', () => { if (innerWidth === largeur && matchMedia('(pointer:coarse)').matches) return; largeur = innerWidth; mesure(); relance(); dock(); });

/* 3. Photos qui se découvrent, une seule fois : le cadre monte, l'image reste en place */
if (bouge() && 'IntersectionObserver' in window) {
  root.classList.add('guette');
  const io = new IntersectionObserver(es => es.forEach(e => {
    if (!e.isIntersecting && e.boundingClientRect.top > 0) return;
    if (e.isIntersecting && e.intersectionRatio < .2 && e.boundingClientRect.top > 0) return;
    io.unobserve(e.target); e.target.classList.add('vu'); if (!e.isIntersecting) return;
    const o = { duration: nb('--d-photo'), easing: COVER };
    go($('div', e.target), [{ transform: 'translateY(101%)' }, { transform: 'none' }], o);
    go($('img', e.target), [{ transform: `translateY(-101%) scale(${1 + nb('--m-photo-zoom')})` }, { transform: 'none' }], o);
  }), { threshold: [0, .2] });
  $$('.cadre').forEach(el => io.observe(el));
  /* titres : chaque ligne monte derrière un masque, une fois */
  const it = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { it.unobserve(e.target); lignes(e.target); } }));
  document.fonts.ready.then(() => $$('.sig h2,.sh h2,.season h2,.duo h2,.book h2,.bl h2,.team h2,.sv h2,.venir h2,.lh h1,.carte h1').forEach(h => it.observe(h)));
}
function lignes(h) {
  if (!bouge() || h.children.length) return;
  const txt = h.textContent, mots = txt.split(' '); h.textContent = '';
  const sp = mots.map((w, i) => { const e = document.createElement('span'); e.textContent = w; h.append(e, i < mots.length - 1 ? ' ' : ''); return e; });
  const rangs = []; sp.forEach(e => { const l = rangs[rangs.length - 1]; l && Math.abs(l.y - e.offsetTop) < 4 ? l.t.push(e.textContent) : rangs.push({ y: e.offsetTop, t: [e.textContent] }); });
  h.textContent = ''; let der;
  rangs.forEach((l, i) => { const m = document.createElement('span'), n = document.createElement('span'); m.className = 'masque'; n.textContent = l.t.join(' ') + ' '; m.append(n); h.append(m); der = go(n, [{ transform: 'translateY(110%)' }, { transform: 'none' }], { duration: nb('--d-titre'), delay: i * nb('--d-pas-ligne'), easing: OUT }); });
  const finir = () => { h.textContent = txt; }; der ? der.onfinish = der.oncancel = finir : finir();
}

/* 4. La carte : dépli d'un plat, filtre, photo au survol */
const liste = $('#liste');
if (liste) {
  const apres = el => { const reste = []; let n = el.nextElementSibling; while (n) { reste.push(n); n = n.nextElementSibling; } const w = document.createElement('div'); w.className = 'rideau'; reste.forEach(x => w.appendChild(x)); el.parentNode.appendChild(w); return w; };
  const defait = w => { while (w.firstChild) w.parentNode.insertBefore(w.firstChild, w); w.remove(); };
  let occupe = false;
  const bascule = art => {
    if (occupe) return;
    const btn = $('button', art), more = $('.more', art), ouvreLe = !art.hasAttribute('data-ouvert'), suite = [$('.annexes'), $('.pied')].filter(Boolean);
    const flip = appliquer => {
      const y = suite.map(f => f.getBoundingClientRect().top), w = apres(art), h = art.offsetHeight; appliquer(); const d = art.offsetHeight - h, o = { duration: nb('--d-depli'), easing: OUT };
      const m = go(w, [{ transform: `translateY(${-d}px)` }, { transform: 'none' }], o);
      suite.forEach((f, i) => go(f, [{ transform: `translateY(${y[i] - f.getBoundingClientRect().top}px)` }, { transform: 'none' }], o));
      if (m) { occupe = true; m.onfinish = m.oncancel = () => { defait(w); occupe = false; }; } else defait(w);
    };
    btn.setAttribute('aria-expanded', ouvreLe);
    if (ouvreLe) { flip(() => art.setAttribute('data-ouvert', '')); go(more, [{ opacity: 0 }, { opacity: 1 }], { duration: nb('--d-depli'), easing: 'ease-out' }); }
    else { const f = go(more, [{ opacity: 1 }, { opacity: 0 }], { duration: nb('--d-replie'), fill: 'both' }), clore = () => { flip(() => art.removeAttribute('data-ouvert')); f && f.cancel(); }; if (f) { occupe = true; f.onfinish = () => { occupe = false; clore(); }; } else clore(); }
  };
  $$('.dish').forEach(a => {
    $('button', a).addEventListener('click', () => bascule(a));
    const montre = () => $$('.show img').forEach(i => { const on = i.dataset.k === a.dataset.p; if (on) charge(i); i.classList.toggle('on', on); });
    a.addEventListener('pointerenter', e => { if (e.pointerType === 'mouse') montre(); }); a.addEventListener('focusin', montre);
  });
  const charge = i => { if (i.dataset.srcset) { i.srcset = i.dataset.srcset; i.src = i.dataset.src; delete i.dataset.srcset; } };
  /* les autres photos arrivent une fois la page prête, sur ordinateur seulement */
  addEventListener('load', () => { if (matchMedia('(min-width:900px)').matches) setTimeout(() => $$('.show img').forEach(charge), 1200); });
  $$('.choix button').forEach(b => b.addEventListener('click', () => {
    $$('.choix button').forEach(x => x.setAttribute('aria-pressed', x === b)); const f = b.dataset.f;
    const appliquer = () => {
      $$('.dish', liste).forEach(a => a.hidden = !(f === 'tout' || (f === 'v' ? a.dataset.veg === '1' : a.dataset.cat === f)));
      $$('h2', liste).forEach(h => h.hidden = !$$(`.dish[data-cat=${h.dataset.cat}]`, liste).some(a => !a.hidden));
      const n = $$('.dish', liste).filter(a => !a.hidden).length; $('#compte').textContent = n + (n > 1 ? ' plats affichés' : ' plat affiché');
    };
    const sort = go(liste, [{ opacity: 1 }, { opacity: 0 }], { duration: nb('--d-filtre-sortie'), easing: 'ease-in', fill: 'forwards' });
    const entre = () => { appliquer(); sort && sort.cancel(); go(liste, [{ opacity: 0, transform: `translateY(${nb('--m-filtre')}px)` }, { opacity: 1, transform: 'none' }], { duration: nb('--d-filtre-entree'), easing: OUT }); };
    sort ? sort.onfinish = entre : entre();
  }));
}

/* 5. Galerie du lieu */
const gal = $('.gal');
if (gal) {
  const avance = () => { const max = gal.scrollWidth - gal.clientWidth, f = gal.clientWidth / gal.scrollWidth || .2; $('.thumb').style.transform = `scaleX(${f + (1 - f) * (max ? gal.scrollLeft / max : 1)})`; };
  gal.addEventListener('scroll', () => requestAnimationFrame(avance), { passive: true }); addEventListener('resize', avance); avance();
  $$('.gn button').forEach(b => b.addEventListener('click', () => gal.scrollBy({ left: +b.dataset.d * 420, behavior: bouge() ? 'smooth' : 'auto' })));
}

/* 6. Bouton aimanté, souris seulement */
$$('.btn').forEach(b => {
  b.addEventListener('pointermove', e => { if (!bouge() || !fine.matches || e.pointerType !== 'mouse') return; const r = b.getBoundingClientRect(), m = nb('--m-aimant'), c = v => clamp(v, -m, m); b.style.translate = `${c((e.clientX - r.left - r.width / 2) * .1)}px ${c((e.clientY - r.top - r.height / 2) * .25)}px`; });
  b.addEventListener('pointerleave', () => b.style.translate = '');
});

/* 7. Réservation */
const form = $('#reservation');
if (form) {
  const debut = Date.now(), btn = $('button[type=submit]', form), avis = $('#avis'), envoyer = btn.textContent, C = n => form.elements[n];
  const jours = form.dataset.jours.split(',').map(Number), iso = d => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
  const demain = new Date(); demain.setDate(demain.getDate() + 1); C('date').min = iso(demain); btn.disabled = false;
  const regles = {
    date: v => { if (!v) return 'Choisissez une date.'; const d = new Date(v + 'T12:00'); if (v < iso(demain)) return 'Pour le jour même, appelez le restaurant. En ligne, choisissez à partir de demain.'; if (!jours.includes(d.getDay() || 7)) return 'Nous sommes fermés ce jour-là. ' + form.dataset.resume; return ''; },
    heure: v => v ? '' : 'Choisissez une heure.',
    couverts: v => v ? '' : 'Indiquez le nombre de couverts.',
    nom: v => v.trim() ? '' : 'Indiquez le nom de la réservation.',
    contact: v => { v = v.trim(); if (!v) return 'Indiquez un téléphone ou un email.'; if (v.includes('@')) return /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(v) ? '' : "Il manque la fin de l'adresse. Exemple : nom@domaine.fr"; return /^\+?[\d\s().-]+$/.test(v) && v.replace(/\D/g, '').length >= 10 ? '' : 'Ce numéro semble incomplet. Exemple : 06 12 34 56 78'; },
    /* donnée de santé : accord demandé seulement si une allergie est écrite */
    accord_allergies: (v, c) => !C('allergies').value.trim() || c.checked ? '' : 'Cochez la case, ou videz le champ Allergies.'
  };
  const verifie = n => { const c = C(n), m = regles[n](c.value, c), e = $('#e-' + n); e.textContent = m; e.hidden = !m; m ? c.setAttribute('aria-invalid', 'true') : c.removeAttribute('aria-invalid'); return !m; };
  Object.keys(regles).forEach(n => C(n).addEventListener('input', () => { if (C(n).hasAttribute('aria-invalid')) verifie(n); }));
  C('allergies').addEventListener('input', () => { const vide = !C('allergies').value.trim(); $('#accord').hidden = vide; if (vide) { C('accord_allergies').checked = false; verifie('accord_allergies'); } });
  const dit = (type, titre, id) => { avis.className = 'avis-form' + (type === 'info' ? ' info' : ''); $('strong', avis).textContent = titre; $$('[data-pour]', avis).forEach(p => p.hidden = p.dataset.pour !== id); avis.hidden = false; avis.focus(); };
  const fige = oui => { [...form.elements].forEach(e => { if (e !== btn) e.disabled = oui; }); btn.setAttribute('aria-disabled', oui); btn.textContent = oui ? 'Envoi en cours…' : envoyer; };
  let enCours = false;
  form.addEventListener('submit', async ev => {
    ev.preventDefault(); if (enCours) return; avis.hidden = true;
    const faux = Object.keys(regles).filter(n => !verifie(n)); if (faux.length) { C(faux[0]).focus(); return; }
    /* service non branché : on le dit, on n'invente pas de succès */
    if (!form.dataset.endpoint) { dit('info', "La réservation en ligne n'est pas branchée.", 'debranche'); return; }
    if (C('site_web').value || Date.now() - debut < 3000) { dit('erreur', "La demande n'est pas partie.", 'erreur'); btn.textContent = 'Réessayer'; return; }
    const d = Object.fromEntries(new FormData(form)); delete d.site_web; enCours = true; fige(true);
    const stop = new AbortController(), t = setTimeout(() => stop.abort(), 15000);
    try {
      const r = await fetch(form.dataset.endpoint, { method: 'POST', headers: { 'Content-Type': 'application/json', Accept: 'application/json' }, body: JSON.stringify(d), signal: stop.signal, credentials: 'omit' });
      if (!r.ok) throw new Error(r.status);
      const j = new Date(d.date + 'T12:00').toLocaleDateString('fr-FR', { weekday: 'long', day: 'numeric', month: 'long' }), [h, m] = d.heure.split(':');
      $('#recap').textContent = `${j[0].toUpperCase() + j.slice(1)} à ${+h}\u00a0h${m === '00' ? '' : '\u00a0' + m}, ${d.couverts} couvert${+d.couverts > 1 ? 's' : ''}, au nom de ${d.nom.trim()}.`;
      $('#moyen').textContent = d.contact.includes('@') ? 'email' : 'téléphone';
      form.hidden = true; const f = $('#fait'); f.hidden = false; f.focus();
    } catch (e) { fige(false); btn.textContent = 'Réessayer'; dit('erreur', "La demande n'est pas partie.", 'erreur'); }
    finally { clearTimeout(t); enCours = false; }
  });
}

/* 8. Si la personne demande moins de mouvement en cours de visite */
matchMedia('(prefers-reduced-motion: reduce)').addEventListener('change', e => { if (e.matches) root.classList.remove('anime', 'ouvre', 'guette'); else if (root.dataset.motion !== 'aucun') { location.reload(); return; } document.getAnimations().forEach(a => a.cancel()); [hero, win, inv, lead, fin, roomI, col, tr, ...F, ...caps].forEach(x => x && x.removeAttribute('style')); if (mon) mon.textContent = MOIS[M]; mesure(); dock(); });

document.addEventListener('touchstart', () => {}, { passive: true }); /* active :active sur iPhone */
mesure(); charger(); cur = scrollY; if (hero && bouge()) dessine(cur); dock();
document.fonts.ready.then(() => { mesure(); relance(); }); addEventListener('load', () => { mesure(); relance(); dock(); });
})();

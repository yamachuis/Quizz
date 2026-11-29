"""Animations image par image (16:9) :
- ouverture : « COOL » arrive de la gauche, « QUIZ » de la droite, la mascotte surgit entre les deux ;
- invitation à s'abonner, juste avant le niveau 1 (bouton, clic, cloche).
Chaque fonction renvoie (liste d'images, liste de (instant_s, son))."""
from __future__ import annotations

import math
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw

from . import slides as S

ROUGE_BOUTON, GRIS_BOUTON = (230, 30, 40), (120, 116, 130)


# --- courbes d'animation -----------------------------------------------------
def borne(t: float) -> float:
    return min(max(t, 0.0), 1.0)


def phase(t: float, debut: float, fin: float) -> float:
    return borne((t - debut) / (fin - debut))


def rebond(t: float, k: float = 1.70158) -> float:
    """Arrive en dépassant légèrement la cible puis revient (ease-out-back)."""
    t = borne(t) - 1
    return 1 + (k + 1) * t ** 3 + k * t ** 2


def doux(t: float) -> float:
    return 1 - (1 - borne(t)) ** 3


# --- fond à rayons qui tournent lentement -------------------------------------
@lru_cache(maxsize=2)
def _grand_fond(l: int, h: int, clair: str, fonce: str) -> Image.Image:
    cote = int(math.hypot(l, h)) + 8
    a, b = np.array(S.hex2rgb(clair), float), np.array(S.hex2rgb(fonce), float)
    y, x = np.mgrid[0:cote, 0:cote]
    c = cote / 2
    t = np.clip(np.hypot(x - c, y - c) / math.hypot(l / 2, h / 2), 0, 1)[..., None]
    base = a + (b - a) * t
    rayons = (np.floor(np.arctan2(y - c, x - c) / (2 * np.pi / 32)) % 2 == 0)[..., None]
    base = np.where(rayons, base + (255 - base) * 0.13 * (1 - t), base)
    return Image.fromarray(base.clip(0, 255).astype(np.uint8))


def fond_tournant(l: int, h: int, ident: dict, angle: float) -> Image.Image:
    grand = _grand_fond(l, h, ident["clair"], ident["fonce"]).rotate(angle, resample=Image.BILINEAR)
    c = grand.width / 2
    return grand.crop((int(c - l / 2), int(c - h / 2), int(c - l / 2) + l, int(c - h / 2) + h)).convert("RGBA")


# --- éléments pré-dessinés ---------------------------------------------------
@lru_cache(maxsize=16)
def calque_mot(mot: str, taille: int, couleur: tuple) -> Image.Image:
    f = S.police(taille)
    ep = max(4, taille // 9)
    boite = ImageDraw.Draw(Image.new("RGBA", (1, 1))).textbbox((0, 0), mot, font=f, stroke_width=ep)
    l, h = boite[2] - boite[0] + 30, boite[3] - boite[1] + 40
    im = Image.new("RGBA", (l, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x, y = 15 - boite[0], 15 - boite[1]
    d.text((x, y + taille * 0.06), mot, font=f, fill=S.OMBRE, stroke_width=ep, stroke_fill=S.OMBRE)
    d.text((x, y), mot, font=f, fill=couleur, stroke_width=ep, stroke_fill=S.VIOLET)
    return im


@lru_cache(maxsize=4)
def calque_bouton(abonne: bool, l: int = 640, h: int = 160) -> Image.Image:
    im = Image.new("RGBA", (l + 10, h + 22), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    S.pilule(d, (5, 5, l + 5, h + 5), GRIS_BOUTON if abonne else ROUGE_BOUTON, S.BLANC, 7, dy=12)
    f = S.police(int(h * 0.48))
    if abonne:
        larg = d.textlength("ABONNÉ", font=f)
        x0 = (l + 10 - larg - h * 0.5) / 2
        S.coche(d, x0 + h * 0.2, h / 2 + 5, h * 0.3)
        d.text((x0 + h * 0.5, h / 2 + 5), "ABONNÉ", font=f, fill=S.BLANC, anchor="lm")
    else:
        d.text(((l + 10) / 2, h / 2 + 5), "S'ABONNER", font=f, fill=S.BLANC, anchor="mm")
    return im


def coller_centre(img: Image.Image, calque: Image.Image, cx: float, cy: float, echelle: float = 1.0,
                  angle: float = 0.0) -> None:
    if echelle <= 0.01:
        return
    c = calque
    if abs(echelle - 1) > 0.005:
        c = c.resize((max(1, int(c.width * echelle)), max(1, int(c.height * echelle))), Image.BILINEAR)
    if abs(angle) > 0.2:
        c = c.rotate(angle, resample=Image.BICUBIC, expand=True)
    img.alpha_composite(c, (int(cx - c.width / 2), int(cy - c.height / 2)))


def etincelles(d: ImageDraw.ImageDraw, cx, cy, rayon, progres):
    """Petits traits jaunes qui jaillissent autour d'un point (style des références)."""
    if progres <= 0:
        return
    for k, a in enumerate((-150, -115, -65, -30, 25, 155)):
        r = math.radians(a)
        debut = rayon * (1.0 + 0.05 * (k % 2))
        long = rayon * 0.22 * doux(progres)
        x0, y0 = cx + math.cos(r) * debut, cy + math.sin(r) * debut
        x1, y1 = cx + math.cos(r) * (debut + long), cy + math.sin(r) * (debut + long)
        d.line([(x0, y0), (x1, y1)], fill=S.VIOLET, width=26)
        d.line([(x0, y0), (x1, y1)], fill=S.JAUNE, width=16)


# --- ouverture : COOL [mascotte] QUIZ ----------------------------------------
def ouverture(l: int, h: int, ident: dict, duree: float, fps: int = 30):
    a, b = S.decouper_nom(ident["nom"])
    taille = int(h * 0.24)
    hm = int(h * 0.62)
    while True:
        ca, cb = calque_mot(a.upper(), taille, S.BLANC), calque_mot(b.upper(), taille, S.JAUNE)
        masc = S.mascotte(hm)
        mw = masc.width if masc else 0
        ecart = int(l * 0.012)
        total = ca.width + ecart + mw + ecart + cb.width
        if total <= l * 0.94 or taille < 60:
            break
        taille, hm = int(taille * 0.93), int(hm * 0.93)
    x0 = (l - total) / 2
    cy = h * 0.44
    cxa, cxm, cxb = x0 + ca.width / 2, x0 + ca.width + ecart + mw / 2, x0 + total - cb.width / 2

    images = []
    for i in range(int(round(duree * fps))):
        t = i / fps
        img = fond_tournant(l, h, ident, angle=t * 6)
        d = ImageDraw.Draw(img)
        p = rebond(phase(t, 0.1, 0.7))
        coller_centre(img, ca, -ca.width / 2 + (cxa + ca.width / 2) * p, cy)
        coller_centre(img, cb, l + cb.width / 2 + (cxb - l - cb.width / 2) * p, cy)
        if masc and t >= 0.7:
            pm = rebond(phase(t, 0.7, 1.2), k=2.6)
            flottement = math.sin((t - 1.2) * 3.0) * h * 0.01 if t > 1.2 else 0
            balance = math.sin(t * 6) * 6 * (1 - phase(t, 0.7, 2.2))
            etincelles(d, cxm, cy - hm * 0.05, hm * 0.55, phase(t, 1.15, 1.5))
            coller_centre(img, masc, cxm, cy + flottement, pm, balance)
        if t >= 1.6:
            ps = rebond(phase(t, 1.6, 2.1))
            fs = S.police(int(h * 0.055))
            texte = ident.get("slogan") or ""
            if texte:
                larg = d.textlength(texte, font=fs)
                y = h + (h * 0.87 - h) * ps
                S.pilule(d, (l / 2 - larg / 2 - 50, y - fs.size * 0.85, l / 2 + larg / 2 + 50, y + fs.size * 0.85),
                         S.BLANC, S.VIOLET, 7)
                d.text((l / 2, y), texte, font=fs, fill=S.ENCRE, anchor="mm")
        images.append(img.convert("RGB"))
    sons = [(0.1, "whoosh"), (0.72, "pop"), (1.6, "intro")]
    return images, sons


# --- invitation à s'abonner ----------------------------------------------------
def abonnement(l: int, h: int, ident: dict, duree: float, fps: int = 15):
    hm = int(h * 0.8)
    masc = S.mascotte(hm)
    zone_x0 = l * 0.36
    cx = (zone_x0 + l * 0.97) / 2
    clic = duree * 0.5
    cloche = S.emoji("🔔", int(h * 0.14))
    main = S.emoji("👆", int(h * 0.15))
    bx, by = cx - h * 0.09, h * 0.6
    images = []
    for i in range(int(round(duree * fps))):
        t = i / fps
        img = fond_tournant(l, h, ident, angle=t * 6)
        d = ImageDraw.Draw(img)
        if masc:
            entree = doux(phase(t, 0, 0.5))
            x = -masc.width + (l * 0.03 + masc.width) * entree
            img.alpha_composite(masc, (int(x), int(h * 0.98 - hm + math.sin(t * 3) * h * 0.008)))
        p1, p2 = rebond(phase(t, 0.1, 0.5)), rebond(phase(t, 0.3, 0.7))
        coller_centre(img, calque_mot("Avant de commencer…", int(h * 0.075), S.BLANC), cx, h * 0.17, p1)
        a, b = S.decouper_nom(ident["nom"])
        coller_centre(img, calque_mot("Abonne-toi à", int(h * 0.1), S.BLANC), cx, h * 0.3, p2)
        coller_centre(img, calque_mot(f"{a} {b} !", int(h * 0.12), S.JAUNE), cx, h * 0.43, p2)
        abonne = t >= clic
        pulsation = 1 + 0.045 * math.sin(t * 9) if not abonne else 1.0
        enfonce = 0.93 if clic <= t < clic + 0.15 else 1.0
        coller_centre(img, calque_bouton(abonne), bx, by, rebond(phase(t, 0.5, 0.9)) * pulsation * enfonce)
        sonne = math.sin((t - clic) * 22) * 22 * max(0.0, 1 - (t - clic) / 1.4) if abonne else 0
        coller_centre(img, cloche, bx + h * 0.42, by - 5, rebond(phase(t, 0.6, 1.0)), sonne)
        if t < clic + 0.6:
            pm = doux(phase(t, clic - 0.8, clic - 0.1))
            mx = bx + h * 0.1 + (1 - pm) * l * 0.12
            my = by + h * 0.13 + (1 - pm) * h * 0.3
            coller_centre(img, main, mx, my, 1.0 if t < clic else 0.9)
        if t >= clic + 0.4:
            texte = "Active la cloche pour ne rater aucun quiz !"
            coller_centre(img, calque_mot(texte, int(h * 0.05), S.BLANC), cx, h * 0.78, rebond(phase(t, clic + 0.4, clic + 0.8)))
        if t >= duree - 1.0:
            coller_centre(img, calque_mot("C'est parti !", int(h * 0.09), S.JAUNE), cx, h * 0.9,
                          rebond(phase(t, duree - 1.0, duree - 0.6), k=2.4))
        images.append(img.convert("RGB"))
    sons = [(0.1, "whoosh"), (clic, "clic"), (clic + 0.08, "cloche"), (duree - 1.0, "pop")]
    return images, sons

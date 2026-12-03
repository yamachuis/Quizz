"""Dessin des écrans — identité Wizzigo : fond orange clair -> orange foncé à rayons,
contours violets, cadres jaunes, police arrondie, illustrations émoji.
Même code pour le 16:9 (vidéo) et le 9:16 (short)."""
from __future__ import annotations

import math
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

RACINE = Path(__file__).resolve().parents[2]
POLICE = RACINE / "assets" / "polices" / "Baloo2.ttf"  # licence OFL
SECOURS = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
EMOJI = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"
MASCOTTE = RACINE / "assets" / "mascotte" / "wizzigo.png"
UTILISER_MASCOTTE = True  # réglé depuis la configuration (identite.mascotte)

BLANC, VIOLET, ENCRE = (255, 255, 255), (76, 29, 112), (45, 18, 72)
JAUNE, VERT, VERT_FONCE, ROUGE = (255, 205, 40), (34, 170, 70), (21, 128, 61), (225, 40, 60)
OMBRE, CREME, PALE, TEXTE_PALE = (176, 64, 0), (255, 244, 226), (255, 232, 205), (205, 150, 115)
LETTRES = [(233, 30, 99), (30, 120, 230), (34, 170, 70), (124, 58, 237)]
NIVEAUX = {1: VERT, 2: (255, 140, 0), 3: ROUGE}


def hex2rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


@lru_cache(maxsize=128)
def police(taille: int, poids: int = 800) -> ImageFont.FreeTypeFont:
    taille = max(8, int(taille))
    try:
        f = ImageFont.truetype(str(POLICE), taille)
        f.set_variation_by_axes([poids])
        return f
    except OSError:
        return ImageFont.truetype(SECOURS, taille)


@lru_cache(maxsize=256)
def emoji(car: str, taille: int) -> Image.Image:
    car = car.replace("️", "")
    f = ImageFont.truetype(EMOJI, 109)  # police bitmap : taille fixe, on redimensionne ensuite
    im = Image.new("RGBA", (200, 200), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((100, 100), car, font=f, embedded_color=True, anchor="mm")
    if im.getbbox():
        im = im.crop(im.getbbox())
    r = taille / max(im.size)
    return im.resize((max(1, int(im.width * r)), max(1, int(im.height * r))), Image.LANCZOS)


@lru_cache(maxsize=16)
def mascotte(hauteur: int) -> Image.Image | None:
    if not UTILISER_MASCOTTE or not MASCOTTE.exists():
        return None
    im = Image.open(MASCOTTE).convert("RGBA")
    r = hauteur / im.height
    return im.resize((int(im.width * r), int(hauteur)), Image.LANCZOS)


def poser_mascotte(img: Image.Image, hauteur: int, x: float, bas: float) -> int:
    """Pose la mascotte (x = bord gauche, bas = ligne des pieds). Renvoie sa largeur."""
    m = mascotte(int(hauteur))
    if m is None:
        return 0
    img.paste(m, (int(x), int(bas - m.height)), m)
    return m.width


@lru_cache(maxsize=8)
def fond(l: int, h: int, clair: str, fonce: str) -> Image.Image:
    """Dégradé radial orange clair -> orange foncé, avec rayons de soleil."""
    a, b = np.array(hex2rgb(clair), float), np.array(hex2rgb(fonce), float)
    y, x = np.mgrid[0:h, 0:l]
    cx, cy = l / 2, h * 0.55
    t = np.clip(np.hypot(x - cx, y - cy) / np.hypot(l / 2, h / 2), 0, 1)[..., None]
    base = a + (b - a) * t
    rayons = (np.floor(np.arctan2(y - cy, x - cx) / (2 * np.pi / 32)) % 2 == 0)[..., None]
    base = np.where(rayons, base + (255 - base) * 0.13 * (1 - t), base)
    return Image.fromarray(base.clip(0, 255).astype(np.uint8))


# --- briques de dessin -------------------------------------------------------
def pilule(d, boite, fill, contour=None, ep=0, rayon=None, ombre=OMBRE, dy=8):
    x0, y0, x1, y1 = boite
    r = int(rayon if rayon is not None else (y1 - y0) / 2)
    if ombre:
        d.rounded_rectangle((x0, y0 + dy, x1, y1 + dy), radius=r, fill=ombre)
    d.rounded_rectangle(boite, radius=r, fill=fill, outline=contour, width=ep)


def ajuster(d, texte, larg, haut, max_t, min_t=20):
    lignes = [texte]
    for t in range(int(max_t), min_t - 1, -2):
        f = police(t)
        lignes, cour = [], ""
        for mot in texte.split():
            essai = f"{cour} {mot}".strip()
            if d.textlength(essai, font=f) <= larg:
                cour = essai
            else:
                if cour:
                    lignes.append(cour)
                cour = mot
        lignes.append(cour)
        if len(lignes) * t * 1.2 <= haut and all(d.textlength(x, font=f) <= larg for x in lignes):
            return f, lignes
    return police(min_t), lignes


def texte_centre(d, texte, boite, max_t, couleur=ENCRE, contour=None, min_t=20):
    x0, y0, x1, y1 = boite
    f, lignes = ajuster(d, texte, x1 - x0, y1 - y0, max_t, min_t)
    hl = f.size * 1.2
    y = (y0 + y1) / 2 - hl * len(lignes) / 2 + hl / 2
    for ligne in lignes:
        if contour:
            d.text(((x0 + x1) / 2, y), ligne, font=f, fill=couleur, anchor="mm",
                   stroke_width=max(2, f.size // 10), stroke_fill=contour)
        else:
            d.text(((x0 + x1) / 2, y), ligne, font=f, fill=couleur, anchor="mm")
        y += hl


def coche(d, cx, cy, r, couleur=BLANC):
    w = max(4, int(r * 0.22))
    d.line([(cx - r * 0.5, cy), (cx - r * 0.12, cy + r * 0.4), (cx + r * 0.55, cy - r * 0.42)],
           fill=couleur, width=w, joint="curve")


def couronne(d, cx, cy, l):
    h = l * 0.6
    x0, x1, yb, yt = cx - l / 2, cx + l / 2, cy + h / 2, cy - h / 2
    ep = max(2, int(l / 16))
    d.polygon([(x0, yb), (x0, yt + h * 0.25), (cx - l / 4, cy + h * 0.05), (cx, yt), (cx + l / 4, cy + h * 0.05),
               (x1, yt + h * 0.25), (x1, yb)], fill=JAUNE, outline=VIOLET, width=ep)
    r = l / 11
    for px, py in [(x0, yt + h * 0.25), (cx, yt), (x1, yt + h * 0.25)]:
        d.ellipse((px - r, py - r, px + r, py + r), fill=JAUNE, outline=VIOLET, width=max(2, ep // 2))


def decouper_nom(nom: str) -> tuple[str, str]:
    """« Cool Quiz » -> (« Cool », « Quiz ») ; sans espace : les 2 dernières lettres à part."""
    if " " in nom.strip():
        a, b = nom.strip().rsplit(" ", 1)
        return a, b
    return nom[:-2], nom[-2:]


def logo(d, cx, cy, taille, nom="Cool Quiz", larg_max=None):
    """Logo texte : premier mot blanc + dernier mot jaune, contour violet, couronne."""
    a, b = decouper_nom(nom)
    a = a + " " if " " in nom.strip() else a
    f = police(taille)
    if larg_max:
        while taille > 20 and d.textlength(a + b, font=f) > larg_max:
            taille -= 4
            f = police(taille)
    la, lb = d.textlength(a, font=f), d.textlength(b, font=f)
    x = cx - (la + lb) / 2
    ep = max(3, int(taille / 8))
    d.text((x, cy), a, font=f, fill=BLANC, stroke_width=ep, stroke_fill=VIOLET, anchor="lm")
    d.text((x + la, cy), b, font=f, fill=JAUNE, stroke_width=ep, stroke_fill=VIOLET, anchor="lm")
    couronne(d, cx + (la + lb) * 0.12, cy - taille * 0.72, taille * 0.6)


def chrono(d, cx, cy, r, restant, duree, revele):
    d.rounded_rectangle((cx - r * 0.16, cy - r * 1.22, cx + r * 0.16, cy - r * 0.9), radius=int(r * 0.06),
                        fill=JAUNE, outline=VIOLET, width=5)
    d.ellipse((cx - r, cy - r + 8, cx + r, cy + r + 8), fill=OMBRE)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=JAUNE, outline=VIOLET, width=8)
    ri = r * 0.78
    d.ellipse((cx - ri, cy - ri, cx + ri, cy + ri), fill=VERT if revele else BLANC, outline=VIOLET, width=5)
    if revele:
        coche(d, cx, cy, ri * 0.8)
        return
    for k in range(12):
        a = k * math.pi / 6
        d.line([(cx + math.cos(a) * ri * 0.82, cy + math.sin(a) * ri * 0.82),
                (cx + math.cos(a) * ri * 0.94, cy + math.sin(a) * ri * 0.94)], fill=VIOLET, width=4)
    valeur = duree if restant is None else restant
    couleur = ROUGE if restant is not None and restant <= 3 else ENCRE
    d.text((cx, cy - ri * 0.1), str(valeur), font=police(int(ri * 0.9)), fill=couleur, anchor="mm")
    d.text((cx, cy + ri * 0.5), "secondes", font=police(int(ri * 0.2)), fill=ENCRE, anchor="mm")


class Mise:
    """Positions des éléments selon le format (16:9 ou 9:16)."""

    def __init__(self, l: int, h: int):
        self.l, self.h, self.portrait = l, h, h > l
        if self.portrait:
            self.logo = (290, 140, 92)
            self.compteur = (600, 60, 1050, 150)
            self.niveau = (600, 175, 1050, 255)
            self.progres = None
            self.question = (30, 300, 1050, 640)
            self.image = (30, 700, 580, 1150)
            self.chrono = (815, 935, 170)
            self.reponses = (30, 1200, 1050, 1790)
            self.tuiles = (30, 700, 1050, 1020)
            self.chrono_mot = (540, 1330, 190)
            self.pied = (30, 1810, 1050, 1900)
        else:
            self.logo = (300, 150, 118)
            self.niveau = (600, 45, 1060, 135)
            self.progres = (1110, 50, 1480, 130)
            self.compteur = (1520, 45, 1870, 135)
            self.question = (600, 175, 1870, 425)
            self.image = (60, 480, 680, 1030)
            self.chrono = (1715, 770, 145)
            self.reponses = (740, 480, 1560, 1030)
            self.tuiles = (60, 500, 1860, 760)
            self.chrono_mot = (960, 915, 120)
            self.pied = None


def entete(d, m: Mise, num, total, niveau, libelles, nom):
    logo(d, *m.logo, nom=nom, larg_max=480 if not m.portrait else 470)
    x0, y0, x1, y1 = m.compteur
    pilule(d, m.compteur, VIOLET, BLANC, 4)
    texte_centre(d, f"QUESTION {num:02d}/{total:02d}", (x0 + 25, y0 + 4, x1 - 25, y1 - 4),
                 int((y1 - y0) * 0.55), couleur=JAUNE)
    if niveau:
        pilule(d, m.niveau, NIVEAUX[niveau], BLANC, 4)
        x0, y0, x1, y1 = m.niveau
        texte_centre(d, f"Niveau : {libelles[niveau - 1].upper()}", (x0 + 20, y0, x1 - 20, y1),
                     int((y1 - y0) * 0.5), couleur=BLANC)
    if m.progres and niveau:
        x0, y0, x1, y1 = m.progres
        cy, r = (y0 + y1) / 2, (y1 - y0) / 2
        pts = [x0 + r, (x0 + x1) / 2, x1 - r]
        d.rounded_rectangle((pts[0], cy - 9, pts[2], cy + 9), radius=9, fill=BLANC, outline=VIOLET, width=3)
        for i, px in enumerate(pts, start=1):
            rr = r if i == niveau else r * 0.72
            fill = NIVEAUX[i] if i <= niveau else PALE
            d.ellipse((px - rr, cy - rr, px + rr, cy + rr), fill=fill, outline=BLANC, width=5)


@lru_cache(maxsize=32)
def photo(chemin: str, larg: int, haut: int) -> Image.Image:
    """Photo recadrée pour remplir la carte (quiz personnalisés)."""
    im = Image.open(chemin).convert("RGB")
    r = max(larg / im.width, haut / im.height)
    im = im.resize((max(1, int(im.width * r)), max(1, int(im.height * r))), Image.LANCZOS)
    x, y = (im.width - larg) // 2, (im.height - haut) // 2
    im = im.crop((x, y, x + larg, y + haut))
    masque = Image.new("L", (larg, haut), 0)
    ImageDraw.Draw(masque).rounded_rectangle((0, 0, larg, haut), radius=30, fill=255)
    im.putalpha(masque)
    return im


def carte_image(img, d, boite, car, chemin_photo=None):
    x0, y0, x1, y1 = boite
    pilule(d, boite, BLANC, None, 0, rayon=44)
    if chemin_photo:
        p = photo(str(chemin_photo), int(x1 - x0 - 36), int(y1 - y0 - 36))
        img.paste(p, (int(x0 + 18), int(y0 + 18)), p)
        return
    d.rounded_rectangle((x0 + 18, y0 + 18, x1 - 18, y1 - 18), radius=30, fill=CREME)
    e = emoji(car or "❓", int(min(x1 - x0, y1 - y0) * 0.6))
    img.paste(e, (int((x0 + x1 - e.width) / 2), int((y0 + y1 - e.height) / 2)), e)


def reponses(d, zone, choix, bonne, revele):
    n = len(choix)
    x0, y0, x1, y1 = zone
    gap = 26
    hb = min(175, (y1 - y0 - gap * (n - 1)) / n)
    y = y0 + ((y1 - y0) - (n * hb + (n - 1) * gap)) / 2
    for i, c in enumerate(choix):
        ok = i == bonne
        if revele:
            fill, contour, txt = (VERT, BLANC, BLANC) if ok else (PALE, (235, 200, 165), TEXTE_PALE)
        else:
            fill, contour, txt = BLANC, JAUNE, ENCRE
        pilule(d, (x0, y, x1, y + hb), fill, contour, 8)
        rr = hb * 0.34
        lx, ly = x0 + 22 + rr, y + hb / 2
        cl = LETTRES[i] if (not revele or ok) else (230, 195, 165)
        d.ellipse((lx - rr, ly - rr, lx + rr, ly + rr), fill=cl, outline=BLANC, width=5)
        d.text((lx, ly), "ABCD"[i], font=police(int(rr * 1.25)), fill=BLANC, anchor="mm")
        texte_centre(d, c, (lx + rr + 20, y + 12, x1 - 30, y + hb - 12), int(hb * 0.46), couleur=txt)
        y += hb + gap


def tuiles(d, zone, mot, visibles, revele):
    lettres = list(mot)
    n = len(lettres)
    x0, y0, x1, y1 = zone
    gap = max(10, int((x1 - x0) * 0.012))
    t = min(y1 - y0, (x1 - x0 - gap * (n - 1)) / n, 240)
    x = x0 + ((x1 - x0) - (n * t + (n - 1) * gap)) / 2
    y = y0 + ((y1 - y0) - t) / 2
    for i, c in enumerate(lettres):
        visible = i in visibles
        fill = (220, 252, 231) if revele and not visible else BLANC
        pilule(d, (x, y, x + t, y + t), fill, None, 0, rayon=t * 0.16, dy=max(4, int(t * 0.06)))
        if visible or revele:
            d.text((x + t / 2, y + t / 2), c, font=police(int(t * 0.62)),
                   fill=ENCRE if visible else VERT_FONCE, anchor="mm")
        else:
            d.rectangle((x + t * 0.22, y + t * 0.7, x + t * 0.78, y + t * 0.8), fill=ENCRE)
        x += t + gap


def toile(l: int, h: int, ident: dict) -> Image.Image:
    """Fond de l'écran : transparent si le fond animé est superposé par ffmpeg, sinon dégradé fixe."""
    if ident.get("transparent"):
        return Image.new("RGBA", (l, h), (0, 0, 0, 0))
    return fond(l, h, ident["clair"], ident["fonce"]).copy().convert("RGBA")


@lru_cache(maxsize=4)
def _bande_marque(nom: str, haut: int) -> Image.Image:
    f = police(int(haut * 0.032))
    texte = nom.upper()
    larg = int(ImageDraw.Draw(Image.new("RGBA", (1, 1))).textlength(texte, font=f)) + 70
    im = Image.new("RGBA", (larg, int(f.size * 1.6)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    couronne(d, f.size * 0.6, im.height / 2, f.size * 0.9)
    d.text((f.size * 1.4, im.height / 2), texte, font=f, fill=(255, 255, 255, 170), anchor="lm")
    return im.rotate(90, expand=True)


def marque_laterale(img: Image.Image, ident: dict) -> None:
    """Logo « COOL QUIZ » vertical, discret, sur les deux côtés de l'écran."""
    l, h = img.size
    b = _bande_marque(ident["nom"], h)
    y = int(h * 0.62 - b.height / 2)
    img.alpha_composite(b, (8, y))
    img.alpha_composite(b, (l - b.width - 8, y))


def est_texte(element: str) -> bool:
    """Un élément de rébus est du texte (« 2 », « ON ») s'il ne contient que des lettres latines et des chiffres."""
    return all(c.isascii() or c in "ÀÂÉÈÊËÎÏÔÙÛÜÇàâéèêëîïôùûüç'" for c in element)


def elements_rebus(img, d, zone, elements: list[str]) -> None:
    """Les éléments du rébus, en grand et côte à côte (émojis ou texte)."""
    x0, y0, x1, y1 = zone
    n = len(elements)
    t = min(y1 - y0, (x1 - x0) / (n * 1.15), 330)
    ecart = t * 0.15
    x = x0 + ((x1 - x0) - (n * t + (n - 1) * ecart)) / 2
    for el in elements:
        cx, cy = x + t / 2, (y0 + y1) / 2
        if est_texte(el):
            f = police(int(t * 0.8))
            d.text((cx, cy + t * 0.03 + int(t * 0.06)), el, font=f, fill=OMBRE, anchor="mm",
                   stroke_width=max(4, int(t * 0.07)), stroke_fill=OMBRE)
            d.text((cx, cy), el, font=f, fill=BLANC, anchor="mm", stroke_width=max(4, int(t * 0.07)), stroke_fill=VIOLET)
        else:
            e = emoji(el, int(t * 0.92))
            img.paste(e, (int(cx - e.width / 2), int(cy - e.height / 2)), e)
        x += t + ecart


def reponse_rebus(d, cx, cy, texte: str, portrait: bool) -> None:
    larg, haut = (900, 180) if portrait else (1000, 170)
    pilule(d, (cx - larg / 2, cy - haut / 2, cx + larg / 2, cy + haut / 2), VERT, BLANC, 8)
    texte_centre(d, texte, (cx - larg / 2 + 40, cy - haut / 2 + 10, cx + larg / 2 - 40, cy + haut / 2 - 10),
                 int(haut * 0.55), couleur=BLANC)


# --- écrans ------------------------------------------------------------------
def ecran_question(l, h, ident: dict, q: dict, num: int, total: int, niveau: int | None,
                   restant: int | None, duree: int, revele: bool, pied: str | None = None) -> Image.Image:
    img = toile(l, h, ident)
    d = ImageDraw.Draw(img)
    m = Mise(l, h)
    if not m.portrait:
        marque_laterale(img, ident)
    entete(d, m, num, total, niveau, ident["libelles"], ident["nom"])
    pilule(d, m.question, BLANC, VIOLET, 9, rayon=60 if m.portrait else None)
    x0, y0, x1, y1 = m.question
    pad = 60
    enonce = q["indice"] if q.get("type") in ("mot_cache", "rebus") else q["question"]
    if revele and q.get("explication"):
        coupe = y0 + (y1 - y0) * 0.55
        texte_centre(d, enonce, (x0 + pad, y0 + 15, x1 - pad, coupe), 60)
        texte_centre(d, q["explication"], (x0 + pad, coupe, x1 - pad, y1 - 20), 40, couleur=VERT_FONCE)
    else:
        texte_centre(d, enonce, (x0 + pad, y0 + 20, x1 - pad, y1 - 20),
                     80 if q.get("type") in ("mot_cache", "rebus") else 70)

    if q.get("type") == "rebus":
        elements_rebus(img, d, m.tuiles, q["elements"])
        cx, cy, r = m.chrono_mot
        if revele:
            reponse_rebus(d, cx, cy, q["reponse_texte"], m.portrait)
        else:
            chrono(d, cx, cy, r, restant, duree, revele)
    elif q.get("type") == "mot_cache":
        tuiles(d, m.tuiles, q["mot"], set(q["visibles"]), revele)
        cx, cy, r = m.chrono_mot
        if revele:
            e = emoji(q.get("emoji") or "❓", int(r * 2.1))
            img.paste(e, (int(cx - e.width / 2), int(cy - e.height / 2)), e)
        else:
            chrono(d, cx, cy, r, restant, duree, revele)
    else:
        carte_image(img, d, m.image, q.get("emoji"), q.get("image"))
        reponses(d, m.reponses, q["choix"], q["reponse"], revele)
        chrono(d, *m.chrono, restant, duree, revele)
    if m.pied and pied:
        texte_centre(d, pied, m.pied, 54, couleur=BLANC, contour=VIOLET)
    return img


def ecran_titre(l, h, ident: dict, grand: str, petit: str, bandeau: str | None = None,
                couleur_bandeau: str | None = None, cote_mascotte: str | None = None) -> Image.Image:
    """Écran d'intro, de transition ou de conclusion. cote_mascotte : "gauche", "droite" ou None."""
    img = toile(l, h, ident)
    d = ImageDraw.Draw(img)
    x_min, x_max = 0, l
    if cote_mascotte and mascotte(10) is not None:
        hm = int(h * 0.86)
        larg = mascotte(hm).width
        if cote_mascotte == "gauche":
            poser_mascotte(img, hm, l * 0.02, h * 0.97)
            x_min = l * 0.02 + larg * 0.92
        else:
            poser_mascotte(img, hm, l * 0.98 - larg, h * 0.97)
            x_max = l * 0.98 - larg * 0.92
    cx = (x_min + x_max) / 2
    logo(d, cx, h * 0.17, int(h * 0.13), ident["nom"])
    if bandeau:
        fb = police(int(h * 0.045))
        tl = d.textlength(bandeau, font=fb)
        y = h * 0.33
        pilule(d, (cx - tl / 2 - 40, y - fb.size * 0.9, cx + tl / 2 + 40, y + fb.size * 0.9),
               hex2rgb(couleur_bandeau) if couleur_bandeau else VIOLET, BLANC, 5)
        d.text((cx, y), bandeau, font=fb, fill=BLANC, anchor="mm")
    marge = l * 0.05 if cote_mascotte else l * 0.1
    x0, x1 = x_min + marge, x_max - marge
    pilule(d, (x0, h * 0.42, x1, h * 0.72), BLANC, VIOLET, 10, rayon=60)
    texte_centre(d, grand, (x0 + 50, h * 0.42 + 25, x1 - 50, h * 0.72 - 25), int(h * 0.1))
    texte_centre(d, petit.replace(" !", "\u00a0!").replace(" ?", "\u00a0?"), (x0, h * 0.77, x1, h * 0.93),
                 int(h * 0.05), couleur=BLANC, contour=VIOLET)
    return img


# Zones de l'écran de fin YouTube (1920×1080) : 2 éléments « Vidéo » à placer dans YouTube Studio.
ZONES_VIDEOS_FIN = [(600, 360, 1220, 709), (1260, 360, 1880, 709)]


def fleche_vers(d, depart, arrivee, epaisseur=26):
    (xa, ya), (xb, yb) = depart, arrivee
    ang = math.atan2(yb - ya, xb - xa)
    corps = (xb - math.cos(ang) * epaisseur * 1.6, yb - math.sin(ang) * epaisseur * 1.6)
    d.line([depart, corps], fill=BLANC, width=epaisseur + 14)
    d.line([depart, corps], fill=(230, 30, 40), width=epaisseur)
    pointe = [(xb, yb),
              (corps[0] + math.cos(ang + math.pi / 2) * epaisseur * 1.4, corps[1] + math.sin(ang + math.pi / 2) * epaisseur * 1.4),
              (corps[0] + math.cos(ang - math.pi / 2) * epaisseur * 1.4, corps[1] + math.sin(ang - math.pi / 2) * epaisseur * 1.4)]
    d.polygon(pointe, fill=(230, 30, 40), outline=BLANC, width=6)


def ecran_fin(l, h, ident: dict) -> Image.Image:
    """Écran de fin (demande du 30/11/2026) : seulement 2 carrés pour les prochaines vidéos, logo sur le côté.
    YouTube affiche les vidéos dans ces carrés (éléments cliquables de l'écran de fin) ; la voix dit
    « Clique sur ta prochaine vidéo et n'oublie pas de t'abonner ! »."""
    img = toile(l, h, ident)
    d = ImageDraw.Draw(img)
    logo(d, 290, h * 0.42, 110, ident["nom"], larg_max=500)
    couronne(d, 290, h * 0.66, 220)
    for x0, y0, x1, y1 in ZONES_VIDEOS_FIN:
        d.rounded_rectangle((x0 - 12, y0 - 12, x1 + 12, y1 + 12), radius=32, fill=VIOLET)
        d.rounded_rectangle((x0, y0, x1, y1), radius=22, fill=(255, 255, 255, 70))
    return img


def ecran_fin_enfants(l, h, ident: dict) -> Image.Image:
    """Fin des vidéos « conçues pour les enfants » : YouTube y désactive les écrans de fin cliquables,
    donc pas de carrés vides — juste le badge et un au revoir."""
    img = toile(l, h, ident)
    d = ImageDraw.Draw(img)
    b = filigrane(int(h * 0.42))
    img.alpha_composite(b, (int(l / 2 - b.width / 2), int(h * 0.12)))
    texte_centre(d, "À bientôt pour un nouveau quiz !", (l * 0.1, h * 0.62, l * 0.9, h * 0.8), int(h * 0.09),
                 couleur=BLANC, contour=VIOLET)
    return img


def filigrane(taille: int = 300, avec_couronne: bool = True) -> Image.Image:
    """Badge rond de la marque (filigrane YouTube et logo de l'intro) : pastille orange, COOL / QUIZ, couronne."""
    im = Image.new("RGBA", (taille, taille), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((4, 4, taille - 4, taille - 4), fill=(242, 92, 5), outline=VIOLET, width=max(6, taille // 22))
    d.ellipse((taille * 0.12, taille * 0.12, taille * 0.88, taille * 0.88), fill=(255, 176, 46))
    f = police(int(taille * 0.24))
    ep = max(3, taille // 40)
    y1, y2 = (0.52, 0.74) if avec_couronne else (0.41, 0.63)
    if avec_couronne:
        couronne(d, taille / 2, taille * 0.27, taille * 0.34)
    d.text((taille / 2, taille * y1), "COOL", font=f, fill=BLANC, anchor="mm", stroke_width=ep, stroke_fill=VIOLET)
    d.text((taille / 2, taille * y2), "QUIZ", font=f, fill=JAUNE, anchor="mm", stroke_width=ep, stroke_fill=VIOLET)
    return im


def ecran_titre_vertical(l, h, ident: dict, grand: str, petit: str) -> Image.Image:
    """Accroche et fin des shorts (9:16) : logo, message, couronne (ou mascotte) en bas."""
    img = toile(l, h, ident)
    d = ImageDraw.Draw(img)
    logo(d, l / 2, h * 0.11, int(h * 0.075), ident["nom"], larg_max=l * 0.85)
    pilule(d, (l * 0.06, h * 0.2, l * 0.94, h * 0.46), BLANC, VIOLET, 10, rayon=60)
    texte_centre(d, grand, (l * 0.06 + 50, h * 0.2 + 30, l * 0.94 - 50, h * 0.46 - 30), int(h * 0.06))
    texte_centre(d, petit, (l * 0.06, h * 0.48, l * 0.94, h * 0.58), int(h * 0.035), couleur=BLANC, contour=VIOLET)
    if mascotte(10) is not None:
        poser_mascotte(img, int(h * 0.4), l / 2 - mascotte(int(h * 0.4)).width / 2, h * 0.98)
    else:
        couronne(d, l / 2, h * 0.76, l * 0.45)
    return img


def miniature(ident: dict, accroche: list[str], q_vedette: dict, emojis: list[str], nb_questions: int = 30) -> Image.Image:
    """Miniature 1280×720 : bandeau rouge, fond orange, élément central lisible."""
    l, h = 1280, 720
    img = fond(l, h, ident["clair"], ident["fonce"]).copy()
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, l, 160), fill=VIOLET)            # bandeau violet de la marque (pas de bandeau rouge)
    d.rectangle((0, 150, l, 165), fill=(45, 18, 72))
    blanc, jaune = (" ".join(accroche[:-1]) + " ") if len(accroche) > 1 else "", accroche[-1]
    for t in range(130, 40, -4):
        f = police(t)
        if d.textlength(blanc + jaune, font=f) <= l - 60:
            break
    x = (l - d.textlength(blanc + jaune, font=f)) / 2
    ep = max(3, t // 14)
    d.text((x, 80), blanc, font=f, fill=BLANC, anchor="lm", stroke_width=ep, stroke_fill=ENCRE)
    d.text((x + d.textlength(blanc, font=f), 80), jaune, font=f, fill=JAUNE, anchor="lm",
           stroke_width=ep, stroke_fill=ENCRE)
    a_mascotte = mascotte(10) is not None
    if q_vedette.get("type") == "rebus":
        n = len(q_vedette["elements"])
        t = 260
        x = (l - (n * t + (n - 1) * 30)) / 2 - (80 if a_mascotte else 0)
        for el in q_vedette["elements"]:
            pilule(d, (x, 230, x + t, 230 + t), BLANC, VIOLET, 6, rayon=40)
            elements_rebus(img, d, (x + 20, 250, x + t - 20, 230 + t - 20), [el])
            x += t + 30
        pilule(d, (l / 2 - 300, 560, l / 2 + 300, 660), (230, 30, 40), BLANC, 6)
        d.text((l / 2, 610), "= ???", font=police(64), fill=BLANC, anchor="mm")
    elif q_vedette.get("type") == "mot_cache":
        zone = (40, 215, l - 40, 435)
        tuiles(d, zone, q_vedette["mot"], set(q_vedette["visibles"]), False)
        cachees = [i for i in range(len(q_vedette["mot"])) if i not in q_vedette["visibles"]]
        n = len(q_vedette["mot"])
        gap = max(10, int((zone[2] - zone[0]) * 0.012))
        t = min(zone[3] - zone[1], (zone[2] - zone[0] - gap * (n - 1)) / n, 240)
        x_debut = zone[0] + ((zone[2] - zone[0]) - (n * t + (n - 1) * gap)) / 2
        cible = x_debut + (cachees[0] if cachees else 0) * (t + gap) + t / 2
        fleche(d, (cible - 230, 670), (cible, 470))
    else:
        t = 230
        c0 = l / 2 - (90 if a_mascotte else 0)
        xs = [c0 - 1.15 * t - t / 2, c0 - t / 2, c0 + 1.15 * t - t / 2]
        for x0, car in zip(xs, (emojis + ["❓"] * 3)[:3]):
            pilule(d, (x0, 250, x0 + t, 250 + t), BLANC, VIOLET, 6, rayon=40)
            e = emoji(car, int(t * 0.68))
            img.paste(e, (int(x0 + (t - e.width) / 2), int(250 + (t - e.height) / 2)), e)
        pilule(d, (c0 - 250, 545, c0 + 250, 640), (230, 30, 40), BLANC, 6)
        d.text((c0, 592), f"{nb_questions} QUESTIONS", font=police(58), fill=BLANC, anchor="mm")
    if a_mascotte:
        hm = 285 if q_vedette.get("type") == "mot_cache" else 520
        poser_mascotte(img, hm, l - mascotte(hm).width - 15, h - 5)
    else:
        b = filigrane(190)  # badge rond en bas à GAUCHE : YouTube affiche la durée de la vidéo en bas à droite
        img.paste(b, (18, h - b.height - 14), b)
    return img


def fleche(d, depart, arrivee):
    (xa, ya), (xb, yb) = depart, arrivee
    ctrl = (xb - 20, ya)
    pts = [((1 - t) ** 2 * xa + 2 * (1 - t) * t * ctrl[0] + t ** 2 * xb,
            (1 - t) ** 2 * ya + 2 * (1 - t) * t * ctrl[1] + t ** 2 * yb) for t in [i / 20 for i in range(18)]]
    d.line(pts, fill=BLANC, width=46, joint="curve")
    d.line(pts, fill=(230, 30, 40), width=32, joint="curve")
    tx, ty = pts[-1]
    ang = math.atan2(yb - ty, xb - tx)
    pointe = [(xb + math.cos(ang) * 20, yb + math.sin(ang) * 20),
              (tx + math.cos(ang + 2.2) * 50, ty + math.sin(ang + 2.2) * 50),
              (tx + math.cos(ang - 2.2) * 50, ty + math.sin(ang - 2.2) * 50)]
    d.polygon(pointe, fill=(230, 30, 40), outline=BLANC, width=6)

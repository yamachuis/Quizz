"""Dessin des écrans du quiz (Pillow). Même code pour le 16:9 et le 9:16."""
from __future__ import annotations

from functools import lru_cache

from PIL import Image, ImageDraw, ImageFont

POLICE_GRAS = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
               "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"]
BLANC, NOIR, ENCRE = (255, 255, 255), (0, 0, 0), (17, 24, 39)
VERT, GRIS, JAUNE = (34, 197, 94), (148, 163, 184), (250, 204, 21)
COULEURS_LETTRES = [(239, 68, 68), (59, 130, 246), (234, 179, 8), (34, 197, 94)]


@lru_cache(maxsize=64)
def police(taille: int) -> ImageFont.FreeTypeFont:
    for chemin in POLICE_GRAS:
        try:
            return ImageFont.truetype(chemin, taille)
        except OSError:
            continue
    raise RuntimeError("aucune police grasse trouvée")


def hex2rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


@lru_cache(maxsize=16)
def fond(l: int, h: int, c1: str, c2: str) -> Image.Image:
    a, b = hex2rgb(c1), hex2rgb(c2)
    img = Image.new("RGB", (l, h))
    d = ImageDraw.Draw(img)
    for y in range(h):
        t = y / (h - 1)
        d.line([(0, y), (l, y)], fill=tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3)))
    # motif discret de points d'interrogation
    f = police(max(l, h) // 12)
    for x, y in [(0.03, 0.5), (0.97, 0.42), (0.03, 0.95), (0.97, 0.97)]:
        d.text((x * l, y * h), "?", font=f, fill=tuple(min(255, c + 10) for c in a), anchor="mm")
    return img


def ajuster(d: ImageDraw.ImageDraw, texte: str, larg: int, haut: int, max_t: int, min_t: int = 22):
    """Renvoie (police, lignes) : plus grande taille où le texte tient dans la boîte."""
    for t in range(max_t, min_t - 1, -2):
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
        if len(lignes) * t * 1.25 <= haut and all(d.textlength(x, font=f) <= larg for x in lignes):
            return f, lignes
    return police(min_t), lignes


def texte_centre(d, texte, boite, max_t, couleur=ENCRE, min_t=22):
    x0, y0, x1, y1 = boite
    f, lignes = ajuster(d, texte, x1 - x0, y1 - y0, max_t, min_t)
    hl = f.size * 1.25
    y = (y0 + y1) / 2 - hl * len(lignes) / 2 + hl / 2
    for ligne in lignes:
        d.text(((x0 + x1) / 2, y), ligne, font=f, fill=couleur, anchor="mm")
        y += hl


class Mise:
    """Positions des éléments selon le format."""

    def __init__(self, l: int, h: int):
        self.l, self.h = l, h
        self.portrait = h > l
        m = int(l * 0.06)
        if self.portrait:
            self.entete = (m, 60, l - m, 220)
            self.barre = (m, 250, l - m, 280)
            self.carte = (m, 330, l - m, 830)
            hb, ecart, y = 170, 30, 900
            self.reponses = [(m, y + i * (hb + ecart), l - m, y + i * (hb + ecart) + hb) for i in range(4)]
            self.pied = (m, 1720, l - m, 1860)
        else:
            self.entete = (m, 40, l - m, 160)
            self.barre = (m, 180, l - m, 200)
            self.carte = (m, 240, l - m, 520)
            lb, hb, ex, ey, y = (l - 2 * m - 40) // 2, 190, 40, 36, 580
            self.reponses = [(m + (i % 2) * (lb + ex), y + (i // 2) * (hb + ey),
                              m + (i % 2) * (lb + ex) + lb, y + (i // 2) * (hb + ey) + hb) for i in range(4)]
            self.pied = None


def ecran_question(l, h, couleurs, q: dict, num: int, total: int, niveau: str,
                   restant: int | None, duree: int, revele: bool, pied: str | None = None) -> Image.Image:
    img = fond(l, h, *couleurs).copy()
    d = ImageDraw.Draw(img)
    m = Mise(l, h)
    x0, y0, x1, y1 = m.entete
    fe = police(int((y1 - y0) * 0.42))
    d.text((x0, (y0 + y1) / 2), f"QUESTION {num}/{total}", font=fe, fill=BLANC, anchor="lm")
    if not m.portrait:
        d.text(((x0 + x1) / 2, (y0 + y1) / 2), niveau.upper(), font=fe, fill=JAUNE, anchor="mm")
    # chronomètre
    r = int((y1 - y0) * 0.5)
    cx, cy = x1 - r, (y0 + y1) / 2
    couleur_chrono = VERT if revele else (239, 68, 68) if restant is not None and restant <= 3 else BLANC
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=couleur_chrono, outline=ENCRE, width=6)
    symbole = "✔" if revele else (str(restant) if restant is not None else "?")
    d.text((cx, cy), symbole, font=police(int(r * 1.1)), fill=ENCRE, anchor="mm")
    # barre de temps
    bx0, by0, bx1, by1 = m.barre
    d.rounded_rectangle(m.barre, radius=(by1 - by0) // 2, fill=(255, 255, 255, 60), outline=BLANC, width=2)
    frac = 1.0 if restant is None else max(0.0, restant / duree)
    if revele:
        frac = 0.0
    if frac > 0:
        d.rounded_rectangle((bx0, by0, bx0 + (bx1 - bx0) * frac, by1), radius=(by1 - by0) // 2, fill=JAUNE)
    # carte question
    d.rounded_rectangle(m.carte, radius=36, fill=BLANC, outline=ENCRE, width=6)
    cx0, cy0, cx1, cy1 = m.carte
    pad = 40
    if revele and q.get("explication"):
        hq = (cy1 - cy0) * 0.55
        texte_centre(d, q["question"], (cx0 + pad, cy0 + pad // 2, cx1 - pad, cy0 + hq), 56)
        texte_centre(d, "✔ " + q["explication"], (cx0 + pad, cy0 + hq, cx1 - pad, cy1 - pad // 2), 40,
                     couleur=(21, 128, 61))
    else:
        texte_centre(d, q["question"], (cx0 + pad, cy0 + pad, cx1 - pad, cy1 - pad), 72)
    # réponses
    for i, (boite, choix) in enumerate(zip(m.reponses, q["choix"])):
        bonne = i == q["reponse"]
        if revele:
            fill = VERT if bonne else (226, 232, 240)
            txt = BLANC if bonne else GRIS
        else:
            fill, txt = BLANC, ENCRE
        d.rounded_rectangle(boite, radius=30, fill=fill, outline=ENCRE, width=6)
        bx0, by0, bx1, by1 = boite
        rr = int((by1 - by0) * 0.32)
        lx, ly = bx0 + 30 + rr, (by0 + by1) / 2
        d.ellipse((lx - rr, ly - rr, lx + rr, ly + rr),
                  fill=COULEURS_LETTRES[i] if not revele or bonne else GRIS, outline=ENCRE, width=4)
        d.text((lx, ly), "ABCD"[i], font=police(int(rr * 1.1)), fill=BLANC, anchor="mm")
        texte_centre(d, choix, (lx + rr + 20, by0 + 15, bx1 - 30, by1 - 15), 64, couleur=txt)
    if m.pied and pied:
        texte_centre(d, pied, m.pied, 52, couleur=BLANC)
    return img


def ecran_titre(l, h, couleurs, grand: str, petit: str, bandeau: str | None = None) -> Image.Image:
    img = fond(l, h, *couleurs).copy()
    d = ImageDraw.Draw(img)
    m = int(l * 0.08)
    if bandeau:
        fb = police(int(min(l, h) * 0.05))
        tl = d.textlength(bandeau, font=fb)
        y = int(h * 0.2)
        d.rounded_rectangle(((l - tl) / 2 - 30, y - fb.size, (l + tl) / 2 + 30, y + fb.size),
                            radius=fb.size, fill=JAUNE, outline=ENCRE, width=5)
        d.text((l / 2, y), bandeau, font=fb, fill=ENCRE, anchor="mm")
    d.rounded_rectangle((m, h * 0.3, l - m, h * 0.68), radius=40, fill=BLANC, outline=ENCRE, width=8)
    texte_centre(d, grand, (m + 40, h * 0.3 + 30, l - m - 40, h * 0.68 - 30), int(min(l, h) * 0.11))
    texte_centre(d, petit, (m, h * 0.72, l - m, h * 0.9), int(min(l, h) * 0.055), couleur=BLANC)
    return img


def miniature(couleurs, titre: str, categorie: str) -> Image.Image:
    l, h = 1280, 720
    img = fond(l, h, *couleurs).copy()
    d = ImageDraw.Draw(img)
    d.ellipse((860, 140, 1240, 520), fill=JAUNE, outline=ENCRE, width=10)
    d.text((1050, 330), "?", font=police(300), fill=ENCRE, anchor="mm")
    d.rounded_rectangle((40, 40, 820, 130), radius=30, fill=BLANC, outline=ENCRE, width=6)
    texte_centre(d, categorie.upper(), (60, 45, 800, 125), 50)
    texte_centre(d, titre, (40, 170, 820, 600), 84, couleur=BLANC)
    d.rounded_rectangle((40, 620, 560, 700), radius=24, fill=(239, 68, 68), outline=ENCRE, width=6)
    d.text((300, 660), "30 QUESTIONS", font=police(48), fill=BLANC, anchor="mm")
    return img

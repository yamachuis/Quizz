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
    if ident.get("transparent"):  # le fond animé est superposé ensuite par ffmpeg
        return Image.new("RGBA", (l, h), (0, 0, 0, 0))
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


def camera(img: Image.Image, zoom: float = 1.0, dx: float = 0.0, dy: float = 0.0, flash: float = 0.0) -> Image.Image:
    """Effets de caméra : zoom « punch », secousse et flash blanc."""
    l, h = img.size
    if zoom > 1.001 or abs(dx) > 0.5 or abs(dy) > 0.5:
        z = max(zoom, 1.0 + (abs(dx) + abs(dy)) * 2 / min(l, h))
        grand = img.resize((int(l * z), int(h * z)), Image.BILINEAR)
        x0 = (grand.width - l) / 2 + dx
        y0 = (grand.height - h) / 2 + dy
        img = grand.crop((int(x0), int(y0), int(x0) + l, int(y0) + h))
    if flash > 0.01:
        img = Image.blend(img, Image.new(img.mode, img.size, (255, 255, 255, 255)[: len(img.mode)]), min(flash, 1.0) * 0.8)
    return img


def impact(t: float, instants, force: float = 1.0):
    """Zoom, secousse et flash qui suivent un impact puis s'amortissent en ≈ 0,3 s."""
    zoom, dx, dy, flash = 1.0, 0.0, 0.0, 0.0
    for t0 in instants:
        e = t - t0
        if 0 <= e < 0.35:
            a = (1 - e / 0.35) ** 2 * force
            zoom = max(zoom, 1 + 0.06 * a)
            dx += math.sin(e * 90) * 14 * a
            dy += math.cos(e * 70) * 10 * a
            flash = max(flash, a * 0.5 if e < 0.12 else 0)
    return zoom, dx, dy, flash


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
    """« COOL » et « QUIZ » claquent depuis les côtés, la mascotte surgit entre les deux, le slogan monte."""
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
    t_mots, t_masc, t_slogan = 0.35, 0.75, 1.3

    images = []
    for i in range(int(round(duree * fps))):
        t = i / fps
        img = fond_tournant(l, h, ident, angle=t * 14)
        d = ImageDraw.Draw(img)
        p = rebond(phase(t, 0.0, t_mots), k=2.2)
        coller_centre(img, ca, -ca.width / 2 + (cxa + ca.width / 2) * p, cy)
        coller_centre(img, cb, l + cb.width / 2 + (cxb - l - cb.width / 2) * p, cy)
        if masc and t >= t_masc - 0.25:
            pm = rebond(phase(t, t_masc - 0.25, t_masc + 0.1), k=3.0)
            flottement = math.sin((t - t_masc) * 5.0) * h * 0.012 if t > t_masc else 0
            balance = math.sin(t * 9) * 7 * (1 - phase(t, t_masc, t_masc + 1.2))
            etincelles(d, cxm, cy - hm * 0.05, hm * 0.55, phase(t, t_masc, t_masc + 0.25))
            coller_centre(img, masc, cxm, cy + flottement, pm, balance)
        if t >= t_slogan and ident.get("slogan"):
            ps = rebond(phase(t, t_slogan, t_slogan + 0.35))
            fs = S.police(int(h * 0.055))
            larg = d.textlength(ident["slogan"], font=fs)
            y = h + (h * 0.87 - h) * ps
            S.pilule(d, (l / 2 - larg / 2 - 50, y - fs.size * 0.85, l / 2 + larg / 2 + 50, y + fs.size * 0.85),
                     S.BLANC, S.VIOLET, 7)
            d.text((l / 2, y), ident["slogan"], font=fs, fill=S.ENCRE, anchor="mm")
        images.append(camera(img, *impact(t, [t_mots, t_masc])).convert("RGBA"))
    sons = [(0.0, "whoosh"), (t_mots - 0.03, "pop"), (t_masc - 0.05, "pop"), (t_slogan, "intro")]
    return images, sons


# --- intro courte (5 s) : bienvenue -> abonne-toi -> accroche -> on y va ! -----------
def fleche_bas(d: ImageDraw.ImageDraw, cx: float, cy: float, taille: float) -> None:
    """Flèche rouge vers le bas (vers le bouton d'abonnement sous la vidéo)."""
    w, hh = taille * 0.42, taille
    pts = [(cx - w * 0.45, cy - hh / 2), (cx + w * 0.45, cy - hh / 2), (cx + w * 0.45, cy + hh * 0.05),
           (cx + w, cy + hh * 0.05), (cx, cy + hh / 2), (cx - w, cy + hh * 0.05), (cx - w * 0.45, cy + hh * 0.05)]
    d.polygon(pts, fill=(230, 30, 40), outline=S.BLANC, width=max(4, int(taille * 0.06)))


@lru_cache(maxsize=4)
def calque_couronne(taille: int) -> Image.Image:
    im = Image.new("RGBA", (int(taille * 1.3), int(taille * 1.1)), (0, 0, 0, 0))
    S.couronne(ImageDraw.Draw(im), im.width / 2, im.height / 2 + taille * 0.08, taille)
    return im


def couronne_tournante(taille: int, angle_deg: float) -> Image.Image:
    """Couronne qui tourne sur elle-même (rotation verticale simulée par un écrasement horizontal)."""
    c = calque_couronne(taille)
    cos = math.cos(math.radians(angle_deg))
    larg = max(2, int(c.width * max(0.06, abs(cos))))
    im = c.resize((larg, c.height), Image.BILINEAR)
    if cos < 0:  # face arrière un peu plus sombre
        sombre = Image.new("RGBA", im.size, (150, 90, 0, 0))
        sombre.putalpha(im.getchannel("A").point(lambda a: int(a * 0.35)))
        im = Image.alpha_composite(im, sombre)
    return im


def couper_accroche(texte: str) -> tuple[str, str]:
    """« Connais-tu bien la géographie ? » -> (« Connais-tu bien », « la géographie ? »)."""
    mots = texte.split()
    for i, m in enumerate(mots):
        if m.lower() in ("bien", "trouver", "deviner", "sera"):
            return " ".join(mots[: i + 1]), " ".join(mots[i + 1:])
    milieu = max(1, len(mots) // 2)
    return " ".join(mots[:milieu]), " ".join(mots[milieu:])


def sous_titre(img: Image.Image, texte: str, progres: float = 1.0) -> None:
    """Sous-titres (texte de la voix off) : texte jaune à contour violet, sans bandeau (style propre à Cool Quiz)."""
    if progres <= 0 or not texte:
        return
    l, h = img.size
    calque = calque_mot(texte, int(h * 0.045), S.JAUNE)
    coller_centre(img, calque, l / 2, h * 0.9, 0.85 + 0.15 * doux(progres))


@lru_cache(maxsize=32)
def tuile_emoji(car: str, taille: int) -> Image.Image:
    im = Image.new("RGBA", (taille + 16, taille + 26), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    S.pilule(d, (8, 8, taille + 8, taille + 8), S.BLANC, S.VIOLET, max(4, taille // 30), rayon=taille * 0.2)
    e = S.emoji(car, int(taille * 0.66))
    im.paste(e, (int(8 + (taille - e.width) / 2), int(8 + (taille - e.height) / 2)), e)
    return im


_GRILLE_INTRO = {}


def fond_intro(l: int, h: int, t: float) -> Image.Image:
    """Fond de la scène logo, propre à Cool Quiz : orange de la marque à larges rayures diagonales qui défilent."""
    if (l, h) not in _GRILLE_INTRO:
        y, x = np.mgrid[0:h, 0:l].astype(np.float32)
        r = np.clip(np.hypot(x - l / 2, y - h / 2) / math.hypot(l / 2, h / 2), 0, 1)[..., None]
        a, b = np.array((255, 176, 46), np.float32), np.array((242, 92, 5), np.float32)
        _GRILLE_INTRO[(l, h)] = (x + y, a + (b - a) * r)
    diag, base = _GRILLE_INTRO[(l, h)]
    claire = base + (255 - base) * 0.18
    masque = (np.floor((diag - t * 500) / 140) % 2 == 0)[..., None]
    return Image.fromarray(np.where(masque, claire, base).clip(0, 255).astype(np.uint8)).convert("RGBA")


def confettis(d: ImageDraw.ImageDraw, l: int, h: int, u: float, graine: int = 5) -> None:
    if u <= 0:
        return
    rng = np.random.default_rng(graine)
    couleurs = [S.JAUNE, S.BLANC, (233, 30, 99), (30, 120, 230), (34, 170, 70), S.VIOLET]
    for k in range(70):
        x0, vx, vy = rng.uniform(0.3, 0.7) * l, rng.uniform(-900, 900), rng.uniform(-1300, -500)
        x = x0 + vx * u
        y = h * 0.45 + vy * u + 1600 * u * u
        taille = rng.uniform(10, 22)
        ang = u * rng.uniform(5, 15) + k
        dx, dy = math.cos(ang) * taille, math.sin(ang) * taille * 0.5
        d.polygon([(x - dx, y - dy), (x + dy, y - dx * 0.5), (x + dx, y + dy), (x - dy, y + dx * 0.5)],
                  fill=couleurs[k % len(couleurs)])


POSITIONS_ILLUSTRATIONS = [(0.07, 0.15), (0.93, 0.15), (0.07, 0.84), (0.93, 0.84), (0.3, 0.11), (0.7, 0.11),
                           (0.3, 0.88), (0.7, 0.88)]  # en haut et en bas : jamais sur le texte


def intro_courte(l: int, h: int, ident: dict, accroche: str, duree: float = 5.0, fps: int = 30,
                 temps: tuple[float, float, float] | None = None, illustrations: list[str] | None = None):
    """Intro de 5 s : « Bienvenue sur Cool Quiz » / « N'oublie pas de t'abonner… » / accroche / « On y va ! ».
    Emblème : la couronne qui tourne entre COOL et QUIZ (sans mascotte). Sous-titres = texte de la voix off."""
    e = duree / 5.0
    tB, tC, tGo = temps if temps else (1.7 * e, 3.3 * e, 4.2 * e)  # temps : calés sur la voix off
    a, b = S.decouper_nom(ident["nom"])
    taille = int(h * 0.23)
    ca, cb = calque_mot(a.upper(), taille, S.BLANC), calque_mot(b.upper(), taille, S.JAUNE)
    tc = int(h * 0.3)
    lc = calque_couronne(tc).width
    ecart = int(l * 0.02)
    total = ca.width + ecart + lc + ecart + cb.width
    x0 = (l - total) / 2
    cy = h * 0.45
    cxa, cxc, cxb = x0 + ca.width / 2, x0 + ca.width + ecart + lc / 2, x0 + total - cb.width / 2
    badge = S.filigrane(int(h * 0.6), avec_couronne=False)
    oublie = calque_mot("N'OUBLIE PAS DE", int(h * 0.08), S.BLANC)
    abonner = calque_mot("T'ABONNER !", int(h * 0.15), S.JAUNE)
    debut_acc, fin_acc = couper_accroche(accroche)
    acc1 = calque_mot(debut_acc, int(h * 0.12), S.BLANC)
    acc2 = calque_mot(fin_acc, int(h * 0.17), S.JAUNE)
    go = calque_mot("ON Y VA !", int(h * 0.27), S.JAUNE)
    images = []
    for i in range(int(round(duree * fps))):
        t = i / fps
        img = fond_tournant(l, h, ident, angle=t * 16)
        d = ImageDraw.Draw(img)
        if t < tB:  # A. Badge rond Cool Quiz + couronne qui se pose + confettis (identité propre)
            img = fond_intro(l, h, t)
            d = ImageDraw.Draw(img)
            pb = rebond(phase(t, 0.05 * e, 0.45 * e), k=2.0)
            coller_centre(img, badge, l / 2, h * 0.47 + math.sin(t * 4) * h * 0.006, pb, -200 * (1 - doux(phase(t, 0.05 * e, 0.45 * e))))
            if t >= 0.4 * e:  # gimmick : la couronne tombe en tournant et se pose sur le badge
                pc = doux(phase(t, 0.4 * e, 0.75 * e))
                angle = 900 * pc + 360 * doux(phase(t, 1.15 * e, 1.45 * e))
                yc = -h * 0.2 + (h * 0.47 - badge.height * 0.5 + h * 0.02 + h * 0.2) * rebond(phase(t, 0.4 * e, 0.75 * e), k=1.4)
                coller_centre(img, couronne_tournante(int(h * 0.26), angle), l / 2, yc)
            confettis(d, l, h, t - 0.72 * e)
            for k, car in enumerate((illustrations or [])[:4]):  # aperçu du quiz dès le début
                x, y = [(0.12, 0.2), (0.88, 0.2), (0.12, 0.74), (0.88, 0.74)][k]
                p_i = rebond(phase(t, 0.5 * e + k * 0.08, 0.75 * e + k * 0.08), k=2.4)
                coller_centre(img, tuile_emoji(car, int(h * 0.17)), x * l, y * h + math.sin(t * 4 + k) * 8,
                              p_i, math.sin(t * 3 + k) * 8)
            sous_titre(img, f"Bienvenue sur {ident['nom']} !", phase(t, 0.2 * e, 0.4 * e))
        elif t < tC:  # B. N'oublie pas de t'abonner (bouton + flèche vers le bas)
            u = t - tB
            coller_centre(img, oublie, l / 2, h * 0.13, 2.0 - 1.0 * rebond(phase(u, 0, 0.18 * e)))
            if u >= 0.15 * e:
                coller_centre(img, abonner, l / 2, h * 0.29, 2.2 - 1.2 * rebond(phase(u, 0.15 * e, 0.35 * e)))
            clic = 1.1 * e
            abonne = u >= clic
            pulsation = 1 + 0.05 * math.sin(t * 12) if not abonne else 1.0
            coller_centre(img, calque_bouton(abonne), l / 2, h * 0.5,
                          rebond(phase(u, 0.3 * e, 0.55 * e)) * pulsation * (0.92 if clic <= u < clic + 0.1 else 1))
            if u >= 0.45 * e:
                fleche_bas(d, l / 2, h * 0.7 + abs(math.sin(t * 9)) * h * 0.025, h * 0.14 * rebond(phase(u, 0.45 * e, 0.65 * e)))
            sous_titre(img, "N'oublie pas de t'abonner pour de nouveaux quiz fun !", phase(u, 0, 0.2 * e))
        else:  # C. Accroche du thème puis ON Y VA !
            u = t - tC
            for k, car in enumerate((illustrations or [])[:len(POSITIONS_ILLUSTRATIONS)]):  # images du quiz
                x, y = POSITIONS_ILLUSTRATIONS[k]
                p_i = rebond(phase(u, k * 0.07, k * 0.07 + 0.25), k=2.4)
                coller_centre(img, tuile_emoji(car, int(h * 0.18)), x * l, y * h + math.sin(t * 5 + k) * 10,
                              p_i, math.sin(t * 4 + k * 1.7) * 10)
            if t < tGo:
                coller_centre(img, acc1, l / 2, h * 0.36, 2.0 - 1.0 * rebond(phase(u, 0, 0.2 * e)))
                if u >= 0.2 * e:
                    coller_centre(img, acc2, l / 2, h * 0.56, 2.3 - 1.3 * rebond(phase(u, 0.2 * e, 0.42 * e)))
            else:
                g = t - tGo
                rayon = h * (0.2 + g * 1.6)
                d.ellipse((l / 2 - rayon, h / 2 - rayon, l / 2 + rayon, h / 2 + rayon), outline=S.JAUNE,
                          width=max(2, int(20 * (1 - min(g / 0.6, 1)))))
                coller_centre(img, go, l / 2, h * 0.52, rebond(phase(g, 0, 0.22 * e), k=2.6))
                coller_centre(img, couronne_tournante(int(h * 0.22), 360 * doux(phase(g, 0.1 * e, 0.5 * e))),
                              l / 2, h * 0.52 - go.height * 0.72, rebond(phase(g, 0.05 * e, 0.3 * e), k=2.4))
        impacts = [0.45 * e, 0.75 * e, tB, tB + 0.35 * e, tC, tC + 0.42 * e, tGo]
        images.append(camera(img, *impact(t, impacts, 0.9)))
    sons = [(0.0, "whoosh"), (0.42 * e, "pop"), (0.74 * e, "bling"), (1.15 * e, "bling"), (tB, "whoosh"),
            (tB + 0.33 * e, "pop"), (tB + 1.1 * e, "clic"), (tB + 1.15 * e, "cloche"), (tC, "whoosh"),
            (tC + 0.4 * e, "pop"), (tGo, "gong"), (tGo + 0.1 * e, "bling")]
    return images, sons


# --- teaser : « Peux-tu trouver les 30 réponses ? » + aperçu des 3 niveaux --------
def _carte_teaser(q: dict, libelle: str, couleur: tuple, taille: int) -> Image.Image:
    im = Image.new("RGBA", (taille + 20, int(taille * 1.25) + 30), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    S.pilule(d, (10, 10, taille + 10, taille + 10), S.BLANC, S.VIOLET, 8, rayon=int(taille * 0.16))
    if q.get("type") == "rebus":
        S.elements_rebus(im, d, (30, 30, taille - 10, taille - 10), q["elements"][:3])
    elif q.get("type") == "mot_cache":
        cache = " ".join(c if i in q["visibles"] else "_" for i, c in enumerate(q["mot"]))
        S.texte_centre(d, cache, (30, 30, taille - 10, taille - 10), int(taille * 0.2))
    else:
        e = S.emoji(q.get("emoji") or "❓", int(taille * 0.62))
        im.paste(e, (int(10 + (taille - e.width) / 2), int(10 + (taille - e.height) / 2)), e)
    yb = taille + 25
    S.pilule(d, (10, yb, taille + 10, yb + int(taille * 0.22)), couleur, S.BLANC, 5)
    d.text((taille / 2 + 10, yb + taille * 0.11), libelle.upper(), font=S.police(int(taille * 0.13)),
           fill=S.BLANC, anchor="mm")
    return im


def teaser(l: int, h: int, ident: dict, script: dict, duree: float, fps: int = 30):
    total = sum(len(m["questions"]) for m in script["manches"])
    ligne1 = calque_mot("PEUX-TU TROUVER", int(h * 0.11), S.BLANC)
    ligne2 = calque_mot(f"LES {total} RÉPONSES ?", int(h * 0.13), S.JAUNE)
    t_cartes = [1.0, 1.45, 1.9]
    cartes = []
    for k, m in enumerate(script["manches"][:3]):
        niveau = m.get("niveau") or (k + 1)
        cartes.append(_carte_teaser(m["questions"][0], ident["libelles"][niveau - 1], S.NIVEAUX[niveau], int(h * 0.3)))
    xs = [l * 0.25, l * 0.5, l * 0.75]
    images = []
    for i in range(int(round(duree * fps))):
        t = i / fps
        img = fond_tournant(l, h, ident, angle=40 + t * 14)
        coller_centre(img, ligne1, l / 2, h * 0.14, 2.2 - 1.2 * rebond(phase(t, 0.0, 0.3)) if t >= 0 else 0)
        if t >= 0.4:
            coller_centre(img, ligne2, l / 2, h * 0.29, 2.4 - 1.4 * rebond(phase(t, 0.4, 0.7)))
        for k, (carte, t0) in enumerate(zip(cartes, t_cartes)):
            if t >= t0:
                p = rebond(phase(t, t0, t0 + 0.3), k=2.0)
                x = l + carte.width + (xs[k] - l - carte.width) * p
                angle = (1 - p) * -25 + math.sin(t * 4 + k) * 3
                coller_centre(img, carte, x, h * 0.66 + math.sin(t * 5 + k * 2) * h * 0.008, 1.0, angle)
        images.append(camera(img, *impact(t, [0.3, 0.7] + [x + 0.3 for x in t_cartes])).convert("RGBA"))
    sons = [(0.0, "whoosh"), (0.3, "pop"), (0.4, "whoosh"), (0.7, "pop")] + \
           [(x, "whoosh") for x in t_cartes] + [(x + 0.28, "pop") for x in t_cartes]
    return images, sons


# --- titre de l'épisode, animé ---------------------------------------------------
def titre_anime(l: int, h: int, ident: dict, titre: str, sous_titre: str, badge: str | None,
                couleur_badge: str | None, duree: float, fps: int = 30):
    hm = int(h * 0.86)
    masc = S.mascotte(hm)
    larg_m = masc.width if masc else 0
    x_min = l * 0.02 + larg_m * 0.92
    cx = (x_min + l) / 2
    x0, x1 = x_min + l * 0.04, l - l * 0.04
    carte = Image.new("RGBA", (int(x1 - x0) + 20, int(h * 0.32) + 30), (0, 0, 0, 0))
    dc = ImageDraw.Draw(carte)
    S.pilule(dc, (10, 10, carte.width - 10, carte.height - 20), S.BLANC, S.VIOLET, 10, rayon=60)
    S.texte_centre(dc, titre, (60, 35, carte.width - 60, carte.height - 45), int(h * 0.1))
    calque_badge = None
    if badge:
        fb = S.police(int(h * 0.045))
        lb = int(ImageDraw.Draw(Image.new("RGBA", (1, 1))).textlength(badge, font=fb)) + 100
        calque_badge = Image.new("RGBA", (lb + 20, int(fb.size * 2.2) + 20), (0, 0, 0, 0))
        db = ImageDraw.Draw(calque_badge)
        S.pilule(db, (10, 10, lb + 10, fb.size * 1.9 + 10), S.hex2rgb(couleur_badge) if couleur_badge else S.VIOLET,
                 S.BLANC, 5)
        db.text(((lb + 20) / 2, fb.size * 0.95 + 10), badge, font=fb, fill=S.BLANC, anchor="mm")
    calque_sous = calque_mot(sous_titre, int(h * 0.05), S.BLANC)
    images = []
    for i in range(int(round(duree * fps))):
        t = i / fps
        img = fond_tournant(l, h, ident, angle=80 + t * 14)
        d = ImageDraw.Draw(img)
        if masc:
            p = rebond(phase(t, 0.0, 0.35))
            img.alpha_composite(masc, (int(-larg_m + (l * 0.02 + larg_m) * p),
                                       int(h * 0.97 - hm + math.sin(t * 4) * h * 0.01)))
        S.logo(d, cx, h * 0.15, int(h * 0.11), ident["nom"])
        if calque_badge is not None:
            p = rebond(phase(t, 0.15, 0.45))
            coller_centre(img, calque_badge, cx, -h * 0.1 + (h * 0.33 + h * 0.1) * p)
        coller_centre(img, carte, cx, h * 0.57, rebond(phase(t, 0.3, 0.65), k=2.4))
        if t >= 0.8:
            coller_centre(img, calque_sous, cx, h * 0.85, rebond(phase(t, 0.8, 1.1)))
        images.append(camera(img, *impact(t, [0.65])).convert("RGBA"))
    sons = [(0.0, "whoosh"), (0.4, "whoosh"), (0.63, "pop"), (0.8, "pop")]
    return images, sons


# --- compte à rebours : 3, 2, 1… C'EST PARTI ! -------------------------------------
def compte_a_rebours(l: int, h: int, ident: dict, duree: float, fps: int = 30):
    pas = (duree - 0.9) / 3
    chiffres = [calque_mot(str(n), int(h * 0.42), c) for n, c in ((3, S.BLANC), (2, S.JAUNE), (1, S.BLANC))]
    parti = calque_mot("C'EST PARTI !", int(h * 0.17), S.JAUNE)
    instants = [k * pas for k in range(3)] + [3 * pas]
    images = []
    for i in range(int(round(duree * fps))):
        t = i / fps
        img = fond_tournant(l, h, ident, angle=120 + t * 30)
        d = ImageDraw.Draw(img)
        k = min(int(t // pas), 3)
        e = t - instants[k]
        rayon = h * (0.18 + e * 1.4)
        d.ellipse((l / 2 - rayon, h / 2 - rayon, l / 2 + rayon, h / 2 + rayon),
                  outline=S.BLANC if k < 3 else S.JAUNE, width=max(2, int(18 * (1 - min(e / 0.6, 1)))))
        if k < 3:
            coller_centre(img, chiffres[k], l / 2, h / 2, 2.0 - 1.0 * rebond(phase(e, 0, 0.18)))
        else:
            coller_centre(img, parti, l / 2, h / 2, rebond(phase(e, 0, 0.25), k=2.6))
            if S.mascotte(10) is not None:
                coller_centre(img, S.mascotte(int(h * 0.4)), l * 0.88, h * 0.75 - 30 * math.sin(e * 12),
                              rebond(phase(e, 0, 0.3)))
        images.append(camera(img, *impact(t, instants, 0.8)).convert("RGBA"))
    sons = [(x, "tic_fort") for x in instants[:3]] + [(instants[3], "gong")]
    return images, sons


# --- accroche animée des shorts (9:16) ---------------------------------------------
def accroche_short(l: int, h: int, ident: dict, nb: int, duree: float, fps: int = 30):
    l1 = calque_mot("TROUVERAS-TU", int(h * 0.065), S.BLANC)
    l2 = calque_mot(f"LES {nb} RÉPONSES ?", int(h * 0.07), S.JAUNE)
    l3 = calque_mot("Du plus facile au plus difficile !", int(h * 0.03), S.BLANC)
    hm = int(h * 0.42)
    masc = S.mascotte(hm)
    images = []
    for i in range(int(round(duree * fps))):
        t = i / fps
        img = fond_tournant(l, h, ident, angle=t * 18)
        d = ImageDraw.Draw(img)
        S.logo(d, l / 2, h * 0.09, int(h * 0.06), ident["nom"], larg_max=l * 0.8)
        coller_centre(img, l1, l / 2, h * 0.24, 2.2 - 1.2 * rebond(phase(t, 0.0, 0.25)))
        if t >= 0.3:
            coller_centre(img, l2, l / 2, h * 0.33, 2.4 - 1.4 * rebond(phase(t, 0.3, 0.55)))
        if t >= 0.7:
            coller_centre(img, l3, l / 2, h * 0.42, rebond(phase(t, 0.7, 0.95)))
        if masc and t >= 0.5:
            coller_centre(img, masc, l / 2, h * 0.75 + math.sin(t * 5) * h * 0.01,
                          rebond(phase(t, 0.5, 0.85), k=2.8), math.sin(t * 8) * 6 * (1 - phase(t, 0.85, 2.0)))
        elif t >= 0.5:
            coller_centre(img, couronne_tournante(int(l * 0.45), 720 * doux(phase(t, 0.5, 1.4))),
                          l / 2, h * 0.7 + math.sin(t * 5) * h * 0.01, rebond(phase(t, 0.5, 0.85), k=2.8))
        images.append(camera(img, *impact(t, [0.25, 0.55, 0.85])).convert("RGBA"))
    sons = [(0.0, "whoosh"), (0.24, "pop"), (0.3, "whoosh"), (0.54, "pop"), (0.82, "pop")]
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
        images.append(img.convert("RGBA"))
    sons = [(0.1, "whoosh"), (clic, "clic"), (clic + 0.08, "cloche"), (duree - 1.0, "pop")]
    return images, sons

"""Fond animé en boucle, très dynamique (demande du 30/11/2026).

La boucle enchaîne 4 styles de 5 s, chacun dans une couleur différente, avec un flash entre deux :
  1. rayons qui tournent vite ;
  2. rayures diagonales qui défilent ;
  3. cercles qui s'agrandissent depuis le centre ;
  4. formes (ronds, triangles, carrés, étoiles) qui rebondissent, tournent et tremblent.
Rendue une seule fois par palette et par format, puis superposée sous les écrans par ffmpeg."""
from __future__ import annotations

import colorsys
import math
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from . import slides as S

FPS = 30
DUREE_STYLE = 5.0
STYLES = ("rayons", "rayures", "cercles", "formes")
VERSION = 2  # change le nom du cache quand le rendu évolue


def teinte(hexa: str, decalage: float) -> tuple[int, int, int]:
    """Même couleur, teinte décalée (en tours de roue chromatique)."""
    r, g, b = [v / 255 for v in S.hex2rgb(hexa)]
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    r, g, b = colorsys.hls_to_rgb((h + decalage) % 1.0, l, min(1.0, s * 1.05))
    return int(r * 255), int(g * 255), int(b * 255)


def palettes(clair: str, fonce: str) -> list[tuple[tuple, tuple]]:
    """4 palettes qui alternent : la couleur de la catégorie, puis trois variantes de teinte."""
    return [(teinte(clair, d), teinte(fonce, d)) for d in (0.0, 0.09, -0.09, 0.45)]


class _Grille:
    def __init__(self, l: int, h: int):
        y, x = np.mgrid[0:h, 0:l].astype(np.float32)
        self.x, self.y = x, y
        cx, cy = l / 2, h / 2
        self.r = np.hypot(x - cx, y - cy)
        self.t = np.clip(self.r / math.hypot(cx, cy), 0, 1)[..., None]
        self.angle = np.arctan2(y - cy, x - cx)


def _degrade(g: _Grille, a, b):
    a, b = np.array(a, np.float32), np.array(b, np.float32)
    base = a + (b - a) * g.t
    return base, base + (255 - base) * 0.16 * (1 - g.t)


def _image_motif(g: _Grille, style: str, u: float, a, b) -> np.ndarray:
    base, clair = _degrade(g, a, b)
    if style == "rayons":  # rayons qui tournent vite (≈ 1 tour toutes les 6 s)
        secteur = 2 * np.pi / 28
        masque = (np.floor((g.angle + u * 1.05) / secteur) % 2 == 0)
    elif style == "rayures":  # rayures diagonales qui défilent
        larg = 90
        masque = (np.floor((g.x + g.y - u * 420) / larg) % 2 == 0)
    else:  # cercles qui s'agrandissent depuis le centre
        larg = 110
        masque = (np.floor((g.r - u * 260) / larg) % 2 == 0)
    return np.where(masque[..., None], clair, base)


def _formes(img: Image.Image, u: float, a, b, graine: int = 11) -> None:
    """Formes qui rebondissent, tournent et tremblent, en couleurs alternées."""
    l, h = img.size
    rng = np.random.default_rng(graine)
    d = ImageDraw.Draw(img)
    couleurs = [tuple(min(255, int(v + (255 - v) * 0.45)) for v in a), S.JAUNE, (255, 255, 255),
                tuple(min(255, int(v * 0.6)) for v in b)]
    for k in range(26):
        x0, y0 = rng.uniform(0, l), rng.uniform(0, h)
        taille = rng.uniform(0.04, 0.09) * h
        vitesse = rng.uniform(0.6, 1.6)
        sorte = k % 4
        cx = x0 + math.sin(u * vitesse * 2 + k) * 40 + math.sin(u * 37 + k) * 4  # tremblement
        cy = y0 + abs(math.sin(u * vitesse * 3 + k)) * -60 + math.cos(u * 41 + k) * 4  # rebond
        rot = u * vitesse * 120 + k * 30
        couleur = couleurs[(k + int(u * 2)) % len(couleurs)]
        pts = []
        if sorte == 0:
            d.ellipse((cx - taille, cy - taille, cx + taille, cy + taille), outline=couleur, width=int(taille * 0.28))
            continue
        n = {1: 3, 2: 4, 3: 10}[sorte]
        for i in range(n):
            ang = math.radians(rot + i * 360 / n)
            r = taille if sorte != 3 or i % 2 == 0 else taille * 0.45
            pts.append((cx + math.cos(ang) * r, cy + math.sin(ang) * r))
        d.polygon(pts, fill=couleur)


def boucle(l: int, h: int, clair: str, fonce: str, dossier: Path) -> Path:
    dossier.mkdir(parents=True, exist_ok=True)
    sortie = dossier / f"fond_v{VERSION}_{clair.strip('#')}_{fonce.strip('#')}_{l}x{h}.mp4"
    if sortie.exists():
        return sortie
    g = _Grille(l, h)
    pals = palettes(clair, fonce)
    n_style = int(DUREE_STYLE * FPS)
    proc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                             "-s", f"{l}x{h}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast",
                             "-crf", "18", "-pix_fmt", "yuv420p", str(sortie)], stdin=subprocess.PIPE)
    for k_style, style in enumerate(STYLES):
        a, b = pals[k_style]
        for i in range(n_style):
            u = i / FPS
            if style == "formes":
                base, eclair = _degrade(g, a, b)
                secteur = 2 * np.pi / 20
                masque = (np.floor((g.angle - u * 0.5) / secteur) % 2 == 0)
                img = Image.fromarray(np.where(masque[..., None], eclair, base).clip(0, 255).astype(np.uint8))
                _formes(img, u, a, b)
            else:
                img = Image.fromarray(_image_motif(g, style, u, a, b).clip(0, 255).astype(np.uint8))
            if i < 5:  # flash entre deux styles
                img = Image.blend(img, Image.new("RGB", img.size, (255, 255, 255)), 0.55 * (1 - i / 5))
            proc.stdin.write(img.tobytes())
    proc.stdin.close()
    proc.wait()
    return sortie

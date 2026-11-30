"""Fond animé en boucle (sans coupure) : dégradé radial, rayons qui tournent lentement et motif de tuiles
« A B C D ? » qui défile en diagonale. Rendu une seule fois par couleur et par format, puis réutilisé :
le contenu des écrans (images transparentes) est superposé par ffmpeg."""
from __future__ import annotations

import math
import subprocess
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from . import slides as S

DUREE, FPS, TUILE = 3.0, 30, 240


@lru_cache(maxsize=4)
def _tuile(clair: str) -> Image.Image:
    """Tuile du motif : petits carrés arrondis avec une lettre, très discrets."""
    c = S.hex2rgb(clair)
    teinte = tuple(min(255, int(v + (255 - v) * 0.35)) for v in c) + (70,)
    im = Image.new("RGBA", (TUILE, TUILE), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    f = S.police(58)
    for (x, y), lettre in zip([(0, 0), (TUILE // 2, TUILE // 2)], ["A", "?"]):
        for ox, oy in [(0, 0), (TUILE, 0), (0, TUILE), (TUILE, TUILE)]:
            bx, by = x - ox + 20, y - oy + 20
            d.rounded_rectangle((bx, by, bx + 80, by + 80), radius=18, outline=teinte, width=6)
            d.text((bx + 40, by + 42), lettre, font=f, fill=teinte, anchor="mm")
    return im


def boucle(l: int, h: int, clair: str, fonce: str, dossier: Path) -> Path:
    dossier.mkdir(parents=True, exist_ok=True)
    sortie = dossier / f"fond_{clair.strip('#')}_{fonce.strip('#')}_{l}x{h}.mp4"
    if sortie.exists():
        return sortie
    a, b = np.array(S.hex2rgb(clair), float), np.array(S.hex2rgb(fonce), float)
    y, x = np.mgrid[0:h, 0:l]
    cx, cy = l / 2, h * 0.5
    t = np.clip(np.hypot(x - cx, y - cy) / math.hypot(l / 2, h / 2), 0, 1)[..., None]
    base = a + (b - a) * t
    eclairci = base + (255 - base) * 0.12 * (1 - t)
    angle = np.arctan2(y - cy, x - cx)
    secteur = 2 * np.pi / 32
    motif = Image.new("RGBA", (l + TUILE, h + TUILE))
    tuile = _tuile(clair)
    for ty in range(0, h + TUILE, TUILE):
        for tx in range(0, l + TUILE, TUILE):
            motif.alpha_composite(tuile, (tx, ty))
    n = int(DUREE * FPS)
    proc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                             "-s", f"{l}x{h}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast",
                             "-crf", "18", "-pix_fmt", "yuv420p", str(sortie)], stdin=subprocess.PIPE)
    for k in range(n):
        p = k / n
        rayons = (np.floor((angle + p * 2 * secteur) / secteur) % 2 == 0)[..., None]
        img = Image.fromarray(np.where(rayons, eclairci, base).clip(0, 255).astype(np.uint8)).convert("RGBA")
        dec = int(p * TUILE)
        img.alpha_composite(motif.crop((TUILE - dec, TUILE - dec, TUILE - dec + l, TUILE - dec + h)))
        proc.stdin.write(img.convert("RGB").tobytes())
    proc.stdin.close()
    proc.wait()
    return sortie

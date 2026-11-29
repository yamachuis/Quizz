"""Détoure la mascotte Wizzigo de l'image de proposition (contour blanc type autocollant).

Usage : python outils/detourer_mascotte.py assets/mascotte/source_proposition.png assets/mascotte/wizzigo.png
Méthode : le grand liseré blanc sert de bordure ; sous les chaussures (sans liseré), le trait noir
prend le relais. On remplit la silhouette, puis on retire les trous de fond (boucle du bras, arceau
du casque) désignés par des points-graines.
"""
import sys

import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage as ndi

GRAINES = [(150, 520), (255, 228)]  # fond dans la boucle du bras gauche et dans l'arceau du casque


def detourer(src: str, dst: str) -> None:
    crop = Image.open(src).convert("RGB").crop((0, 0, 620, 941))
    a = np.asarray(crop).astype(int)
    mn, sat = np.min(a, 2), np.max(a, 2) - np.min(a, 2)
    bas = np.zeros(mn.shape, bool)
    bas[820:] = True
    blanc = ((mn > 180) & (sat < 70)) | (bas & (mn > 130) & (sat < 110))
    lab, n = ndi.label(blanc)
    contour = lab == (1 + int(np.argmax(ndi.sum(blanc, lab, range(1, n + 1)))))
    contour |= bas & ndi.binary_dilation(np.max(a, 2) < 70, iterations=1)
    plein = ndi.binary_fill_holes(contour)
    barriere = contour | ndi.binary_dilation(np.max(a, 2) < 90, iterations=1)
    lab3, _ = ndi.label(plein & ~barriere)
    for x, y in GRAINES:
        k = lab3[y, x]
        if k and (lab3 == k).sum() < 40000:
            plein &= ~ndi.binary_dilation(lab3 == k, iterations=1)
    alpha = Image.fromarray((plein * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7))
    rgba = crop.convert("RGBA")
    rgba.putalpha(alpha)
    rgba.crop(rgba.getbbox()).save(dst)


if __name__ == "__main__":
    detourer(sys.argv[1], sys.argv[2])

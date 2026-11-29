"""Bande son synthétisée (tic-tac, gong) : libre de droits par construction."""
from __future__ import annotations

import wave
from pathlib import Path

import numpy as np

TAUX = 44100


def _son(freqs, duree, decroissance, volume):
    t = np.arange(int(TAUX * duree)) / TAUX
    s = sum(np.sin(2 * np.pi * f * t) for f in freqs) / len(freqs)
    return s * np.exp(-t * decroissance) * volume


SONS = {
    "tic": _son([1200], 0.05, 60, 0.35),
    "tic_fort": _son([1600], 0.08, 40, 0.5),
    "gong": _son([880, 1320, 1760], 0.9, 4, 0.5),
    "intro": _son([523, 659, 784], 1.2, 2.5, 0.45),
}


def ecrire_piste(evenements: list[tuple[float, str]], duree: float, chemin: Path) -> None:
    piste = np.zeros(int(TAUX * duree) + TAUX)
    for t, nom in evenements:
        s = SONS[nom]
        i = int(t * TAUX)
        piste[i:i + len(s)] += s[: len(piste) - i]
    piste = np.clip(piste, -1, 1)
    with wave.open(str(chemin), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(TAUX)
        w.writeframes((piste * 32767).astype("<i2").tobytes())

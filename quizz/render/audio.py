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


def _souffle(duree, volume):
    """Bruit filtré qui monte puis descend : effet « whoosh »."""
    n = int(TAUX * duree)
    bruit = np.random.default_rng(7).standard_normal(n)
    lisse = np.convolve(bruit, np.ones(40) / 40, mode="same")
    env = np.sin(np.linspace(0, np.pi, n)) ** 2
    return lisse * env * volume * 3


SONS = {
    "whoosh": _souffle(0.45, 0.5),
    "pop": _son([660, 990], 0.25, 14, 0.55),
    "clic": _son([2200], 0.04, 90, 0.6),
    "cloche": _son([1318, 1975, 2637], 1.0, 3.5, 0.35),
    "bling": np.concatenate([_son([f], 0.09, 25, 0.35) for f in (1568, 2093, 2637)] + [_son([3136, 4186], 0.6, 6, 0.3)]),
    "tic": _son([1200], 0.05, 60, 0.35),
    "tic_fort": _son([1600], 0.08, 40, 0.5),
    "gong": _son([880, 1320, 1760], 0.9, 4, 0.5),
    "intro": _son([523, 659, 784], 1.2, 2.5, 0.45),
}


def _grosse_caisse():
    t = np.arange(int(TAUX * 0.28)) / TAUX
    freq = 45 + 110 * np.exp(-t * 30)
    return np.sin(2 * np.pi * np.cumsum(freq) / TAUX) * np.exp(-t * 11)


def _bruit(duree, lissage, decroissance, graine):
    n = int(TAUX * duree)
    b = np.random.default_rng(graine).standard_normal(n)
    if lissage > 1:
        b = b - np.convolve(b, np.ones(lissage) / lissage, mode="same")  # garde les aigus
    return b * np.exp(-np.arange(n) / TAUX * decroissance)


def _basse(freq, duree):
    t = np.arange(int(TAUX * duree)) / TAUX
    onde = sum(np.sin(2 * np.pi * freq * k * t) / k for k in (1, 2, 3, 4))
    return onde * np.exp(-t * 7) * 0.5


def musique_rythmee(duree: float, bpm: int = 128, volume: float = 0.32) -> np.ndarray:
    """Boucle énergique synthétisée (libre de droits par construction) : grosse caisse sur chaque temps,
    claps sur les temps 2 et 4, charleston à contretemps, basse en croches sur do - sol - la - fa."""
    piste = np.zeros(int(TAUX * duree) + TAUX)
    temps = 60 / bpm
    kick, clap = _grosse_caisse() * 0.9, _bruit(0.18, 6, 18, 3) * 0.35
    charley = _bruit(0.05, 3, 70, 5) * 0.18
    accords = [65.41, 98.00, 110.00, 87.31]  # do, sol, la, fa (graves)

    def poser(son, t):
        i = int(t * TAUX)
        if i < len(piste):
            piste[i:i + len(son)] += son[: len(piste) - i]

    n_temps = int(duree / temps) + 1
    for k in range(n_temps):
        t = k * temps
        poser(kick, t)
        if k % 2 == 1:
            poser(clap, t)
        poser(charley, t + temps / 2)
        racine = accords[(k // 4) % 4]
        poser(_basse(racine, temps / 2 * 0.95), t)
        poser(_basse(racine * (2 if k % 2 else 1.5), temps / 2 * 0.95), t + temps / 2)
    piste = piste[: int(TAUX * duree)]
    fondu = int(TAUX * min(0.6, duree / 4))
    piste[-fondu:] *= np.linspace(1, 0, fondu)
    return np.tanh(piste * 1.2) * volume


def charger_musique(chemin: str, duree: float, volume: float = 0.35) -> np.ndarray | None:
    """Charge une vraie musique libre de droits (mp3, wav…) si elle est fournie."""
    import subprocess
    if not chemin or not Path(chemin).exists():
        return None
    brut = subprocess.run(["ffmpeg", "-v", "error", "-i", str(chemin), "-t", f"{duree:.2f}", "-ac", "1",
                           "-ar", str(TAUX), "-f", "s16le", "-"], capture_output=True, check=True).stdout
    piste = np.frombuffer(brut, dtype="<i2").astype(float) / 32768
    fondu = int(TAUX * 0.6)
    if len(piste) > fondu:
        piste[-fondu:] *= np.linspace(1, 0, fondu)
    return piste * volume


def charger_segment(chemin: str, debut: float, fin: float, tempo: float = 1.0, gain: float = 0.95) -> np.ndarray:
    """Extrait un passage d'un fichier audio (voix off), avec accélération éventuelle sans changer la hauteur."""
    import subprocess
    filtre = f"atempo={tempo}" if abs(tempo - 1) > 1e-3 else "anull"
    brut = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{debut:.3f}", "-to", f"{fin:.3f}", "-i", str(chemin),
                           "-af", filtre, "-ac", "1", "-ar", str(TAUX), "-f", "s16le", "-"],
                          capture_output=True, check=True).stdout
    son = np.frombuffer(brut, dtype="<i2").astype(float) / 32768 * gain
    fondu = min(len(son) // 4, int(TAUX * 0.03))  # raccords adoucis : pas de coupure sèche
    if fondu > 0:
        son[:fondu] *= np.linspace(0, 1, fondu)
        son[-fondu:] *= np.linspace(1, 0, fondu)
    return son


def ecrire_piste(evenements: list[tuple[float, object]], duree: float, chemin: Path) -> None:
    """evenements : (instant, nom d'un son de SONS ou tableau numpy déjà synthétisé)."""
    piste = np.zeros(int(TAUX * duree) + TAUX)
    for t, nom in evenements:
        s = SONS[nom] if isinstance(nom, str) else nom
        i = int(t * TAUX)
        piste[i:i + len(s)] += s[: len(piste) - i]
    # limiteur doux : quasi linéaire pour les sons normaux, arrondit les pics (voix + musique + effets)
    piste = np.tanh(piste * 1.15) * 0.9
    with wave.open(str(chemin), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(TAUX)
        w.writeframes((piste * 32767).astype("<i2").tobytes())

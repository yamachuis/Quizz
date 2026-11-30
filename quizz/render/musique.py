"""Musiques synthétisées par le programme (donc libres de droits), 4 styles au choix :

  pop       — pop énergique 128 BPM : grosse caisse, claps, arpège brillant, basse rebondissante ;
  electro   — électro / house 124 BPM : accords « pompés », basse à contretemps, charleston en doubles croches ;
  trap      — trap / hip-hop 140 BPM : basse 808, charleston en rafales, mélodie de cloches ;
  chiptune  — style jeu vidéo 8-bit 150 BPM : mélodie en signaux carrés, basse triangle.
"""
from __future__ import annotations

import numpy as np
from scipy.signal import butter, lfilter

TAUX = 44100
STYLES_MUSIQUE = ("pop", "electro", "trap", "chiptune")


def hz(midi: float) -> float:
    return 440.0 * 2 ** ((midi - 69) / 12)


def _t(duree: float) -> np.ndarray:
    return np.arange(int(TAUX * duree)) / TAUX


def onde(forme: str, f: float, duree: float) -> np.ndarray:
    t = _t(duree)
    phase = t * f
    if forme == "sinus":
        return np.sin(2 * np.pi * phase)
    if forme == "carre":
        return np.sign(np.sin(2 * np.pi * phase)) * 0.6
    if forme == "triangle":
        return 2 * np.abs(2 * (phase - np.floor(phase + 0.5))) - 1
    scie = 2 * (phase - np.floor(phase + 0.5))
    return scie * 0.6


def enveloppe(n: int, attaque: float, decroissance: float, maintien: float = 0.0) -> np.ndarray:
    t = np.arange(n) / TAUX
    env = maintien + (1 - maintien) * np.exp(-t * decroissance)
    na = max(1, int(attaque * TAUX))
    env[:na] *= np.linspace(0, 1, na)
    fin = min(n, int(0.01 * TAUX))
    env[-fin:] *= np.linspace(1, 0, fin)
    return env


def passe_bas(x: np.ndarray, fc: float) -> np.ndarray:
    b, a = butter(2, min(fc, TAUX / 2 - 100) / (TAUX / 2))
    return lfilter(b, a, x)


def passe_haut(x: np.ndarray, fc: float) -> np.ndarray:
    b, a = butter(2, fc / (TAUX / 2), btype="high")
    return lfilter(b, a, x)


# --- instruments -----------------------------------------------------------
def kick(force: float = 1.0) -> np.ndarray:
    t = _t(0.35)
    f = 48 + 120 * np.exp(-t * 28)
    return np.sin(2 * np.pi * np.cumsum(f) / TAUX) * np.exp(-t * 9) * force


def clap() -> np.ndarray:
    b = np.random.default_rng(1).standard_normal(int(TAUX * 0.22))
    b = passe_haut(passe_bas(b, 6000), 900)
    env = np.exp(-np.arange(len(b)) / TAUX * 22)
    for k in (0.0, 0.012, 0.024):  # trois impacts rapprochés = clap
        i = int(k * TAUX)
        env[i:i + 120] += 0.6
    return b * env * 0.45


def charleston(ouvert: bool = False) -> np.ndarray:
    b = np.random.default_rng(2).standard_normal(int(TAUX * (0.22 if ouvert else 0.05)))
    return passe_haut(b, 7000) * np.exp(-np.arange(len(b)) / TAUX * (12 if ouvert else 80)) * 0.22


def pluck(midi: float, duree: float, forme: str = "carre", clarte: float = 3500) -> np.ndarray:
    s = onde(forme, hz(midi), duree) + onde(forme, hz(midi) * 1.004, duree) * 0.5
    return passe_bas(s, clarte) * enveloppe(len(s), 0.003, 9)


def basse(midi: float, duree: float, forme: str = "scie") -> np.ndarray:
    s = onde(forme, hz(midi), duree) + onde("sinus", hz(midi), duree)
    return passe_bas(s, 900) * enveloppe(len(s), 0.004, 5, 0.35)


def accord(notes, duree: float, forme: str = "scie") -> np.ndarray:
    s = sum(onde(forme, hz(m) * d, duree) for m in notes for d in (0.997, 1.003))
    return passe_bas(s, 2600) * enveloppe(len(s), 0.01, 3, 0.4) / (len(notes) * 1.6)


def basse_808(midi: float, duree: float) -> np.ndarray:
    t = _t(duree)
    f = hz(midi) * (1 + 0.6 * np.exp(-t * 25))
    s = np.tanh(np.sin(2 * np.pi * np.cumsum(f) / TAUX) * 2.2)
    return s * enveloppe(len(s), 0.002, 1.6, 0.0) * 0.8


def cloche(midi: float, duree: float) -> np.ndarray:
    f = hz(midi)
    s = onde("sinus", f, duree) + 0.5 * onde("sinus", f * 2.76, duree) + 0.25 * onde("sinus", f * 5.4, duree)
    return s * enveloppe(len(s), 0.002, 4) * 0.5


# --- composition -------------------------------------------------------------
class Piste:
    def __init__(self, duree: float, bpm: float):
        self.n = int(TAUX * duree)
        self.a = np.zeros(self.n + TAUX * 2)
        self.temps = 60.0 / bpm

    def poser(self, son: np.ndarray, temps: float, gain: float = 1.0) -> None:
        i = int(temps * self.temps * TAUX)
        if i < self.n:
            fin = min(len(self.a), i + len(son))
            self.a[i:fin] += son[: fin - i] * gain

    def pompe(self, profondeur: float = 0.6) -> np.ndarray:
        """Effet « sidechain » : le volume plonge à chaque temps."""
        t = np.arange(len(self.a)) / TAUX
        return 1 - profondeur * np.exp(-(t % self.temps) / 0.11)


def musique(style: str, duree: float, volume: float = 0.32) -> np.ndarray:
    style = style if style in STYLES_MUSIQUE else "pop"
    bpm = {"pop": 128, "electro": 124, "trap": 140, "chiptune": 150}[style]
    p = Piste(duree, bpm)
    nb_temps = int(duree / p.temps) + 2
    nappes = Piste(duree, bpm)

    if style == "pop":
        grille = [(60, 64, 67), (59, 62, 67), (57, 60, 64), (57, 60, 65)]  # do - sol - lam - fa
        basses = [36, 43, 45, 41]
        for k in range(nb_temps):
            m = (k // 4) % 4
            p.poser(kick(), k)
            if k % 2:
                p.poser(clap(), k)
            p.poser(charleston(ouvert=True), k + 0.5, 0.8)
            p.poser(basse(basses[m], p.temps * 0.45), k + 0.5, 0.7)
            for s in range(4):  # arpège en doubles croches, une octave au-dessus
                note = grille[m][(k * 4 + s) % 3] + 12 + (12 if s == 3 else 0)
                p.poser(pluck(note, p.temps * 0.3), k + s / 4, 0.32)
            if k % 4 == 0:
                nappes.poser(accord(grille[m], p.temps * 4), k, 0.55)
    elif style == "electro":
        grille = [(57, 60, 64), (53, 57, 60), (55, 60, 64), (55, 59, 62)]  # lam - fa - do - sol
        basses = [45, 41, 48, 43]
        for k in range(nb_temps):
            m = (k // 4) % 4
            p.poser(kick(1.1), k)
            if k % 2:
                p.poser(clap(), k, 0.9)
            for s in range(4):
                p.poser(charleston(ouvert=(s == 2)), k + s / 4, 0.9 if s == 2 else 0.55)
            p.poser(basse(basses[m], p.temps * 0.4), k + 0.5, 0.85)
            nappes.poser(accord([n + 12 for n in grille[m]], p.temps * 0.45, "scie"), k + 0.5, 0.9)
    elif style == "trap":
        melodie = [72, 75, 77, 79, 77, 75, 72, 70]  # do mineur pentatonique
        basses = [36, 36, 39, 34]
        for k in range(nb_temps):
            m = (k // 4) % 4
            mesure_pos = k % 4
            if mesure_pos == 0:
                p.poser(basse_808(basses[m], p.temps * 2.5), k, 0.9)
                p.poser(kick(), k)
            if mesure_pos == 2:
                p.poser(clap(), k, 1.1)
            if mesure_pos == 1:
                p.poser(kick(0.8), k + 0.75)
            rafale = 8 if mesure_pos == 3 and (k // 4) % 2 else 2
            for s in range(rafale):
                p.poser(charleston(), k + s / rafale, 0.7)
            p.poser(cloche(melodie[k % 8], p.temps * 0.9), k, 0.35)
    else:  # chiptune
        melodie = [72, 76, 79, 76, 74, 77, 81, 77, 72, 76, 79, 84, 83, 79, 76, 74]
        basses = [48, 43, 45, 41]
        for k in range(nb_temps):
            m = (k // 4) % 4
            p.poser(kick(0.8), k)
            if k % 2:
                bruit = np.random.default_rng(3).standard_normal(int(TAUX * 0.08))
                p.poser(bruit * np.exp(-np.arange(len(bruit)) / TAUX * 40) * 0.25, k)
            for s in range(2):
                p.poser(pluck(melodie[(k * 2 + s) % 16], p.temps * 0.45, "carre", 6000), k + s / 2, 0.35)
            p.poser(onde("triangle", hz(basses[m]), p.temps * 0.9) * enveloppe(int(TAUX * p.temps * 0.9), 0.003, 3, 0.5),
                    k, 0.5)

    mix = p.a + nappes.a * nappes.pompe(0.65 if style == "electro" else 0.45)
    mix = mix[: p.n]
    fondu = int(TAUX * min(0.6, duree / 4))
    mix[-fondu:] *= np.linspace(1, 0, fondu)
    mix = np.tanh(mix / (np.max(np.abs(mix)) + 1e-9) * 1.4)
    return mix / (np.max(np.abs(mix)) + 1e-9) * volume

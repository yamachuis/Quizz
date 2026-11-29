"""Assemblage : écrans fixes + durées -> ffmpeg (concat) + bande son."""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from ..models import Episode
from . import anim, slides
from .audio import ecrire_piste


class Montage:
    def __init__(self, dossier: Path):
        self.dossier = dossier
        self.plans: list[tuple[Path, float]] = []
        self.sons: list[tuple[float, str]] = []
        self.t = 0.0
        dossier.mkdir(parents=True, exist_ok=True)

    def plan(self, img, duree: float, son: str | None = None) -> None:
        chemin = self.dossier / f"{len(self.plans):05d}.png"
        img.save(chemin, compress_level=1)
        if son:
            self.sons.append((self.t, son))
        self.plans.append((chemin, duree))
        self.t += duree

    def sequence(self, images, fps: int, sons) -> None:
        """Ajoute une animation image par image et ses sons (instants relatifs)."""
        for t, nom in sons:
            self.sons.append((self.t + t, nom))
        for img in images:
            self.plan(img, 1 / fps)

    def exporter(self, sortie: Path) -> Path:
        liste = self.dossier / "plans.txt"
        lignes = [f"file '{p.resolve()}'\nduration {d}" for p, d in self.plans]
        lignes.append(f"file '{self.plans[-1][0].resolve()}'")  # exigence du démultiplexeur concat
        liste.write_text("\n".join(lignes) + "\n")
        wav = self.dossier / "son.wav"
        ecrire_piste(self.sons, self.t, wav)
        subprocess.run([
            "ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(liste),
            "-i", str(wav), "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast",
            "-tune", "stillimage", "-crf", "20", "-c:a", "aac", "-b:a", "128k",
            "-t", f"{self.t:.2f}", "-movflags", "+faststart", str(sortie)], check=True)
        return sortie


def identite(cfg: dict) -> dict:
    return {"nom": cfg["chaine"]["nom"], "slogan": cfg["chaine"].get("slogan", ""), "clair": cfg["identite"]["orange_clair"],
            "fonce": cfg["identite"]["orange_fonce"], "libelles": cfg["video"]["libelles_niveaux"]}


def _questions(mt: Montage, l, h, ident, questions, cfg_q, numero0, total, pied=None):
    duree = cfg_q["compte_a_rebours_s"]
    for k, q in enumerate(questions):
        num, niv = numero0 + k, q.get("niveau")
        mt.plan(slides.ecran_question(l, h, ident, q, num, total, niv, None, duree, False, pied),
                cfg_q["lecture_s"])
        for restant in range(duree, 0, -1):
            mt.plan(slides.ecran_question(l, h, ident, q, num, total, niv, restant, duree, False, pied),
                    1, son="tic_fort" if restant <= 3 else "tic")
        mt.plan(slides.ecran_question(l, h, ident, q, num, total, niv, 0, duree, True, pied),
                cfg_q["revelation_s"], son="gong")


def rendre_video(ep: Episode, cfg: dict, dossier: Path) -> Path:
    v = cfg["video"]
    l, h = v["largeur"], v["hauteur"]
    ident = identite(cfg)
    cat = cfg["categories"][ep.categorie]
    mt = Montage(dossier / "plans_video")
    total = sum(len(m["questions"]) for m in ep.script["manches"])
    if v.get("anim_logo_s"):
        images, sons = anim.ouverture(l, h, ident, v["anim_logo_s"], 30)
        mt.sequence(images, 30, sons)
    mt.plan(slides.ecran_titre(l, h, ident, ep.titre, f"{total} questions · 3 niveaux · Compte tes points !",
                               cat["libelle"].upper(), cat["badge"], "gauche"), v["intro_s"], son="whoosh")
    if v.get("abonnement_s"):
        images, sons = anim.abonnement(l, h, ident, v["abonnement_s"], 15)
        mt.sequence(images, 15, sons)
    n = 1
    for manche in ep.script["manches"]:
        mt.plan(slides.ecran_titre(l, h, ident, f"NIVEAU {manche['niveau']}",
                                   f"{manche['libelle']} — {len(manche['questions'])} questions",
                                   cote_mascotte="droite"),
                v["transition_s"], son="intro")
        _questions(mt, l, h, ident, manche["questions"], v, n, total)
        n += len(manche["questions"])
    mt.plan(slides.ecran_titre(l, h, ident, "Combien de bonnes réponses ?",
                               "Écris ton score en commentaire et abonne-toi pour le quiz de demain !",
                               cote_mascotte="gauche"),
            v["outro_s"], son="gong")
    sortie = mt.exporter(dossier / "video.mp4")
    shutil.rmtree(mt.dossier)
    return sortie


def rendre_short(ep: Episode, cfg: dict, dossier: Path) -> Path:
    s = cfg["short"]
    l, h = s["largeur"], s["hauteur"]
    mt = Montage(dossier / "plans_short")
    _questions(mt, l, h, identite(cfg), ep.script["short"], s, 1, len(ep.script["short"]),
               pied="Le quiz complet est sur la chaîne !")
    sortie = mt.exporter(dossier / "short.mp4")
    shutil.rmtree(mt.dossier)
    return sortie


def rendre_episode(ep: Episode, cfg: dict, dossier: Path) -> dict[str, Path]:
    dossier.mkdir(parents=True, exist_ok=True)
    mini = dossier / "miniature.png"
    vedette = ep.script["short"][0]
    emojis = [q["emoji"] for q in ep.script["short"] if q.get("emoji")]
    slides.miniature(identite(cfg), cfg["categories"][ep.categorie]["miniature"], vedette, emojis).save(mini)
    return {"video": rendre_video(ep, cfg, dossier), "short": rendre_short(ep, cfg, dossier), "miniature": mini}

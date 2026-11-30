"""Assemblage : écrans fixes + durées -> ffmpeg (concat) + bande son."""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from ..models import Episode
from . import anim, slides
from .audio import charger_musique, ecrire_piste, musique_rythmee


class Montage:
    def __init__(self, dossier: Path):
        self.dossier = dossier
        self.plans: list[tuple[Path, float]] = []
        self.sons: list[tuple[float, str]] = []
        self.t = 0.0
        self._fps = 30
        dossier.mkdir(parents=True, exist_ok=True)

    def plan(self, img, duree: float, son: str | None = None) -> None:
        chemin = self.dossier / f"{len(self.plans):05d}.png"
        img.save(chemin, compress_level=1)
        if son:
            self.sons.append((self.t, son))
        self.plans.append((chemin, duree))
        self.t += duree

    def sequence(self, images, sons, fps: int | None = None) -> None:
        """Ajoute une animation image par image et ses sons (instants relatifs).
        La cadence se déduit de la durée voulue : len(images) / fps."""
        fps = fps or self._fps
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


def rendre_video(ep: Episode, cfg: dict, dossier: Path, options: dict | None = None) -> Path:
    """Vidéo longue 16:9. options (quiz personnalisés) : ouverture, abonnement, sous_titre,
    conclusion_titre, conclusion_texte, compte_a_rebours_s."""
    o = options or {}
    v = dict(cfg["video"])
    if o.get("compte_a_rebours_s"):
        v["compte_a_rebours_s"] = int(o["compte_a_rebours_s"])
    l, h = v["largeur"], v["hauteur"]
    ident = identite(cfg)
    cat = cfg["categories"].get(ep.categorie, {"libelle": "", "badge": None})
    mt = Montage(dossier / "plans_video")
    total = sum(len(m["questions"]) for m in ep.script["manches"])
    debut = mt.t
    if o.get("ouverture", True) and v.get("anim_logo_s"):
        mt.sequence(*anim.ouverture(l, h, ident, v["anim_logo_s"], 30))
    if o.get("teaser", True) and v.get("teaser_s"):
        mt.sequence(*anim.teaser(l, h, ident, ep.script, v["teaser_s"], 30))
    sous_titre = o.get("sous_titre") or f"{total} questions · 3 niveaux · Compte tes points !"
    mt.sequence(*anim.titre_anime(l, h, ident, ep.titre, sous_titre, cat["libelle"].upper() or None,
                                  cat["badge"], v["intro_s"], 30))
    if o.get("abonnement", True) and v.get("abonnement_s"):
        mt.sequence(*anim.abonnement(l, h, ident, v["abonnement_s"], 15), fps=15)
    if o.get("compte", True) and v.get("compte_s"):
        mt.sequence(*anim.compte_a_rebours(l, h, ident, v["compte_s"], 30))
    musique = charger_musique(v.get("musique_intro", ""), mt.t - debut)
    mt.sons.append((debut, musique if musique is not None else musique_rythmee(mt.t - debut)))
    n = 1
    for manche in ep.script["manches"]:
        if len(ep.script["manches"]) > 1:
            mt.plan(slides.ecran_titre(l, h, ident, f"NIVEAU {manche['niveau']}",
                                       f"{manche['libelle']} — {len(manche['questions'])} questions",
                                       cote_mascotte="droite"),
                    v["transition_s"], son="intro")
        _questions(mt, l, h, ident, manche["questions"], v, n, total)
        n += len(manche["questions"])
    mt.plan(slides.ecran_titre(l, h, ident, o.get("conclusion_titre", "Combien de bonnes réponses ?"),
                               o.get("conclusion_texte",
                                     "Écris ton score en commentaire et abonne-toi pour le prochain quiz !"),
                               cote_mascotte="gauche"),
            v["outro_s"], son="gong")
    sortie = mt.exporter(dossier / "video.mp4")
    shutil.rmtree(mt.dossier)
    return sortie


def rendre_short(ep: Episode, cfg: dict, dossier: Path, k: int = 0) -> Path:
    """Short 9:16 numéro k : accroche, 5 questions, fin avec invitation à s'abonner (> 1 min)."""
    s = cfg["short"]
    l, h = s["largeur"], s["hauteur"]
    ident = identite(cfg)
    questions = ep.script["shorts"][k]
    mt = Montage(dossier / f"plans_short_{k + 1}")
    mt.sequence(*anim.accroche_short(l, h, ident, len(questions), s["accroche_s"], 30))
    mt.sons.append((0.0, musique_rythmee(s["accroche_s"], volume=0.28)))
    _questions(mt, l, h, ident, questions, s, 1, len(questions), pied="Le quiz complet est sur la chaîne !")
    mt.plan(slides.ecran_titre_vertical(l, h, ident, f"Combien sur {len(questions)} ?",
                                        f"Abonne-toi à {ident['nom']} pour un quiz chaque jour !"),
            s["fin_s"], son="gong")
    sortie = mt.exporter(dossier / f"short_{k + 1}.mp4")
    shutil.rmtree(mt.dossier)
    return sortie


def rendre_episode(ep: Episode, cfg: dict, dossier: Path) -> dict:
    dossier.mkdir(parents=True, exist_ok=True)
    mini = dossier / "miniature.png"
    vedette = ep.script["shorts"][0][0] if ep.script.get("shorts") else ep.script["manches"][0]["questions"][0]
    emojis = [q["emoji"] for q in ep.script["manches"][0]["questions"] if q.get("emoji")][:3]
    slides.miniature(identite(cfg), cfg["categories"][ep.categorie]["miniature"], vedette, emojis).save(mini)
    shorts = [rendre_short(ep, cfg, dossier, k) for k in range(len(ep.script.get("shorts", [])))]
    return {"video": rendre_video(ep, cfg, dossier), "shorts": shorts, "miniature": mini}

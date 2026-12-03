"""Assemblage : écrans fixes + durées -> ffmpeg (concat) + bande son."""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from ..models import Episode
from . import anim, slides
from .audio import charger_musique, ecrire_piste
from .musique import musique
from .fond_anime import boucle

CACHE_FONDS = Path(__file__).resolve().parents[2] / "out" / "cache" / "fonds"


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

    def exporter(self, sortie: Path, fond: Path | None = None) -> Path:
        liste = self.dossier / "plans.txt"
        lignes = [f"file '{p.resolve()}'\nduration {d}" for p, d in self.plans]
        lignes.append(f"file '{self.plans[-1][0].resolve()}'")  # exigence du démultiplexeur concat
        liste.write_text("\n".join(lignes) + "\n")
        wav = self.dossier / "son.wav"
        ecrire_piste(self.sons, self.t, wav)
        sortie_video = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-c:a", "aac", "-b:a", "128k",
                        "-t", f"{self.t:.2f}", "-movflags", "+faststart", str(sortie)]
        if fond:  # écrans transparents superposés au fond animé en boucle
            cmd = ["ffmpeg", "-y", "-loglevel", "error", "-stream_loop", "-1", "-i", str(fond),
                   "-f", "concat", "-safe", "0", "-i", str(liste), "-i", str(wav), "-filter_complex",
                   "[0:v]fps=30[bg];[1:v]fps=30,format=rgba[fg];[bg][fg]overlay=0:0:format=auto,format=yuv420p[v]",
                   "-map", "[v]", "-map", "2:a"] + sortie_video
        else:
            cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(liste),
                   "-i", str(wav), "-vf", "fps=30,format=yuv420p"] + sortie_video
        subprocess.run(cmd, check=True)
        return sortie


def identite(cfg: dict, categorie: str | None = None) -> dict:
    """Identité visuelle d'une vidéo : couleurs de la catégorie (sinon orange de la marque), fond animé ou non."""
    slides.UTILISER_MASCOTTE = cfg["identite"].get("mascotte", True)
    couleurs = cfg["categories"].get(categorie or "", {}).get("fond") or \
        [cfg["identite"]["orange_clair"], cfg["identite"]["orange_fonce"]]
    return {"nom": cfg["chaine"]["nom"], "slogan": cfg["chaine"].get("slogan", ""), "clair": couleurs[0],
            "fonce": couleurs[1], "libelles": cfg["video"]["libelles_niveaux"],
            "transparent": bool(cfg["identite"].get("fond_anime", False))}


def illustrations(script: dict, nb: int = 8) -> list[str]:
    """Émojis qui illustrent l'épisode (montrés pendant l'intro), un par question, sans doublon."""
    vus = []
    for m in script.get("manches", []):
        for q in m["questions"]:
            car = q["elements"][0] if q.get("type") == "rebus" else q.get("emoji")
            if car and car not in vus and not slides.est_texte(car):
                vus.append(car)
    # on alterne les niveaux pour donner un aperçu de tout le quiz
    return vus[::max(1, len(vus) // nb)][:nb]


def style_musique(cfg: dict, categorie: str | None, options: dict | None = None) -> str:
    """Musique de la vidéo : celle demandée (quiz personnalisé), sinon celle de la catégorie, sinon celle par défaut."""
    o = options or {}
    return (o.get("musique") or cfg["categories"].get(categorie or "", {}).get("musique")
            or cfg["video"].get("style_musique", "electro"))


def fond_de(ident: dict, l: int, h: int) -> Path | None:
    return boucle(l, h, ident["clair"], ident["fonce"], CACHE_FONDS) if ident.get("transparent") else None


def _questions(mt: Montage, l, h, ident, questions, cfg_q, numero0, total, pied=None, voix=None, annonce=None):
    """voix : liste facultative de (audio de la question, audio de la réponse), une paire par question.
    annonce : audio facultatif dit avant la première question (« On passe au niveau moyen ! »)."""
    duree = cfg_q["compte_a_rebours_s"]
    for k, q in enumerate(questions):
        num, niv = numero0 + k, q.get("niveau")
        decalage = 0.15
        if k == 0 and annonce is not None:
            mt.sons.append((mt.t + 0.1, annonce))
            mt.sons.append((mt.t + 0.05, "whoosh"))
            decalage = 0.1 + len(annonce) / 44100 + 0.15
        if voix and k < len(voix) and voix[k][0] is not None:
            mt.sons.append((mt.t + decalage, voix[k][0]))
            mt.sons.append((mt.t + cfg_q["lecture_s"] + duree + 0.1, voix[k][1]))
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
    ident = identite(cfg, ep.categorie)
    cat = cfg["categories"].get(ep.categorie, {"libelle": "", "badge": None})
    mt = Montage(dossier / "plans_video")
    total = sum(len(m["questions"]) for m in ep.script["manches"])
    debut = mt.t
    if o.get("style") == "perso":  # quiz personnalisés : logo, titre animé, compte à rebours
        mt.sequence(*anim.ouverture(l, h, ident, 2.5, 30))
        sous_titre = o.get("sous_titre") or f"{total} questions · Compte tes points !"
        mt.sequence(*anim.titre_anime(l, h, ident, ep.titre, sous_titre, None, None, 2.5, 30))
        mt.sequence(*anim.compte_a_rebours(l, h, ident, 2.4, 30))
    else:  # chaîne : intro courte de 5 s
        accroche = o.get("accroche") or cat.get("accroche") or f"Prêt pour le quiz {cat['libelle']} ?"
        voix = o.get("voix") or {}
        if voix.get("intro"):  # intro calée sur les trois phrases de la voix off
            a, b, c = voix["intro"]
            tB = len(a) / 44100 + 0.08  # phrases enchaînées sans blanc
            tC = tB + len(b) / 44100 + 0.08
            tGo = tC + voix.get("on_y_va", len(c) / 44100 * 0.75)
            duree_intro = tC + len(c) / 44100 + 0.45
            for t_voix, morceau in ((0.05, a), (tB, b), (tC, c)):
                mt.sons.append((mt.t + t_voix, morceau))
            mt.sequence(*anim.intro_courte(l, h, ident, accroche, duree_intro, 30, (tB, tC, tGo),
                                           illustrations(ep.script)))
        else:
            mt.sequence(*anim.intro_courte(l, h, ident, accroche, v.get("intro_s", 5), 30,
                                           illustrations=illustrations(ep.script)))
    musique_fichier = charger_musique(v.get("musique_intro", ""), mt.t - debut)
    volume_intro = 0.16 if (o.get("voix") or {}).get("intro") else 0.32  # musique plus douce sous la voix
    mt.sons.append((debut, musique_fichier if musique_fichier is not None
                    else musique(style_musique(cfg, ep.categorie, o), mt.t - debut, volume_intro)))
    debut_questions = mt.t
    n = 1
    for manche in ep.script["manches"]:
        if len(ep.script["manches"]) > 1 and v.get("pages_niveaux", True):
            mt.plan(slides.ecran_titre(l, h, ident, f"NIVEAU {manche['niveau']}",
                                       f"{manche['libelle']} — {len(manche['questions'])} questions",
                                       cote_mascotte="droite"),
                    v["transition_s"], son="intro")
        voix_q = (o.get("voix") or {}).get("questions")
        annonces = (o.get("voix") or {}).get("niveaux") or []
        k_manche = ep.script["manches"].index(manche)
        _questions(mt, l, h, ident, manche["questions"], v, n, total,
                   voix=voix_q[n - 1:n - 1 + len(manche["questions"])] if voix_q else None,
                   annonce=annonces[k_manche] if k_manche < len(annonces) else None)
        n += len(manche["questions"])
    volume_q = v.get("volume_musique_questions", 0)
    if volume_q > 0 and mt.t > debut_questions:  # musique de fond légère sous les questions
        mt.sons.append((debut_questions, musique(style_musique(cfg, ep.categorie, o), mt.t - debut_questions, volume_q)))
    pour_enfants = bool(cat.get("public_enfants"))
    if o.get("style") != "perso" and pour_enfants:  # « conçu pour les enfants » : pas d'écran de fin cliquable
        if (o.get("voix") or {}).get("fin_enfants") is not None:
            mt.sons.append((mt.t + 0.4, o["voix"]["fin_enfants"]))
        mt.plan(slides.ecran_fin_enfants(l, h, ident), 6, son="gong")
    elif o.get("style") != "perso":  # chaîne : écran de fin YouTube (2 carrés pour les prochaines vidéos)
        if (o.get("voix") or {}).get("fin") is not None:
            mt.sons.append((mt.t + 0.4, o["voix"]["fin"]))
        mt.plan(slides.ecran_fin(l, h, ident), v["outro_s"], son="gong")
    else:  # quiz personnalisé : message de fin du client
        mt.plan(slides.ecran_titre(l, h, ident, o.get("conclusion_titre", "Bravo à tous !"),
                                   o.get("conclusion_texte", ""), cote_mascotte="gauche"),
                v["outro_s"], son="gong")
    sortie = mt.exporter(dossier / "video.mp4", fond_de(ident, l, h))
    shutil.rmtree(mt.dossier)
    return sortie


def rendre_short(ep: Episode, cfg: dict, dossier: Path, k: int = 0) -> Path:
    """Short 9:16 numéro k : accroche, 5 questions, fin avec invitation à s'abonner (> 1 min)."""
    s = cfg["short"]
    l, h = s["largeur"], s["hauteur"]
    ident = identite(cfg, ep.categorie)
    questions = ep.script["shorts"][k]
    mt = Montage(dossier / f"plans_short_{k + 1}")
    mt.sequence(*anim.accroche_short(l, h, ident, len(questions), s["accroche_s"], 30))
    _questions(mt, l, h, ident, questions, s, 1, len(questions), pied="Le quiz complet est sur la chaîne !")
    mt.plan(slides.ecran_titre_vertical(l, h, ident, "Ton prochain défi t'attend sur la chaîne !",
                                        f"Abonne-toi à {ident['nom']} !"),
            s["fin_s"], son="gong")
    mt.sons.append((0.0, musique(style_musique(cfg, ep.categorie), mt.t, s.get("volume_musique", 0.16))))
    sortie = mt.exporter(dossier / f"short_{k + 1}.mp4", fond_de(ident, l, h))
    shutil.rmtree(mt.dossier)
    return sortie


def rendre_episode(ep: Episode, cfg: dict, dossier: Path) -> dict:
    dossier.mkdir(parents=True, exist_ok=True)
    mini = dossier / "miniature.png"
    vedette = ep.script["shorts"][0][0] if ep.script.get("shorts") else ep.script["manches"][0]["questions"][0]
    emojis = [q["emoji"] for q in ep.script["manches"][0]["questions"] if q.get("emoji")][:3]
    ident_mini = dict(identite(cfg, ep.categorie), transparent=False)
    total = sum(len(m["questions"]) for m in ep.script["manches"])
    slides.miniature(ident_mini, cfg["categories"][ep.categorie]["miniature"], vedette, emojis, total).save(mini)
    shorts = [rendre_short(ep, cfg, dossier, k) for k in range(len(ep.script.get("shorts", [])))]
    return {"video": rendre_video(ep, cfg, dossier), "shorts": shorts, "miniature": mini}

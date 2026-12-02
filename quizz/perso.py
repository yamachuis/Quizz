"""Quiz vidéo personnalisés (offre payante) : anniversaire, mariage, fête, école, entreprise.

Le client fournit ses questions dans un fichier YAML (voir exemples/commande_exemple.yaml),
avec des photos s'il le souhaite. La vidéo garde l'habillage Cool Quiz (publicité gratuite à chaque
diffusion) mais sans l'écran d'abonnement.
"""
from __future__ import annotations

import re
import unicodedata
from pathlib import Path

import yaml

from . import qualite
from .models import Episode
from .render.video import rendre_video

MIN_QUESTIONS, MAX_QUESTIONS = 5, 40


def slug(texte: str) -> str:
    t = unicodedata.normalize("NFKD", texte).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")[:60] or "quiz"


def charger_commande(chemin: Path) -> tuple[dict, list[str]]:
    """Lit et vérifie une commande. Renvoie (commande, problèmes)."""
    chemin = Path(chemin)
    cmd = yaml.safe_load(chemin.read_text(encoding="utf-8"))
    pb = []
    if not cmd.get("titre"):
        pb.append("titre manquant")
    qs = cmd.get("questions") or []
    if not MIN_QUESTIONS <= len(qs) <= MAX_QUESTIONS:
        pb.append(f"{len(qs)} questions : il en faut entre {MIN_QUESTIONS} et {MAX_QUESTIONS}")
    for i, q in enumerate(qs, 1):
        choix = [str(c) for c in q.get("choix", [])]
        if not 2 <= len(choix) <= 4:
            pb.append(f"question {i} : 2 à 4 choix attendus")
        if str(q.get("reponse")) not in choix:
            pb.append(f"question {i} : la réponse « {q.get('reponse')} » n'est pas dans les choix")
        if len(str(q.get("question", ""))) > qualite.MAX_QUESTION:
            pb.append(f"question {i} : trop longue ({len(str(q.get('question', '')))} caractères)")
        for c in choix:
            if len(c) > qualite.MAX_CHOIX:
                pb.append(f"question {i} : choix trop long « {c} »")
        if q.get("image") and not (chemin.parent / q["image"]).exists():
            pb.append(f"question {i} : photo introuvable « {q['image']} »")
    return cmd, pb


def construire_episode(cmd: dict, dossier_commande: Path) -> Episode:
    questions = []
    for i, q in enumerate(cmd["questions"], 1):
        choix = [str(c) for c in q["choix"]]
        questions.append({
            "id": f"perso-{i:02d}", "type": "qcm", "question": str(q["question"]), "choix": choix,
            "reponse": choix.index(str(q["reponse"])), "explication": q.get("explication", ""),
            "emoji": q.get("emoji", "❓"), "niveau": None, "verifie": True,
            "image": str((dossier_commande / q["image"]).resolve()) if q.get("image") else None,
        })
    ep = Episode(id=f"perso-{slug(cmd['titre'])}", date="", categorie="perso", titre=cmd["titre"])
    ep.script = {"manches": [{"niveau": None, "libelle": "", "questions": questions}], "shorts": []}
    return ep


def fabriquer(chemin: Path, cfg: dict, sortie: Path) -> tuple[Path, list[str]]:
    cmd, pb = charger_commande(chemin)
    if pb:
        return None, pb
    ep = construire_episode(cmd, Path(chemin).parent)
    contact = cfg["chaine"].get("contact", "")
    options = {
        "style": "perso",
        "musique": cmd.get("musique", "pop"),  # festif par défaut ; au choix : pop, electro, trap, chiptune
        "sous_titre": cmd.get("sous_titre") or f"{len(ep.script['manches'][0]['questions'])} questions · Compte tes points !",
        "compte_a_rebours_s": cmd.get("compte_a_rebours_s", 10),
        "conclusion_titre": cmd.get("conclusion_titre", "Bravo à tous !"),
        "conclusion_texte": cmd.get("conclusion_texte",
                                    f"Quiz réalisé par {cfg['chaine']['nom']}{' — ' + contact if contact else ''}"),
    }
    video = rendre_video(ep, cfg, Path(sortie) / ep.id, options)
    v = cfg["video"]
    duree = float(qualite.sonder(video)["format"]["duration"])
    pb = qualite.controler_media(video, v["largeur"], v["hauteur"], 30, 3600)
    return video, pb + [f"durée : {duree / 60:.1f} min"]

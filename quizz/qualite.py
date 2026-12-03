"""Contrôles qualité automatiques. Une liste vide = tout est conforme."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

MAX_QUESTION = 110   # caractères : au-delà, le texte devient trop petit à l'écran
MAX_CHOIX = 30


CLES_OUVERTURE = ("intro_s",)


def duree_ouverture(cfg_video: dict) -> float:
    return sum(cfg_video.get(k, 0) for k in CLES_OUVERTURE)


def duree_prevue(script: dict, cfg_video: dict) -> float:
    nb = sum(len(m["questions"]) for m in script["manches"])
    par_q = cfg_video["lecture_s"] + cfg_video["compte_a_rebours_s"] + cfg_video["revelation_s"]
    return (duree_ouverture(cfg_video) + len(script["manches"]) * cfg_video["transition_s"]
            + nb * par_q + cfg_video["outro_s"])


def controler_question(q: dict) -> list[str]:
    if q.get("type") == "mot_cache":
        return controler_mot_cache(q)
    if q.get("type") == "rebus":
        return controler_rebus(q)
    pb = []
    qid = q.get("id", "?")
    if len(q["question"]) > MAX_QUESTION:
        pb.append(f"{qid} : question trop longue ({len(q['question'])} car.)")
    if len(q["choix"]) != 4:
        pb.append(f"{qid} : il faut 4 choix")
    if len(set(c.lower() for c in q["choix"])) != len(q["choix"]):
        pb.append(f"{qid} : choix en double")
    if not 0 <= q["reponse"] < len(q["choix"]):
        pb.append(f"{qid} : index de réponse invalide")
    for c in q["choix"]:
        if len(c) > MAX_CHOIX:
            pb.append(f"{qid} : choix trop long « {c} »")
    if not q.get("verifie"):
        pb.append(f"{qid} : réponse non vérifiée")
    return pb


def controler_mot_cache(q: dict) -> list[str]:
    pb, qid, mot = [], q.get("id", "?"), q.get("mot", "")
    if not 3 <= len(mot) <= 12 or " " in mot:
        pb.append(f"{qid} : mot de 3 à 12 lettres sans espace attendu")
    vis = set(q.get("visibles", []))
    if not vis or not vis <= set(range(len(mot))) or len(vis) >= len(mot):
        pb.append(f"{qid} : lettres visibles invalides")
    if not q.get("emoji"):
        pb.append(f"{qid} : illustration émoji manquante")
    if len(q.get("indice", "")) > 40:
        pb.append(f"{qid} : indice trop long")
    if not q.get("verifie"):
        pb.append(f"{qid} : réponse non vérifiée")
    return pb


def controler_rebus(q: dict) -> list[str]:
    pb, qid = [], q.get("id", "?")
    if not 1 <= len(q.get("elements", [])) <= 4:
        pb.append(f"{qid} : 1 à 4 éléments attendus")
    if not q.get("reponse_texte") or len(q["reponse_texte"]) > 30:
        pb.append(f"{qid} : réponse manquante ou trop longue")
    if len(q.get("indice", "")) > 40:
        pb.append(f"{qid} : indice trop long")
    if not q.get("verifie"):
        pb.append(f"{qid} : réponse non vérifiée")
    return pb


PART_MAX_CLASSIQUES = 0.60  # règle de Grow (révisée le 03/12/2026) : un équilibre courantes / rares, au plus 60 % de classiques


def controler_rarete(script: dict, notes_banque: dict | None = None) -> list[str]:
    """Règle de Grow : un équilibre entre questions courantes et rares (rare ne veut pas dire difficile).
    Note de rareté : 1 = classique, 2 = connue, 3 = rare (2 par défaut si la question n'est pas notée)."""
    notes_banque = notes_banque or {}
    notes = [notes_banque.get(q.get("id"), q.get("rarete", 2)) for m in script["manches"] for q in m["questions"]]
    if not notes:
        return []
    part = sum(1 for n in notes if n <= 1) / len(notes)
    if part > PART_MAX_CLASSIQUES:
        return [f"trop de questions classiques ({part:.0%}, maximum {PART_MAX_CLASSIQUES:.0%}) : équilibrer avec des questions moins courantes"]
    return []


def controler_script(script: dict, cfg: dict, deja_utilisees: set[str], notes_banque: dict | None = None) -> list[str]:
    pb = controler_rarete(script, notes_banque)
    attendu = cfg["video"]["questions_par_niveau"]
    if [len(m["questions"]) for m in script["manches"]] != attendu:
        pb.append(f"nombre de questions par manche différent de {attendu}")
    ids = [q["id"] for m in script["manches"] for q in m["questions"]]
    if len(ids) != len(set(ids)):
        pb.append("question répétée dans l'épisode")
    reprises = deja_utilisees.intersection(ids)
    if reprises:
        pb.append(f"{len(reprises)} question(s) déjà publiée(s) : {sorted(reprises)[:5]}")
    for m in script["manches"]:
        for q in m["questions"]:
            pb.extend(controler_question(q))
    d = duree_prevue(script, cfg["video"])
    if not cfg["video"]["duree_min_s"] <= d <= cfg["video"]["duree_max_s"]:
        pb.append(f"durée prévue {d/60:.1f} min hors de la plage 8-12 min")
    # la bonne réponse ne doit pas toujours être au même endroit
    positions = [q["reponse"] for m in script["manches"] for q in m["questions"] if q.get("type", "qcm") == "qcm"]
    if positions and max(positions.count(i) for i in range(4)) > 0.5 * len(positions):
        pb.append("bonne réponse trop souvent à la même position")
    return pb


def sonder(fichier: Path) -> dict:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height",
         "-of", "json", str(fichier)], capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def controler_media(fichier: Path, largeur: int, hauteur: int, dmin: float, dmax: float) -> list[str]:
    if not fichier.exists():
        return [f"{fichier.name} : fichier absent"]
    info = sonder(fichier)
    pb = []
    duree = float(info["format"]["duration"])
    if not dmin <= duree <= dmax:
        pb.append(f"{fichier.name} : durée {duree:.0f} s hors plage [{dmin:.0f}-{dmax:.0f}]")
    video = [s for s in info["streams"] if s["codec_type"] == "video"]
    if not video or (video[0]["width"], video[0]["height"]) != (largeur, hauteur):
        pb.append(f"{fichier.name} : résolution incorrecte")
    if not any(s["codec_type"] == "audio" for s in info["streams"]):
        pb.append(f"{fichier.name} : pas de piste audio")
    return pb

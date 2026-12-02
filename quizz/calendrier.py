"""Calendrier éditorial : jours des vidéos longues, rotation des catégories, shorts quotidiens."""
from __future__ import annotations

from datetime import date, timedelta

JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]


def special(config: dict, jour: date) -> str | None:
    return (config["calendrier"].get("speciaux") or {}).get(jour.isoformat())


def est_jour_video(config: dict, jour: date) -> bool:
    return JOURS[jour.weekday()] in config["calendrier"]["jours_video"] or special(config, jour) is not None


def categorie_du_jour(config: dict, jour: date) -> str | None:
    """Catégorie de la vidéo longue de ce jour, ou None si ce n'est pas un jour de vidéo longue.
    Un épisode spécial (Noël…) remplace la rotation ce jour-là sans la décaler."""
    if special(config, jour):
        return special(config, jour)
    if not est_jour_video(config, jour):
        return None
    cal = config["calendrier"]
    ref = date.fromisoformat(cal["reference"])
    debut, fin = sorted((ref, jour))
    n = sum(1 for i in range((fin - debut).days)
            if est_jour_video(config, debut + timedelta(days=i)) and not special(config, debut + timedelta(days=i)))
    rang = n if jour >= ref else -n
    return cal["rotation"][rang % len(cal["rotation"])]


def prochain_jour_video(config: dict, apres: date) -> date:
    jour = apres + timedelta(days=1)
    while not est_jour_video(config, jour):
        jour += timedelta(days=1)
    return jour


def dates_shorts(config: dict, jour_video: date) -> list[date]:
    """Jours de publication des shorts d'un épisode : de son jour de sortie jusqu'à la vidéo suivante."""
    fin = prochain_jour_video(config, jour_video)
    return [jour_video + timedelta(days=i) for i in range((fin - jour_video).days)]


def dates_a_couvrir(depuis: date, nb_jours: int) -> list[date]:
    return [depuis + timedelta(days=i) for i in range(nb_jours)]


def categories_sources(config: dict, categorie: str) -> list[str] | None:
    """Catégories de la banque où puiser. None = toutes (quiz mixte)."""
    if config["categories"][categorie].get("mixte"):
        return None
    return [categorie]

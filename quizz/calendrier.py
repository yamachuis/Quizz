"""Calendrier éditorial : quelle catégorie pour quelle date."""
from __future__ import annotations

from datetime import date, timedelta

JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]


def categorie_du_jour(config: dict, jour: date) -> str:
    return config["calendrier"][JOURS[jour.weekday()]]


def dates_a_couvrir(depuis: date, nb_jours: int) -> list[date]:
    return [depuis + timedelta(days=i) for i in range(nb_jours)]


def categories_sources(config: dict, categorie: str) -> list[str] | None:
    """Catégories de la banque où puiser. None = toutes (quiz mixte)."""
    if config["categories"][categorie].get("mixte"):
        return None
    return [categorie]

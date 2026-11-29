"""Modèle de données : un épisode = une vidéo principale + sa déclinaison courte."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone

# Circuit de production : chaque épisode avance d'un statut au suivant.
STATUTS = [
    "planifie",       # créé par l'orchestrateur pour une date du calendrier
    "sujet",          # agent 1 : sujet et titre choisis
    "script",         # agent 2 : questions assemblées
    "script_valide",  # contrôle qualité du script réussi
    "produit",        # agent 3 : vidéo, short et miniature rendus
    "pret",           # contrôle qualité des fichiers réussi -> compte dans le stock
    "programme",      # agent 4 : publication programmée
    "publie",         # en ligne (confirmé par l'agent 4)
]
PRETS = {"pret", "programme", "publie"}


@dataclass
class Episode:
    id: str
    date: str               # date de publication, AAAA-MM-JJ
    categorie: str
    statut: str = "planifie"
    titre: str | None = None
    script: dict | None = None
    fichiers: dict = field(default_factory=dict)
    publication: dict | None = None
    journal: list = field(default_factory=list)

    def log(self, agent: str, message: str, niveau: str = "info", **extra) -> None:
        self.journal.append({
            "quand": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "agent": agent, "niveau": niveau, "message": message, **extra,
        })

    def avancer(self, nouveau: str) -> None:
        if STATUTS.index(nouveau) != STATUTS.index(self.statut) + 1:
            raise ValueError(f"{self.id} : passage {self.statut} -> {nouveau} interdit")
        self.statut = nouveau

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "Episode":
        return cls(**d)


class EchecEtape(Exception):
    """Une étape n'a pas pu être réalisée ; l'épisode reste à son statut."""

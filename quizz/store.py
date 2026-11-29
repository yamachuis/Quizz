"""Stockage simple en fichiers JSON (lisible, versionnable avec git)."""
from __future__ import annotations

import json
from pathlib import Path

import yaml

from .models import Episode

RACINE = Path(__file__).resolve().parent.parent


class Store:
    def __init__(self, racine: Path = RACINE, sortie: Path | None = None):
        self.racine = Path(racine)
        self.dossier_episodes = self.racine / "data" / "episodes"
        self.dossier_banque = self.racine / "data" / "banque"
        self.dossier_stats = self.racine / "data" / "stats"
        self.sortie = Path(sortie) if sortie else self.racine / "out"
        self.config = yaml.safe_load((self.racine / "config" / "chaine.yaml").read_text())

    # --- épisodes -------------------------------------------------------
    def episodes(self) -> list[Episode]:
        self.dossier_episodes.mkdir(parents=True, exist_ok=True)
        eps = [Episode.from_dict(json.loads(p.read_text())) for p in self.dossier_episodes.glob("*.json")]
        return sorted(eps, key=lambda e: e.date)

    def episode(self, ep_id: str) -> Episode:
        return Episode.from_dict(json.loads((self.dossier_episodes / f"{ep_id}.json").read_text()))

    def sauver(self, ep: Episode) -> None:
        self.dossier_episodes.mkdir(parents=True, exist_ok=True)
        (self.dossier_episodes / f"{ep.id}.json").write_text(
            json.dumps(ep.to_dict(), ensure_ascii=False, indent=1))

    # --- banque de questions ---------------------------------------------
    def banque(self, categories: list[str] | None = None) -> list[dict]:
        questions = []
        for p in sorted(self.dossier_banque.glob("*.json")):
            data = json.loads(p.read_text())
            for q in data["questions"]:
                if categories is None or q["categorie"] in categories:
                    questions.append(q)
        return questions

    def questions_utilisees(self, sauf: str | None = None) -> set[str]:
        """Identifiants déjà utilisés dans un épisode (anti-répétition)."""
        ids = set()
        for ep in self.episodes():
            if ep.id == sauf or not ep.script:
                continue
            for manche in ep.script["manches"]:
                ids.update(q["id"] for q in manche["questions"])
        return ids

    def titres_utilises(self) -> set[str]:
        return {ep.titre for ep in self.episodes() if ep.titre}

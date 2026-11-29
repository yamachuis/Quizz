"""Agent 3 — Production : vidéo principale 16:9, shorts 9:16 et miniature."""
from __future__ import annotations

import time

from ..models import EchecEtape, Episode
from ..render.video import rendre_episode
from ..store import Store
from .base import Agent


class AgentProduction(Agent):
    nom = "agent3_production"
    entree, sortie = "script_valide", "produit"

    def traiter(self, ep: Episode, store: Store) -> None:
        debut = time.monotonic()
        try:
            fichiers = rendre_episode(ep, store.config, store.sortie / ep.id)
        except Exception as exc:  # ffmpeg, police, disque...
            raise EchecEtape(f"rendu impossible : {exc}") from exc
        ep.fichiers = {"video": str(fichiers["video"]), "miniature": str(fichiers["miniature"]),
                       "shorts": [str(p) for p in fichiers["shorts"]]}
        ep.log(self.nom, f"vidéo, {len(fichiers['shorts'])} shorts et miniature rendus",
               duree_rendu_s=round(time.monotonic() - debut, 1))

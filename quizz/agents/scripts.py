"""Agent 2 — Scripts : assemble les questions de l'épisode.

Principe : les questions sont d'abord écrites et vérifiées en lot dans la
banque (data/banque), puis l'agent assemble chaque épisode en piochant des
questions jamais publiées. Cela sépare la création (IA + vérification) de
l'assemblage (déterministe, sans risque de répétition).
"""
from __future__ import annotations

import random

from ..calendrier import categories_sources
from ..models import EchecEtape, Episode
from ..store import Store
from .base import Agent


def melanger_choix(q: dict, rng: random.Random) -> dict:
    """Mélange les choix pour varier la position de la bonne réponse."""
    if q.get("type", "qcm") != "qcm":
        return dict(q)
    ordre = list(range(len(q["choix"])))
    rng.shuffle(ordre)
    nouveau = dict(q)
    nouveau["choix"] = [q["choix"][i] for i in ordre]
    nouveau["reponse"] = ordre.index(q["reponse"])
    return nouveau


def assembler(ep_id: str, banque: list[dict], interdites: set[str], cfg: dict) -> dict:
    rng = random.Random(ep_id)
    manches = []
    for niveau, (nb, libelle) in enumerate(zip(cfg["video"]["questions_par_niveau"],
                                              cfg["video"]["libelles_niveaux"]), start=1):
        dispo = [q for q in banque if q["niveau"] == niveau and q["id"] not in interdites]
        if len(dispo) < nb:
            raise EchecEtape(f"banque insuffisante niveau {niveau} : {len(dispo)}/{nb} questions neuves")
        choisies = [melanger_choix(q, rng) for q in rng.sample(dispo, nb)]
        manches.append({"niveau": niveau, "libelle": libelle, "questions": choisies})
    # le short reprend une question de chaque manche (teaser de la vidéo longue)
    nb_short = cfg["short"]["questions"]
    short = [manches[i % len(manches)]["questions"][i // len(manches)] for i in range(nb_short)]
    return {"manches": manches, "short": short}


class AgentScripts(Agent):
    nom = "agent2_scripts"
    entree, sortie = "sujet", "script"

    def traiter(self, ep: Episode, store: Store) -> None:
        banque = store.banque(categories_sources(store.config, ep.categorie))
        if not banque:
            raise EchecEtape(f"aucune question en banque pour {ep.categorie}")
        ep.script = assembler(ep.id, banque, store.questions_utilisees(sauf=ep.id), store.config)
        ep.log(self.nom, f"{sum(len(m['questions']) for m in ep.script['manches'])} questions assemblées")

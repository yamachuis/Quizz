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
        # équilibre voulu par l'investisseur : environ moitié questions courantes, moitié moins courantes
        courantes = [q for q in dispo if q.get("rarete", 2) <= 1]
        autres = [q for q in dispo if q.get("rarete", 2) >= 2]
        rng.shuffle(courantes)
        rng.shuffle(autres)
        k = min(len(courantes), nb // 2)
        selection = courantes[:k] + autres[:nb - k]
        if len(selection) < nb:  # pas assez de questions moins courantes : on complète
            selection += courantes[k:k + nb - len(selection)]
        rng.shuffle(selection)
        choisies = [melanger_choix(q, rng) for q in selection]
        manches.append({"niveau": niveau, "libelle": libelle, "questions": choisies})
    return {"manches": manches, "shorts": decouper_shorts(manches, cfg["short"])}


def decouper_shorts(manches: list[dict], cfg_short: dict) -> list[list[dict]]:
    """Plusieurs shorts par épisode, sans question commune, du plus facile au plus difficile."""
    repartition = cfg_short["repartition_niveaux"]
    shorts = []
    for k in range(cfg_short["par_episode"]):
        short = []
        for manche, nb in zip(manches, repartition):
            debut = k * nb
            short.extend(manche["questions"][debut:debut + nb])
        if len(short) == sum(repartition):
            shorts.append(short)
    return shorts


class AgentScripts(Agent):
    nom = "agent2_scripts"
    entree, sortie = "sujet", "script"

    def traiter(self, ep: Episode, store: Store) -> None:
        banque = store.banque(categories_sources(store.config, ep.categorie))
        if not banque:
            raise EchecEtape(f"aucune question en banque pour {ep.categorie}")
        ep.script = assembler(ep.id, banque, store.questions_utilisees(sauf=ep.id), store.config)
        ep.log(self.nom, f"{sum(len(m['questions']) for m in ep.script['manches'])} questions assemblées")

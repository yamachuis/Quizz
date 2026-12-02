"""Agent 1 — Recherche : choisit le sujet et le titre de chaque épisode.

v0 : modèles de titres par catégorie, sans répétition récente.
v1 (à venir) : tendances (YouTube, Google Trends), sorties de films, fêtes,
actualité, et alimentation de la banque de questions.
"""
from __future__ import annotations

import random

from ..models import EchecEtape, Episode
from ..store import Store
from .base import Agent

TITRES = {
    "culture_generale": [
        "Quiz de culture générale : 30 questions pour tester ton niveau",
        "Es-tu plus cultivé que la moyenne ? 30 questions",
        "Culture générale : feras-tu un sans-faute ?",
        "Le quiz que 90 % des gens ratent au niveau 3",
    ],
    "films_dessins_animes": ["Devine le film en émojis", "Quiz films et séries : es-tu incollable ?"],
    "enigmes_visuelles": ["Énigmes et défis visuels : 30 casse-têtes", "Trouve la différence le plus vite possible"],
    "musique": ["Quiz musique : connais-tu ces chansons ?", "Devine la chanson à partir des paroles"],
    "intrus_emojis": ["Trouve l'intrus en 10 secondes", "Devine le mot avec des émojis"],
    "continents": ["Quiz Afrique : 30 questions sur le continent", "Tour du monde en 30 questions"],
    "familial_mixte": ["Le grand quiz familial du dimanche", "Parents contre enfants : qui gagnera ?"],
    "noel": ["Quiz de Noël : 30 questions à faire en famille", "Le grand quiz de Noël : es-tu un vrai lutin ?",
             "Quiz de Noël : seuls les experts font 30/30", "Quiz de Noël en famille : qui va gagner ?"],
    "nouvel_an": ["Quiz du Nouvel An : 30 questions pour finir l'année", "Le quiz du réveillon en famille"],
    "rebus_emojis": ["Devine 30 mots en émojis", "Devine le mot en émojis : seuls les génies trouvent tout",
                     "30 rébus en émojis : es-tu assez malin ?"],
    "animaux_express": ["Devine 30 animaux en 5 secondes", "Quiz animaux express : 30 questions"],
    "football": ["Quiz foot : es-tu un vrai fan ?", "30 questions sur le football"],
    "vrai_ou_faux": ["Vrai ou faux : 30 affirmations folles", "Vrai ou faux ? 30 questions pour te piéger"],
}


class AgentRecherche(Agent):
    nom = "agent1_recherche"
    entree, sortie = "planifie", "sujet"

    def traiter(self, ep: Episode, store: Store) -> None:
        deja = store.titres_utilises()
        candidats = [t for t in TITRES.get(ep.categorie, []) if t not in deja]
        if not candidats:
            raise EchecEtape(f"plus de titre neuf pour {ep.categorie} : idées à renouveler")
        ep.titre = random.Random(ep.id).choice(candidats)
        ep.log(self.nom, f"titre choisi : {ep.titre}")

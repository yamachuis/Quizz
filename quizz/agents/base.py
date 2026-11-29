from __future__ import annotations

from ..models import Episode
from ..store import Store


class Agent:
    """Interface commune. Chaque agent fait passer un épisode d'un statut au suivant.

    Version 0 = implémentation déterministe (sans IA) pour valider le circuit.
    Les versions suivantes remplaceront l'intérieur de `traiter` par des appels
    à un modèle (Claude), sans changer l'interface ni l'orchestrateur.
    """
    nom = "agent"
    entree: str = ""     # statut attendu
    sortie: str = ""     # statut produit

    def traiter(self, ep: Episode, store: Store) -> None:
        raise NotImplementedError

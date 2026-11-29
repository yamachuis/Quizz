"""Agent 4 — Publication : prépare et programme les mises en ligne.

v0 : écrit un manifeste de publication (titre, description, tags, horaires)
pour YouTube (vidéo + Short), TikTok et Facebook Reels. L'envoi réel par API
viendra ensuite (voir docs/faisabilite.md : contraintes d'accès aux API).
"""
from __future__ import annotations

import json
from pathlib import Path

from ..models import EchecEtape, Episode
from ..store import Store
from .base import Agent


class AgentPublication(Agent):
    nom = "agent4_publication"
    entree, sortie = "pret", "programme"

    def traiter(self, ep: Episode, store: Store) -> None:
        cfg = store.config
        cat = cfg["categories"][ep.categorie]["libelle"]
        fuseau = cfg["chaine"]["fuseau"]
        description = (
            f"{ep.titre}\n\n30 questions en 3 niveaux : Facile, Moyen, Difficile.\n"
            "Note ton score et écris-le en commentaire !\n\n"
            "00:00 Introduction\n" + self._chapitres(ep, cfg)
        )
        manifeste = {
            "youtube_video": {
                "fichier": ep.fichiers.get("video"), "miniature": ep.fichiers.get("miniature"),
                "titre": ep.titre[:100], "description": description,
                "tags": list(dict.fromkeys(["quiz", cat.lower(), "culture générale", "jeu", "famille"])),
                "publication": f"{ep.date}T{cfg['publication']['heure_video']}", "fuseau": fuseau,
                "public_enfants": False,  # à décider : voir docs (COPPA / "conçu pour les enfants")
            },
            "shorts": {
                "fichier": ep.fichiers.get("short"),
                "plateformes": ["youtube_shorts", "tiktok", "facebook_reels"],
                "publication": f"{ep.date}T{cfg['publication']['heure_short']}", "fuseau": fuseau,
                "legende": f"Tu as trouvé les 3 ? La vidéo complète est sur la chaîne ! #quiz #{ep.categorie}",
            },
        }
        if not manifeste["youtube_video"]["fichier"]:
            raise EchecEtape("aucun fichier vidéo à publier")
        chemin = Path(store.sortie) / ep.id / "publication.json"
        chemin.parent.mkdir(parents=True, exist_ok=True)
        chemin.write_text(json.dumps(manifeste, ensure_ascii=False, indent=1))
        ep.publication = {"manifeste": str(chemin), "envoye": False}
        ep.log(self.nom, "manifeste de publication prêt (envoi API non branché)")

    @staticmethod
    def _chapitres(ep: Episode, cfg: dict) -> str:
        v = cfg["video"]
        t = v.get("anim_logo_s", 0) + v["intro_s"] + v.get("abonnement_s", 0)
        lignes = []
        par_q = v["lecture_s"] + v["compte_a_rebours_s"] + v["revelation_s"]
        for m in ep.script["manches"]:
            lignes.append(f"{int(t // 60):02d}:{int(t % 60):02d} Niveau {m['niveau']} — {m['libelle']}")
            t += v["transition_s"] + par_q * len(m["questions"])
        lignes.append(f"{int(t // 60):02d}:{int(t % 60):02d} Résultats")
        return "\n".join(lignes)

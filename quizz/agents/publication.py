"""Agent 4 — Publication : prépare et programme les mises en ligne.

v0 : écrit un manifeste de publication (titre, description, tags, horaires)
pour YouTube (vidéo + Short), TikTok et Facebook Reels. L'envoi réel par API
viendra ensuite (voir docs/faisabilite.md : contraintes d'accès aux API).
"""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from ..calendrier import dates_shorts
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
        enfants = bool(cfg["categories"].get(ep.categorie, {}).get("public_enfants", False))
        # vidéo « conçue pour les enfants » : commentaires désactivés par YouTube → autre appel à l'action
        appel = "Note ton score et défie ta famille !" if enfants else "Note ton score et écris-le en commentaire !"
        description = (
            f"{ep.titre}\n\n30 questions en 3 niveaux : Facile, Moyen, Difficile.\n"
            f"{appel}\n\n"
            "00:00 Introduction\n" + self._chapitres(ep, cfg)
            + (f"\n\n🎉 Un quiz personnalisé pour ton anniversaire ou ta soirée ? Écris-nous : {cfg['chaine']['contact']}"
               if cfg["chaine"].get("contact") else "")
        )
        manifeste = {
            "youtube_video": {
                "fichier": ep.fichiers.get("video"), "miniature": ep.fichiers.get("miniature"),
                "titre": ep.titre[:100], "description": description,
                "tags": list(dict.fromkeys(["quiz", cat.lower(), "culture générale", "jeu", "famille"])),
                "publication": f"{ep.date}T{cfg['publication']['heure_video']}", "fuseau": fuseau,
                # « conçu pour les enfants » : obligatoire si la vidéo vise d'abord les moins de 13 ans (ex. Noël 5-9 ans)
                "public_enfants": enfants,
            },
            "shorts": self._shorts(ep, cfg, fuseau),
        }
        if not manifeste["youtube_video"]["fichier"]:
            raise EchecEtape("aucun fichier vidéo à publier")
        chemin = Path(store.sortie) / ep.id / "publication.json"
        chemin.parent.mkdir(parents=True, exist_ok=True)
        chemin.write_text(json.dumps(manifeste, ensure_ascii=False, indent=1))
        ep.publication = {"manifeste": str(chemin), "envoye": False}
        ep.log(self.nom, "manifeste de publication prêt (envoi API non branché)")

    @staticmethod
    def _shorts(ep: Episode, cfg: dict, fuseau: str) -> list[dict]:
        """Un short par jour jusqu'à la vidéo longue suivante ; les shorts en trop restent en réserve."""
        jours = dates_shorts(cfg, date.fromisoformat(ep.date))
        sortie = []
        for k, chemin in enumerate(ep.fichiers.get("shorts", [])):
            jour = jours[k].isoformat() if k < len(jours) else None
            sortie.append({
                "fichier": chemin,
                "plateformes": ["youtube_shorts", "tiktok", "facebook_reels"],
                "publication": f"{jour}T{cfg['publication']['heure_short']}" if jour else "réserve",
                "fuseau": fuseau,
                "legende": "Tu as trouvé les 5 ? Le quiz complet est sur la chaîne ! #quiz #quizfr #culturegenerale",
            })
        return sortie

    @staticmethod
    def _chapitres(ep: Episode, cfg: dict) -> str:
        v = cfg["video"]
        from ..qualite import duree_ouverture
        t = float(ep.fichiers.get("duree_intro", duree_ouverture(v)))  # durée réelle de l'intro (voix off comprise)
        pages = v.get("pages_niveaux", True)
        lignes = []
        par_q = v["lecture_s"] + v["compte_a_rebours_s"] + v["revelation_s"]
        for m in ep.script["manches"]:
            lignes.append(f"{int(t // 60):02d}:{int(t % 60):02d} Niveau {m['niveau']} — {m['libelle']}")
            t += (v["transition_s"] if pages else 0) + par_q * len(m["questions"])
        lignes.append(f"{int(t // 60):02d}:{int(t % 60):02d} Résultats")
        return "\n".join(lignes)

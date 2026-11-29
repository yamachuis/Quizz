"""Orchestrateur : planifie le calendrier, fait avancer chaque épisode dans le
circuit, applique les contrôles qualité et surveille le stock d'avance."""
from __future__ import annotations

from datetime import date
from pathlib import Path

from . import qualite
from .agents import AgentProduction, AgentPublication, AgentRecherche, AgentScripts
from .calendrier import categorie_du_jour, categories_sources, dates_a_couvrir
from .models import PRETS, STATUTS, EchecEtape, Episode
from .store import Store


class Orchestrateur:
    def __init__(self, store: Store):
        self.store = store
        self.cfg = store.config
        agents = [AgentRecherche(), AgentScripts(), AgentProduction(), AgentPublication()]
        self.agents = {a.entree: a for a in agents}
        # portes qualité : statut d'entrée -> fonction de contrôle
        self.portes = {"script": self._porte_script, "produit": self._porte_media}

    # --- planification ----------------------------------------------------
    def planifier(self, depuis: date, nb_jours: int | None = None) -> list[Episode]:
        nb_jours = nb_jours or self.cfg["stock"]["cible"]
        existants = {ep.date for ep in self.store.episodes()}
        nouveaux = []
        for jour in dates_a_couvrir(depuis, nb_jours):
            if jour.isoformat() in existants:
                continue
            cat = categorie_du_jour(self.cfg, jour)
            ep = Episode(id=f"{jour.isoformat()}-{cat}", date=jour.isoformat(), categorie=cat)
            ep.log("orchestrateur", "épisode planifié")
            self.store.sauver(ep)
            nouveaux.append(ep)
        return nouveaux

    # --- exécution --------------------------------------------------------
    def etape(self, ep: Episode) -> bool:
        """Fait avancer l'épisode d'un statut. Renvoie False en cas de blocage."""
        try:
            if ep.statut in self.portes:
                problemes = self.portes[ep.statut](ep)
                if problemes:
                    raise EchecEtape("contrôle qualité : " + " ; ".join(problemes))
                suivant = STATUTS[STATUTS.index(ep.statut) + 1]
                ep.log("controle_qualite", f"conforme -> {suivant}")
            elif ep.statut in self.agents:
                agent = self.agents[ep.statut]
                agent.traiter(ep, self.store)
                suivant = agent.sortie
            else:
                return False
            ep.avancer(suivant)
            return True
        except EchecEtape as exc:
            ep.log("orchestrateur", str(exc), niveau="erreur")
            return False
        finally:
            self.store.sauver(ep)

    def executer(self, jusqu_a: str = "programme", limite: int | None = None) -> list[str]:
        """Traite les épisodes du plus urgent au plus lointain."""
        cible = STATUTS.index(jusqu_a)
        rapport = []
        traites = 0
        for ep in self.store.episodes():
            if STATUTS.index(ep.statut) >= cible:
                continue
            if limite is not None and traites >= limite:
                break
            traites += 1
            while STATUTS.index(ep.statut) < cible:
                if not self.etape(ep):
                    rapport.append(f"BLOQUÉ  {ep.id} [{ep.statut}] : {ep.journal[-1]['message']}")
                    break
            else:
                rapport.append(f"OK      {ep.id} -> {ep.statut}")
        return rapport

    # --- surveillance -----------------------------------------------------
    def etat(self, aujourdhui: date) -> str:
        eps = [e for e in self.store.episodes() if e.date >= aujourdhui.isoformat()]
        par_date = {e.date: e for e in eps}
        couverts = 0
        for jour in dates_a_couvrir(aujourdhui, 365):
            e = par_date.get(jour.isoformat())
            if not e or e.statut not in PRETS:
                break
            couverts += 1
        mini = self.cfg["stock"]["minimum"]
        lignes = [f"Stock d'avance : {couverts} jour(s) couverts sans interruption "
                  f"(minimum {mini}, cible {self.cfg['stock']['cible']})"]
        if couverts < mini:
            lignes.append(f"  ALERTE : stock sous le minimum de {mini} jours")
        lignes.append("\nÉpisodes à venir :")
        for e in eps:
            dernier = e.journal[-1] if e.journal else {}
            marque = "  !" if dernier.get("niveau") == "erreur" else "   "
            lignes.append(f"{marque} {e.date}  {e.categorie:<22} {e.statut:<14} {e.titre or ''}")
        lignes.append("\nAutonomie de la banque de questions (épisodes encore possibles) :")
        utilisees = self.store.questions_utilisees()
        besoin = self.cfg["video"]["questions_par_niveau"]
        for cat in self.cfg["categories"]:
            banque = self.store.banque(categories_sources(self.cfg, cat))
            neuves = [sum(1 for q in banque if q["niveau"] == n + 1 and q["id"] not in utilisees)
                      for n in range(len(besoin))]
            possibles = min(neuves[i] // besoin[i] for i in range(len(besoin)))
            lignes.append(f"   {cat:<22} {possibles:>3} épisode(s)   (questions neuves par niveau : {neuves})")
        return "\n".join(lignes)

    # --- portes qualité ---------------------------------------------------
    def _porte_script(self, ep: Episode) -> list[str]:
        return qualite.controler_script(ep.script, self.cfg, self.store.questions_utilisees(sauf=ep.id))

    def _porte_media(self, ep: Episode) -> list[str]:
        v, s = self.cfg["video"], self.cfg["short"]
        pb = qualite.controler_media(Path(ep.fichiers.get("video", "")), v["largeur"], v["hauteur"],
                                     v["duree_min_s"], v["duree_max_s"])
        pb += qualite.controler_media(Path(ep.fichiers.get("short", "")), s["largeur"], s["hauteur"],
                                      10, s["duree_max_s"])
        if not Path(ep.fichiers.get("miniature", "")).exists():
            pb.append("miniature absente")
        return pb

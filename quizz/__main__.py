"""Ligne de commande : python -m quizz <commande>"""
from __future__ import annotations

import argparse
import time
from datetime import date, timedelta
from pathlib import Path

from . import qualite
from .agents import AgentCroissance
from .agents.recherche import AgentRecherche
from .agents.scripts import assembler
from .models import Episode
from .orchestrateur import Orchestrateur
from .render.video import rendre_episode
from .store import Store


def banc_essai(store: Store, nb: int, categorie: str) -> None:
    """Test de cadence : fabrique `nb` épisodes complets d'affilée et mesure tout."""
    cfg = store.config
    banque = store.banque([categorie])
    sortie = store.sortie / "banc_essai"
    debut_total = time.monotonic()
    resultats = []
    for i in range(nb):
        jour = date.today() + timedelta(days=i)
        ep = Episode(id=f"banc-{i + 1:02d}", date=jour.isoformat(), categorie=categorie)
        AgentRecherche().traiter(ep, store)
        ep.titre = f"{ep.titre} (essai {i + 1})"
        # banc d'essai : la banque de démo est réutilisée, l'anti-répétition est volontairement ignorée
        ep.script = assembler(ep.id, banque, set(), cfg)
        pb = qualite.controler_script(ep.script, cfg, set())
        t0 = time.monotonic()
        fichiers = rendre_episode(ep, cfg, sortie / ep.id)
        duree_rendu = time.monotonic() - t0
        v, s = cfg["video"], cfg["short"]
        pb += qualite.controler_media(fichiers["video"], v["largeur"], v["hauteur"], v["duree_min_s"], v["duree_max_s"])
        for f in fichiers["shorts"]:
            pb += qualite.controler_media(f, s["largeur"], s["hauteur"], s["duree_min_s"], s["duree_max_s"])
        dv = float(qualite.sonder(fichiers["video"])["format"]["duration"])
        ds = [float(qualite.sonder(f)["format"]["duration"]) for f in fichiers["shorts"]]
        taille = sum(f.stat().st_size for f in [fichiers["video"], *fichiers["shorts"]]) / 1e6
        resultats.append((ep.id, dv, ds, duree_rendu, taille, pb))
        print(f"{ep.id}  vidéo {dv/60:5.2f} min  {len(ds)} shorts de {min(ds):.0f} à {max(ds):.0f} s  "
              f"rendu {duree_rendu:5.1f} s  {taille:6.1f} Mo  "
              f"{'CONFORME' if not pb else 'NON CONFORME : ' + '; '.join(pb)}", flush=True)
    total = time.monotonic() - debut_total
    conformes = sum(1 for r in resultats if not r[5])
    print(f"\n{nb} épisodes en {total/60:.1f} min ({total/nb:.0f} s/épisode), {conformes}/{nb} conformes.")
    print(f"Extrapolation : 2 épisodes/semaine (2 vidéos + 8 shorts) ≈ {2 * total / nb / 60:.1f} min de calcul.")


def main() -> None:
    p = argparse.ArgumentParser(prog="quizz")
    p.add_argument("--racine", type=Path, default=None, help="dossier du projet (tests)")
    sub = p.add_subparsers(dest="cmd", required=True)
    pp = sub.add_parser("planifier", help="crée les épisodes des prochains jours")
    pp.add_argument("--depuis", type=date.fromisoformat, default=date.today() + timedelta(days=1))
    pp.add_argument("--jours", type=int, default=None)
    pe = sub.add_parser("executer", help="fait avancer les épisodes dans le circuit")
    pe.add_argument("--jusqu-a", default="programme")
    pe.add_argument("--limite", type=int, default=None)
    ps = sub.add_parser("etat", help="stock, calendrier et autonomie de la banque")
    ps.add_argument("--jour", type=date.fromisoformat, default=date.today())
    sub.add_parser("rapport", help="analyse des statistiques (agent 5)")
    pq = sub.add_parser("perso", help="fabrique un quiz vidéo personnalisé à partir d'une commande YAML")
    pq.add_argument("commande", type=Path)
    pb = sub.add_parser("banc-essai", help="test de cadence : N épisodes fabriqués d'affilée")
    pb.add_argument("--episodes", type=int, default=7)
    pb.add_argument("--categorie", default="culture_generale")
    a = p.parse_args()

    store = Store(a.racine) if a.racine else Store()
    orch = Orchestrateur(store)
    if a.cmd == "planifier":
        for ep in orch.planifier(a.depuis, a.jours):
            print(f"planifié : {ep.id}")
    elif a.cmd == "executer":
        print("\n".join(orch.executer(a.jusqu_a, a.limite)) or "rien à faire")
    elif a.cmd == "etat":
        print(orch.etat(a.jour))
    elif a.cmd == "rapport":
        print(AgentCroissance().rapport(store))
    elif a.cmd == "perso":
        from .perso import fabriquer
        video, pb_perso = fabriquer(a.commande, store.config, store.sortie / "perso")
        if video is None:
            print("Commande à corriger :\n- " + "\n- ".join(pb_perso))
        else:
            print(f"Vidéo prête : {video}\n" + "\n".join(pb_perso))
    elif a.cmd == "banc-essai":
        banc_essai(store, a.episodes, a.categorie)


if __name__ == "__main__":
    main()

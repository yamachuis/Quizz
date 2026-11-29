"""Agent 5 — Croissance et revenus : analyse les statistiques par catégorie.

Entrée : CSV exportés de YouTube Studio / TikTok / Facebook dans data/stats/
avec au minimum les colonnes : date, categorie, vues, abonnes_gagnes,
duree_moyenne_s, revenus_eur (vide si non monétisé).
"""
from __future__ import annotations

import csv
from collections import defaultdict

from ..store import Store


class AgentCroissance:
    nom = "agent5_croissance"

    def rapport(self, store: Store) -> str:
        lignes = []
        for p in sorted(store.dossier_stats.glob("*.csv")):
            with p.open(newline="", encoding="utf-8") as f:
                lignes.extend(csv.DictReader(f))
        if not lignes:
            return "Agent 5 : aucune statistique dans data/stats/ — rien à analyser pour l'instant."
        agg = defaultdict(lambda: {"n": 0, "vues": 0, "abonnes": 0, "duree": 0.0, "revenus": 0.0})
        for l in lignes:
            a = agg[l["categorie"]]
            a["n"] += 1
            a["vues"] += int(l["vues"] or 0)
            a["abonnes"] += int(l["abonnes_gagnes"] or 0)
            a["duree"] += float(l["duree_moyenne_s"] or 0)
            a["revenus"] += float(l.get("revenus_eur") or 0)
        rows = sorted(agg.items(), key=lambda kv: kv[1]["vues"] / kv[1]["n"], reverse=True)
        out = ["Catégorie                 vidéos  vues/vidéo  abonnés/vidéo  durée moy.  revenus"]
        for cat, a in rows:
            out.append(f"{cat:<25} {a['n']:>6}  {a['vues']/a['n']:>10.0f}  {a['abonnes']/a['n']:>13.1f}"
                       f"  {a['duree']/a['n']:>8.0f} s  {a['revenus']:>7.2f} €")
        meilleur, pire = rows[0][0], rows[-1][0]
        out.append(f"\nRecommandation : produire davantage « {meilleur} », revoir « {pire} ».")
        return "\n".join(out)

import json
import shutil
from datetime import date
from pathlib import Path

import pytest

from quizz import qualite
from quizz.agents.scripts import assembler
from quizz.calendrier import categorie_du_jour
from quizz.models import EchecEtape, Episode
from quizz.orchestrateur import Orchestrateur
from quizz.render.video import rendre_short
from quizz.store import RACINE, Store


@pytest.fixture
def store(tmp_path):
    shutil.copytree(RACINE / "config", tmp_path / "config")
    shutil.copytree(RACINE / "data" / "banque", tmp_path / "data" / "banque")
    return Store(tmp_path)


def test_calendrier(store):
    from quizz.calendrier import dates_shorts
    assert categorie_du_jour(store.config, date(2026, 11, 30)) is None                 # lundi : pas de vidéo longue
    assert categorie_du_jour(store.config, date(2026, 12, 4)) == "culture_generale"    # vendredi : spécial
    assert categorie_du_jour(store.config, date(2026, 12, 6)) == "noel"                # dimanche : spécial Noël
    assert categorie_du_jour(store.config, date(2026, 12, 9)) == "rebus_emojis"        # mercredi : départ rotation
    assert categorie_du_jour(store.config, date(2026, 12, 13)) == "culture_generale"   # les spéciaux ne décalent pas
    assert len(dates_shorts(store.config, date(2026, 12, 4))) == 2                     # ven -> sam
    assert len(dates_shorts(store.config, date(2026, 12, 6))) == 3                     # dim -> mar


def test_assemblage_sans_doublon_et_valide(store):
    s = assembler("ep-1", store.banque(["culture_generale"]), set(), store.config)
    ids = [q["id"] for m in s["manches"] for q in m["questions"]]
    assert len(ids) == len(set(ids)) == 30
    assert qualite.controler_script(s, store.config, set()) == []
    assert len(s["shorts"]) == 4 and all(len(x) == 5 for x in s["shorts"])
    ids_shorts = [q["id"] for x in s["shorts"] for q in x]
    assert len(ids_shorts) == len(set(ids_shorts))
    # le mélange des choix conserve la bonne réponse
    origine = {q["id"]: q for q in store.banque()}
    for m in s["manches"]:
        for q in m["questions"]:
            o = origine[q["id"]]
            assert q["choix"][q["reponse"]] == o["choix"][o["reponse"]]


def test_banque_insuffisante(store):
    banque = store.banque(["culture_generale"])
    with pytest.raises(EchecEtape):  # presque toute la banque déjà publiée
        assembler("ep-2", banque, {q["id"] for q in banque[5:]}, store.config)


def test_regle_rarete(store):
    s = assembler("ep-6", store.banque(["culture_generale"]), set(), store.config)
    assert qualite.controler_rarete(s) == []  # les questions rares passent en premier
    classiques = {"manches": [{"questions": [{"id": str(i), "rarete": 1} for i in range(10)]}]}
    assert qualite.controler_rarete(classiques)


def test_controles_qualite_detectent_les_erreurs(store):
    s = assembler("ep-3", store.banque(["culture_generale"]), set(), store.config)
    q = s["manches"][0]["questions"][0]
    q["reponse"] = 7
    q["question"] = "x" * 200
    pb = qualite.controler_script(s, store.config, {s["manches"][1]["questions"][0]["id"]})
    texte = " ".join(pb)
    assert "index de réponse invalide" in texte
    assert "trop longue" in texte
    assert "déjà publiée" in texte


def test_orchestrateur_planifie_et_bloque_proprement(store):
    orch = Orchestrateur(store)
    eps = orch.planifier(date(2026, 11, 30), 14)
    assert [e.id for e in eps] == ["2026-12-02-vrai_ou_faux", "2026-12-04-culture_generale", "2026-12-06-noel",
                                   "2026-12-09-rebus_emojis", "2026-12-11-noel", "2026-12-13-culture_generale"]
    assert orch.planifier(date(2026, 11, 30), 14) == []  # idempotent
    rapport = orch.executer(jusqu_a="script_valide")
    ok = [l for l in rapport if l.startswith("OK")]
    assert ok == ["OK      2026-12-04-culture_generale -> script_valide",
                  "OK      2026-12-06-noel -> script_valide",
                  "OK      2026-12-09-rebus_emojis -> script_valide"]
    assert any("2026-12-11-noel" in l and "banque insuffisante" in l for l in rapport)
    # règle de Grow : le 2e épisode de culture n'a plus que des classiques -> bloqué
    assert any("2026-12-13-culture_generale" in l and "classiques" in l for l in rapport)
    etat = orch.etat(date(2026, 11, 30))
    assert "ALERTE" in etat


def test_mot_cache_valide(store):
    s = assembler("ep-4", store.banque(["enigmes_visuelles"]), set(), store.config)
    assert qualite.controler_script(s, store.config, set()) == []
    q = dict(s["manches"][0]["questions"][0], visibles=list(range(20)))
    assert qualite.controler_question(q)


def test_rebus_valide(store):
    s = assembler("ep-5", store.banque(["rebus_emojis"]), set(), store.config)
    assert qualite.controler_script(s, store.config, set()) == []
    assert all(q["type"] == "rebus" for m in s["manches"] for q in m["questions"])


def test_rendu_short(store, tmp_path):
    ep = Episode(id="t", date="2026-11-30", categorie="culture_generale", titre="Test")
    ep.script = assembler("t", store.banque(["culture_generale"]), set(), store.config)
    sortie = rendre_short(ep, store.config, tmp_path / "rendu", 0)
    s = store.config["short"]
    assert qualite.controler_media(sortie, s["largeur"], s["hauteur"], s["duree_min_s"], s["duree_max_s"]) == []


def test_commande_perso(store, tmp_path):
    from quizz.perso import charger_commande, construire_episode
    cmd, pb = charger_commande(RACINE / "exemples" / "commande_exemple.yaml")
    assert pb == []
    ep = construire_episode(cmd, RACINE / "exemples")
    q = ep.script["manches"][0]["questions"][0]
    assert q["choix"][q["reponse"]] == "Tarte au citron" and Path(q["image"]).exists()
    mauvaise = tmp_path / "c.yaml"
    mauvaise.write_text("titre: T\nquestions:\n  - question: Q\n    choix: [A, B]\n    reponse: C\n")
    _, pb = charger_commande(mauvaise)
    assert any("pas dans les choix" in x for x in pb) and any("questions" in x for x in pb)

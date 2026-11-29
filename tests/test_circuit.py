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
    assert categorie_du_jour(store.config, date(2026, 11, 30)) == "culture_generale"  # lundi
    assert categorie_du_jour(store.config, date(2026, 12, 5)) == "continents"         # samedi
    assert categorie_du_jour(store.config, date(2026, 12, 6)) == "familial_mixte"     # dimanche


def test_assemblage_sans_doublon_et_valide(store):
    s = assembler("ep-1", store.banque(["culture_generale"]), set(), store.config)
    ids = [q["id"] for m in s["manches"] for q in m["questions"]]
    assert len(ids) == len(set(ids)) == 30
    assert qualite.controler_script(s, store.config, set()) == []
    assert len(s["short"]) == 3
    # le mélange des choix conserve la bonne réponse
    origine = {q["id"]: q for q in store.banque()}
    for m in s["manches"]:
        for q in m["questions"]:
            o = origine[q["id"]]
            assert q["choix"][q["reponse"]] == o["choix"][o["reponse"]]


def test_banque_insuffisante(store):
    banque = store.banque(["culture_generale"])
    with pytest.raises(EchecEtape):
        assembler("ep-2", banque, {q["id"] for q in banque[:10]}, store.config)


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
    assert len(eps) == 14
    assert orch.planifier(date(2026, 11, 30), 14) == []  # idempotent
    rapport = orch.executer(jusqu_a="script_valide")
    ok = [l for l in rapport if l.startswith("OK")]
    assert ok == ["OK      2026-11-30-culture_generale -> script_valide",
                  "OK      2026-12-02-enigmes_visuelles -> script_valide"]
    # 2e lundi : les 36 questions de démo ne suffisent plus (anti-répétition)
    assert any("2026-12-07-culture_generale" in l and "banque insuffisante" in l for l in rapport)
    assert any("2026-12-01-films_dessins_animes" in l and "aucune question" in l for l in rapport)
    etat = orch.etat(date(2026, 11, 30))
    assert "ALERTE" in etat


def test_mot_cache_valide(store):
    s = assembler("ep-4", store.banque(["enigmes_visuelles"]), set(), store.config)
    assert qualite.controler_script(s, store.config, set()) == []
    q = dict(s["manches"][0]["questions"][0], visibles=list(range(20)))
    assert qualite.controler_question(q)


def test_rendu_short(store, tmp_path):
    ep = Episode(id="t", date="2026-11-30", categorie="culture_generale", titre="Test")
    ep.script = assembler("t", store.banque(["culture_generale"]), set(), store.config)
    sortie = rendre_short(ep, store.config, tmp_path / "rendu")
    s = store.config["short"]
    assert qualite.controler_media(sortie, s["largeur"], s["hauteur"], 10, s["duree_max_s"]) == []

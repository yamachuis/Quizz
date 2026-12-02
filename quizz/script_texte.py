"""Script lisible d'un épisode (pour relecture par l'investisseur avant fabrication) :
minutage, texte de la voix off, questions, choix, bonne réponse et explication."""
from __future__ import annotations

LETTRES = "ABCD"


def mmss(t: float) -> str:
    return f"{int(t // 60):02d}:{int(t % 60):02d}"


A_DIRE = [("m/s", " mètres par seconde"), ("km²", " kilomètres carrés"), ("°C", " degrés"), ("H2O", "H deux O"),
          ("CO2", "C O deux"), ("O2", "O deux"), ("NaCl", "N A C L"), (" m ", " mètres "), ("XVIe", "seizième")]


def pour_la_voix(texte: str) -> str:
    """Transforme les symboles en mots prononçables par la voix off."""
    for symbole, mots in A_DIRE:
        texte = texte.replace(symbole, mots)
    texte = " ".join(texte.split())
    while "! !" in texte or "? !" in texte:
        texte = texte.replace("! !", "!").replace("? !", "?")
    return texte


def voix_question(q: dict) -> tuple[str, str]:
    """(phrase lue au début, phrase lue à la révélation)."""
    if q.get("type") == "rebus":
        return q.get("indice", "Devine le mot !"), f"C'était : {q['reponse_texte']} !"
    if q.get("type") == "mot_cache":
        return q.get("indice", "Devine le mot !"), f"C'était : {q['mot'].capitalize()} !"
    return (pour_la_voix(q["question"]),
            pour_la_voix(f"Réponse {LETTRES[q['reponse']]} : {q['choix'][q['reponse']]} !"))


def script_markdown(titre: str, categorie: str, manches: list[dict], cfg: dict, duree_intro: float = 7.8) -> str:
    v = cfg["video"]
    cat = cfg["categories"].get(categorie, {})
    par_q = v["lecture_s"] + v["compte_a_rebours_s"] + v["revelation_s"]
    total_q = sum(len(m["questions"]) for m in manches)
    pages = v.get("pages_niveaux", True)
    duree = duree_intro + (len(manches) * v["transition_s"] if pages else 0) + total_q * par_q + v["outro_s"]
    nom = cfg["chaine"]["nom"]
    accroche = cat.get("accroche", "")
    lignes = [
        f"# Script — {titre}",
        "",
        f"Catégorie : **{cat.get('libelle', categorie)}** · {total_q} questions · durée ≈ **{mmss(duree)}** · "
        f"voix : {cfg['video'].get('voix', {}).get('nom', 'aucune')} · musique : {cat.get('musique', v.get('style_musique'))}",
        "",
        "Rythme de chaque question : lecture 5 s → chrono 10 s → réponse 4 s (19 s).",
        "",
        "## 00:00 — Intro",
        f"- 🎙️ « Bienvenue sur {nom} ! »",
        "- 🎙️ « N'oublie pas de t'abonner pour de nouveaux quiz fun ! »",
        f"- 🎙️ « {accroche} On y va ! »",
        "- À l'écran : badge rond Cool Quiz, couronne qui se pose, confettis, puis images des questions du quiz.",
        "",
    ]
    t = duree_intro
    n = 1
    for m in manches:
        niveau = m.get("niveau")
        libelle = m.get("libelle", "")
        lignes += [f"## {mmss(t)} — Niveau {niveau} · {libelle} ({len(m['questions'])} questions)", ""]
        if pages:
            t += v["transition_s"]
        else:
            annonce = {1: "Niveau facile !", 2: "On passe au niveau moyen !", 3: "Et maintenant, le niveau difficile !"}
            lignes += [f"🎙️ « {annonce.get(niveau, f'Niveau {libelle} !')} » (annonce orale, pas de page)", ""]
        for q in m["questions"]:
            dit, reponse = voix_question(q)
            lignes.append(f"**{n}. [{mmss(t)}]** 🎙️ « {dit} »")
            if q.get("type") == "rebus":
                lignes.append(f"   - À l'écran : {'  '.join(q['elements'])}")
            elif q.get("type") == "mot_cache":
                cache = " ".join(c if i in q["visibles"] else "_" for i, c in enumerate(q["mot"]))
                lignes.append(f"   - À l'écran : {cache}")
            else:
                choix = " · ".join(f"{LETTRES[i]}) {c}" for i, c in enumerate(q["choix"]))
                lignes.append(f"   - {choix}")
            lignes.append(f"   - [{mmss(t + v['lecture_s'] + v['compte_a_rebours_s'])}] 🎙️ « {reponse} »"
                          + (f" — {q['explication']}" if q.get("explication") else ""))
            lignes.append(f"   - Réf. : `{q.get('id', '')}`")
            lignes.append("")
            t += par_q
            n += 1
    lignes += [f"## {mmss(t)} — Écran de fin (2 prochaines vidéos)",
               "- 🎙️ « Clique sur ta prochaine vidéo et n'oublie pas de t'abonner ! »",
               "",
               f"Fin : {mmss(t + v['outro_s'])}"]
    return "\n".join(lignes) + "\n"

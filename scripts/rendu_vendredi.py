import sys, json, time
from pathlib import Path
sys.path.insert(0, ".")
from quizz.store import Store
from quizz.render.audio import charger_segment
from quizz.render.video import rendre_video, rendre_short, identite
from quizz.render import slides
st = Store(); cfg = st.config
ep = st.episode("2026-12-04-culture_generale")
sortie = st.sortie / ep.id; sortie.mkdir(parents=True, exist_ok=True)
seg = lambda src, a, b: charger_segment(src, max(0, a - 0.05), b + 0.12)
ech = "out/voix/hugo_echantillon.mp3"; niv = "out/voix/hugo_niveaux.mp3"; rare = "out/voix/hugo_culture_rare.mp3"
bornes = json.load(open("out/voix/bornes_rare.json"))
morceaux = [seg(rare, a, b) for a, b in bornes]
voix = {"intro": [seg(ech, 0, 1.805), seg(ech, 3.532, 6.258), seg(ech, 8.015, 10.24)], "on_y_va": 1.858,
        "fin": seg(ech, 35.74, 38.78),
        "niveaux": [charger_segment(niv, max(0, a - 0.03), b + 0.12) for a, b in ((0.0, 1.13), (2.717, 4.25), (5.84, 8.36))],
        "questions": [(morceaux[2 * i], morceaux[2 * i + 1]) for i in range(30)]}
t0 = time.time()
I = dict(identite(cfg, ep.categorie), transparent=False)
m0 = ep.script["manches"][0]["questions"]
mini = sortie / "miniature.jpg"
slides.miniature(I, ["QUIZ CULTURE", "GÉNÉRALE"], m0[0], [q["emoji"] for q in m0[:3]], 30).convert("RGB").save(mini, quality=92)
video = rendre_video(ep, cfg, sortie, {"voix": voix})
shorts = [rendre_short(ep, cfg, sortie, k) for k in range(len(ep.script["shorts"]))]
ep.fichiers = {"video": str(video), "miniature": str(mini), "shorts": [str(s) for s in shorts]}
ep.statut = "produit"
ep.log("agent3_production", "vidéo avec voix Hugo (2 961 crédits), 4 shorts et miniature", duree_rendu_s=round(time.time() - t0))
st.sauver(ep)
print("fini", round(time.time() - t0), "s")

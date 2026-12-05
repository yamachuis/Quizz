import sys, json, time
sys.path.insert(0, ".")
from quizz.store import Store
from quizz.render.audio import charger_segment
from quizz.render.video import rendre_video, rendre_short, identite
from quizz.render import slides
st = Store(); cfg = st.config
ep = st.episode("2026-12-09-rebus_emojis")
ep.titre = "QUIZ RÉBUS 🧠 Tu trouves combien de mots sur 30 ?"
sortie = st.sortie / ep.id; sortie.mkdir(parents=True, exist_ok=True)
seg = lambda src, a, b: charger_segment(src, max(0, a - 0.05), b + 0.12)
ech = "out/voix/hugo_echantillon.mp3"; niv = "out/voix/hugo_niveaux.mp3"; rb = "out/voix/hugo_rebus.mp3"
m = [seg(rb, a, b) for a, b in json.load(open("out/voix/bornes_rebus.json"))]
indices, reponses = m[1:4], m[4:]
voix = {"intro": [seg(ech, 0, 1.805), seg(ech, 3.532, 6.258), m[0]], "on_y_va": 2.12,
        "fin": seg(ech, 35.74, 38.78),
        "niveaux": [charger_segment(niv, max(0, a - 0.03), b + 0.12) for a, b in ((0.0, 1.13), (2.717, 4.25), (5.84, 8.36))],
        "questions": [(indices[i % 3], reponses[i]) for i in range(30)]}
t0 = time.time()
I = dict(identite(cfg, ep.categorie), transparent=False)
m0 = ep.script["manches"][0]["questions"]
mini = sortie / "miniature.jpg"
slides.miniature(I, ["QUIZ", "RÉBUS"], m0[0], ["🔥", "🐶", "❓"], 30).convert("RGB").save(mini, quality=92)
print("miniature ok", flush=True)
video = rendre_video(ep, cfg, sortie, {"voix": voix, "accroche": "Tu trouves combien de mots sur 30 ?"})
print("video ok", round(time.time() - t0), flush=True)
shorts = [rendre_short(ep, cfg, sortie, k) for k in range(len(ep.script["shorts"]))]
ep.fichiers = {"video": str(video), "miniature": str(mini), "shorts": [str(s) for s in shorts]}
ep.statut = "produit"
ep.log("agent3_production", "vidéo rébus avec voix Hugo (1 102 crédits), 4 shorts et miniature", duree_rendu_s=round(time.time() - t0))
st.sauver(ep)
print("fini", round(time.time() - t0), "s", flush=True)

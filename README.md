# Quizz — chaîne de quiz généraliste et familiale

Orchestrateur et circuit de production automatisé pour publier **1 vidéo de quiz de 8 à 12 minutes par
jour** sur YouTube, avec ses déclinaisons courtes (Shorts, TikTok, Reels).

- [Cahier des charges](docs/cahier-des-charges.md)
- [Architecture : orchestrateur et circuit](docs/architecture.md)
- [Faisabilité : test de cadence et risques](docs/faisabilite.md)

## Démarrage
```bash
pip install pyyaml pillow numpy pytest     # + ffmpeg installé sur la machine
python -m quizz planifier --jours 14
python -m quizz executer
python -m quizz etat
python -m pytest -q tests
```

## État actuel (étape 0)
- Orchestrateur, circuit à statuts, portes qualité et suivi du stock : **opérationnels**.
- Agents en **version 0** (sans IA) : servent à valider le circuit de bout en bout.
- Rendu vidéo 16:9 + short 9:16 + miniature : **opérationnel** (écrans fixes, chrono, sons de synthèse).
- Banque de démonstration : 36 questions de culture générale vérifiées (suffisant pour 1 épisode).

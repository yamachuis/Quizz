# Cool Quiz — chaîne de quiz généraliste et familiale

Orchestrateur et circuit de production automatisé : **2 vidéos de quiz de 10 minutes par semaine**
(mercredi et dimanche) et **1 short par jour** de plus d'une minute (Shorts, TikTok, Reels), plus des
**quiz vidéo personnalisés** vendus à la demande.

- [Cahier des charges](docs/cahier-des-charges.md)
- [Architecture : orchestrateur et circuit](docs/architecture.md)
- [Faisabilité : test de cadence et risques](docs/faisabilite.md)
- [Identité visuelle](docs/identite.md)
- [Offre « quiz vidéo personnalisé »](docs/offre_quiz_personnalise.md)
- [Écran de fin et filigrane YouTube](docs/youtube_ecran_de_fin.md)
- [Débat co-investisseur × Scout (rentabilité)](docs/investissement/2026-11-29_debat_format.md)
- [Scout : sujets de quiz les plus vus](docs/investissement/2026-12-02_scout_sujets.md)
- [Risque de ressemblance avec une autre chaîne](docs/investissement/2026-12-02_risque_ressemblance.md)
- Rôles des agents : [co-investisseur](agents/co_investisseur.md), [Scout](agents/scout.md), [Grow](agents/grow.md)
- [Grow : plan de croissance sur 2 mois](docs/investissement/2026-12-02_grow_plan_2_mois.md)
- [Grow : vérification de la rareté des questions](docs/investissement/2026-12-02_grow_rarete.md)

## Démarrage
```bash
pip install pyyaml pillow numpy pytest     # + ffmpeg installé sur la machine
python -m quizz planifier --jours 14
python -m quizz executer
python -m quizz etat
python -m quizz perso exemples/commande_exemple.yaml   # quiz personnalisé
python -m pytest -q tests
```

## État actuel (étape 0)
- Orchestrateur, circuit à statuts, portes qualité et suivi du stock : **opérationnels**.
- Agents en **version 0** (sans IA) : servent à valider le circuit de bout en bout.
- Rendu vidéo 16:9 + short 9:16 + miniature au style Wizzigo : **opérationnel** (formats QCM et
  « Devine le mot », chrono, sons de synthèse).
- Banques de démonstration : 36 questions de culture générale et 36 mots à deviner (1 épisode chacune).

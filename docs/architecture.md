# Architecture — orchestrateur et circuit de production

## Principe
Un **orchestrateur** central fait avancer chaque épisode (= 1 vidéo longue + 1 short + 1 miniature) dans un
circuit à statuts. Chaque agent ne fait qu'une chose : faire passer un épisode d'un statut au suivant.
Deux **portes qualité** automatiques bloquent tout épisode non conforme. Rien n'est publié sans être passé
par les deux portes.

```
            ┌──────────── ORCHESTRATEUR (planifie, fait avancer, surveille le stock) ────────────┐
            │                                                                                    │
 planifie ──► Agent 1 ──► sujet ──► Agent 2 ──► script ──► [QC script] ──► script_valide         │
            │ Recherche             Scripts               anti-répétition,                       │
            │                                             durée, format                          │
            │                                                                                    │
 script_valide ──► Agent 3 ──► produit ──► [QC fichiers] ──► pret ──► Agent 4 ──► programme ──► publie
                   Production             durée, résolution,  (stock)  Publication
                   16:9 + 9:16 +          piste audio,
                   miniature              miniature
            │                                                                                    │
            └──── Agent 5 (Croissance) lit les statistiques ──► ajuste calendrier et banque ◄─────┘
```

## La banque de questions : la pièce maîtresse
Le volume est le vrai défi : **30 questions × 365 jours ≈ 11 000 questions par an**, sans répétition.
Le circuit sépare donc deux choses :

1. **Création** (lente, IA + vérification) : les questions sont écrites par lots dans `data/banque/`,
   avec niveau (1 à 3), 4 choix, bonne réponse, explication et indicateur `verifie`.
2. **Assemblage** (instantané, déterministe) : l'agent 2 pioche 10 questions par niveau jamais publiées,
   mélange la position des réponses, et prépare les 3 questions du short.

Avantages : aucune question publiée deux fois (contrôlé par la porte qualité), et l'orchestrateur connaît à
tout moment l'**autonomie** de chaque catégorie (nombre d'épisodes encore possibles).

## Stock et alertes
- L'orchestrateur planifie toujours jusqu'à J+14 (`stock.cible`).
- Indicateur clé : **jours couverts sans interruption** à partir d'aujourd'hui par des épisodes `pret`.
- En dessous de 7 jours (`stock.minimum`) : alerte.
- Un épisode bloqué n'arrête pas les autres ; la raison est écrite dans son journal.

## Fichiers
| Chemin | Rôle |
|---|---|
| `config/chaine.yaml` | calendrier, durées, stock, couleurs par catégorie — modifiable sans code |
| `data/banque/*.json` | banque de questions vérifiées |
| `data/episodes/*.json` | un fichier par épisode : statut, titre, script, fichiers, journal |
| `data/stats/*.csv` | statistiques exportées des plateformes (entrée de l'agent 5) |
| `out/<épisode>/` | vidéo, short, miniature, manifeste de publication (non versionné) |
| `quizz/orchestrateur.py` | planification, avancement, portes qualité, état du stock |
| `quizz/agents/` | les 5 agents (version 0, sans IA) |
| `quizz/render/` | moteur de rendu (Pillow + ffmpeg) |

## Commandes
```bash
python -m quizz planifier --depuis 2026-11-30 --jours 14   # crée les épisodes à venir
python -m quizz executer                                    # fait avancer tout ce qui peut l'être
python -m quizz etat                                        # stock, alertes, autonomie de la banque
python -m quizz rapport                                     # analyse des stats (agent 5)
python -m quizz banc-essai --episodes 7                     # test de cadence
```

## Rythme de fonctionnement proposé
- **Chaque jour** : `executer` puis `etat` (alerte si stock < 7 jours).
- **Chaque semaine** (dimanche) : lot de ~210 nouvelles questions vérifiées, production de la semaine S+2,
  rapport de l'agent 5.

## Évolution des agents (sans changer l'orchestrateur)
Chaque agent a une interface fixe (`traiter(episode, store)`). La version 0 est déterministe pour valider le
circuit ; les versions suivantes remplacent l'intérieur par des appels IA, une à une.

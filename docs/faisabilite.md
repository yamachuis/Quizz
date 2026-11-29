# Faisabilité — peut-on tenir 7 vidéos par semaine avec une qualité constante ?

Test réalisé le 29/11/2026 sur le prototype (étape 0).

## Verdict
**Oui, techniquement.** La fabrication des vidéos n'est pas le point bloquant : 7 épisodes complets sont
produits en moins de 15 minutes de calcul, tous conformes aux contrôles qualité.

**Les vrais points bloquants sont ailleurs**, par ordre d'importance :
1. le **volume de questions vérifiées** (≈ 210 par semaine) ;
2. les **droits d'auteur** des catégories films, Disney, musique et logos ;
3. l'**accès aux API de publication** (YouTube, TikTok, Facebook) ;
4. la **qualité perçue** (voix, animation, identité) pour ne pas être jugé « contenu répétitif ».

## 1. Test de cadence (mesuré)
Commande : `python -m quizz banc-essai --episodes 7`

| Épisode | Vidéo | Short | Temps de rendu | Taille | Contrôle qualité |
|---|---|---|---|---|---|
| banc-01 | 10,00 min | 33 s | 123 s | 9,7 Mo | conforme |
| banc-02 | 10,00 min | 33 s | 117 s | 9,8 Mo | conforme |
| banc-03 | 10,00 min | 33 s | 117 s | 9,7 Mo | conforme |
| banc-04 | 10,00 min | 33 s | 118 s | 9,8 Mo | conforme |
| banc-05 | 10,00 min | 33 s | 119 s | 9,8 Mo | conforme |
| banc-06 | 10,00 min | 33 s | 121 s | 9,8 Mo | conforme |
| banc-07 | 10,00 min | 33 s | 114 s | 9,7 Mo | conforme |

**Total : 7 épisodes en 13,8 min (≈ 2 min par épisode), 7/7 conformes.** Machine : conteneur cloud
4 cœurs ; le dessin des écrans n'en utilise qu'un, donc ce temps peut encore être divisé par 3 ou 4.

Chaque épisode contient : vidéo 1920×1080 de 10 min (intro, 3 niveaux × 10 questions, chrono de 10 s,
révélation avec explication, conclusion), short 1080×1920 (3 questions), miniature 1280×720, et un
manifeste de publication (titre, description avec chapitres, tags, horaires).

Le circuit complet a aussi été vérifié : l'orchestrateur a planifié 14 jours, mené l'épisode du lundi
30/11 jusqu'à « programmé », et bloqué proprement les 13 autres avec la raison exacte (banque vide ou
épuisée), avec une alerte de stock.

Aperçus (style Wizzigo, voir [identité](identite.md)) : [question](apercu/question.png) ·
[révélation](apercu/revelation.png) · [devine le mot](apercu/devine_le_mot.png) · [short](apercu/short.png) ·
[miniature](apercu/miniature.png) · [miniature devine le mot](apercu/miniature_devine_le_mot.png) ·
[short complet](apercu/exemple_short.mp4)

Mise à jour après passage au style Wizzigo (police arrondie, émojis, fond à rayons) : 1 épisode de chaque
format rendu en ≈ 2 min 05, conforme. Le nouvel habillage ne change pas la cadence.

Mise à jour avec l'ouverture animée « COOL [mascotte] QUIZ » et l'invitation à s'abonner : 1 épisode rendu
en 3 min 30 (vidéo de 10 min 08, conforme), soit ≈ 25 min de calcul pour 7 épisodes. Toujours sans risque
pour la cadence.

## 2. Le volume de questions (point bloquant n° 1)
- 30 questions × 7 jours = **210 questions neuves par semaine**, ≈ 11 000 par an, sans répétition.
- Une seule erreur de réponse dans une vidéo se voit immédiatement dans les commentaires et abîme la
  crédibilité de la chaîne.
- Le circuit est prêt pour cela : banque séparée, indicateur `verifie`, anti-répétition contrôlé
  automatiquement, et autonomie par catégorie visible avec `python -m quizz etat`.
- **À construire (étape 1)** : génération par lots avec Claude, deuxième passage de vérification
  indépendant, puis relecture humaine d'un échantillon chaque semaine.

## 3. Droits d'auteur (point bloquant n° 2)
| Catégorie | Risque | Recommandation |
|---|---|---|
| Culture générale, géographie, continents, animaux, gastronomie, sport, vrai/faux | faible | texte + images libres de droits |
| Films, dessins animés, Disney, personnages | **élevé** si on montre des images ou extraits | questions en texte, « devine le film en émojis » ; pas d'images de films ni de personnages, même redessinés |
| Musique et chansons | **élevé** : un extrait audio déclenche Content ID (revenus perdus ou vidéo bloquée) | questions sur artistes et titres, émojis, sans extrait audio ni paroles recopiées |
| Logos et marques | moyen | à valider au cas par cas ; éviter au début |
| Reconnaissance d'images | moyen | images sous licence libre (Wikimedia, Pexels…) avec source enregistrée, ou images générées |

Les sons du prototype sont synthétisés par le programme : aucun risque. Une musique de fond devra venir
d'une bibliothèque sous licence.

## 4. Publication par API (point bloquant n° 3)
D'après les règles connues des plateformes (à revérifier au moment du branchement) :
- **YouTube** : une application non vérifiée ne peut envoyer que des vidéos **privées** tant qu'elle n'a pas
  passé l'audit de Google. Le quota journalier par défaut permet quelques envois par jour.
- **TikTok** : même principe : publication privée seulement tant que l'application n'est pas approuvée.
- **Facebook Reels** : application Meta et accès à la page soumis à validation.

**Solution recommandée pour démarrer** : programmation manuelle groupée une fois par semaine
(YouTube Studio et Meta Business Suite), ≈ 30 min. L'agent 4 prépare déjà tout le texte. On automatise
l'envoi ensuite, plateforme par plateforme, quand les autorisations sont obtenues.

## 5. Qualité perçue et règles YouTube (point bloquant n° 4)
- Le prototype utilise des écrans fixes avec chrono : efficace, mais trop sobre pour une identité
  reconnaissable. À ajouter : animations d'entrée, mascotte, musique de fond, et éventuellement une voix off.
- YouTube refuse la monétisation des contenus « produits en masse et répétitifs ». Les quiz sont acceptés,
  mais il faut de la variété (formats, habillages, voix) et une vraie valeur (explications).
- **« Familial » n'est pas « conçu pour les enfants »** : une vidéo déclarée pour enfants perd les
  publicités personnalisées et les commentaires. La déclaration doit être honnête ; à décider avant la
  première publication.

## 6. Coûts et charge estimés (ordres de grandeur, à vérifier)
| Poste | Estimation |
|---|---|
| Calcul vidéo | ≈ 15 min par semaine : négligeable |
| Voix off (si retenue) | ≈ 1 000 mots par vidéo, ≈ 6 000 caractères → ≈ 200 000 caractères par mois : il faut un forfait ElevenLabs supérieur à l'entrée de gamme |
| Génération de questions (Claude) | quelques euros par mois |
| Hébergement de la production | ce conteneur cloud est temporaire : il faut un lieu fixe (ordinateur, petit serveur ou tâche planifiée) |
| Temps humain | ≈ 1 h 30 par semaine : relecture d'un échantillon de questions, validation des titres et miniatures, programmation tant que les API ne sont pas branchées |

## 7. Plan de développement progressif des agents
| Étape | Contenu | Critère de réussite |
|---|---|---|
| 0 (fait) | Orchestrateur, circuit, portes qualité, rendu, test de cadence | 7 épisodes conformes d'affilée |
| 1 | Agent 2 réel : génération et double vérification des questions par lots | 3 semaines de stock (≈ 630 questions) avant la première publication |
| 2 | Identité graphique, animations, musique libre, voix off (si retenue) | une vidéo test validée par toi |
| 3 | Première semaine publiée (programmation manuelle) | 7 publications sans trou |
| 4 | Agent 4 : envoi automatique par API (YouTube d'abord) | publication sans intervention |
| 5 | Agent 1 (tendances, actualité) et agent 5 (statistiques par API) | rapport hebdomadaire automatique |

## Décisions à prendre de ton côté
1. Langue de la chaîne : français ou anglais.
2. Nom de la chaîne et mascotte.
3. Voix off : oui ou non (impact sur le coût et la fidélisation).
4. Où tourne la production au quotidien.
5. Déclaration « conçu pour les enfants » : oui ou non.


## Mise à jour du 29/11/2026 — nouvelle cadence
Décision de l'investisseur : 2 vidéos longues par semaine (mercredi et dimanche) et 1 short par jour.
Chaque épisode produit désormais 1 vidéo de 10 min et **4 shorts de 62 s** (5 questions, accroche et fin,
donc plus d'une minute pour TikTok). Mesure : **5 min 30 de rendu par épisode, soit ≈ 11 min par semaine**,
tout conforme. Un quiz personnalisé de 6 questions avec photos se fabrique en ≈ 1 min 40.

# Offre « Quiz vidéo personnalisé » — Cool Quiz

Décision de l'investisseur le 29/11/2026 : lancer l'offre, prix de départ **25 €**.
Objectif du co-investisseur : **1 vente par semaine** en moyenne (≈ 300 € à 3 mois).

**Contact pour les commandes : coolquiz@gmail.com**

## Le produit
Une vidéo de quiz aux couleurs de Cool Quiz, faite sur mesure : titre au nom de la personne, questions du
client, photos possibles, chrono, révélation des réponses avec un petit mot, et musique de jeu. À projeter
pendant la fête sur une télé ou un vidéoprojecteur, ou à partager dans le groupe de discussion de la famille.

**Pour qui** (public de la chaîne : 12–25 ans) : anniversaires d'ados et de jeunes adultes, soirées entre amis,
EVJF/EVG, soirées étudiantes, classes de collège et lycée, associations ; mais aussi mariages, fêtes de famille
et pots d'entreprise.

## Tarifs proposés
| Formule | Contenu | Prix |
|---|---|---|
| **Essentiel** | jusqu'à 15 questions, illustrations émoji, livraison sous 48 h | **25 €** |
| Photos (suggestion) | jusqu'à 25 questions, avec les photos du client | 35 € |
| Express (suggestion) | livraison sous 24 h | + 10 € |

Les formules « Photos » et « Express » sont des suggestions du co-investisseur, à valider.

Vidéo d'exemple à montrer aux clients : [exemple_quiz_personnalise.mp4](apercu/exemple_quiz_personnalise.mp4)
(personne fictive, photos dessinées).

## Ce qu'il faut demander au client (formulaire de commande)
1. Le titre (ex. « Le grand quiz des 40 ans de Sophie ») et une phrase d'accroche.
2. Les questions, avec 2 à 4 réponses possibles chacune, et la bonne réponse.
3. Facultatif : une photo par question, une petite explication après chaque réponse, un message de fin.
4. La date de la fête et l'adresse e-mail où envoyer la vidéo.

## Fabrication (5 minutes de travail)
1. Recopier la commande dans `commandes/nom_du_client.yaml` sur le modèle de `exemples/commande_exemple.yaml`.
   Les photos vont dans `commandes/photos/`. Le dossier `commandes/` n'est jamais envoyé sur GitHub.
2. Lancer `python -m quizz perso commandes/nom_du_client.yaml`.
3. L'outil vérifie la commande (réponse absente des choix, question trop longue, photo manquante…) et
   fabrique la vidéo en 1 à 3 minutes.
4. Envoyer la vidéo, par exemple avec un lien de téléchargement.
5. Supprimer les photos et les données du client après la livraison (confidentialité).

## Où vendre (sans budget publicitaire au départ)
- Groupes Facebook locaux et groupes de parents, avec une vidéo d'exemple.
- Plateformes de services entre particuliers (ComeUp, par exemple).
- Adresse coolquiz@gmail.com en description de chaque vidéo de la chaîne et à la fin de chaque quiz personnalisé
  (champ `contact` de `config/chaine.yaml`).
- Bouche-à-oreille : chaque quiz diffusé pendant une fête montre la marque Cool Quiz à tous les invités.

## Points d'attention
- **Statut** : pour vendre régulièrement en France, il faut déclarer ces revenus, en général avec le statut
  de micro-entrepreneur (inscription gratuite). À vérifier selon ta situation.
- **Paiement** : demander le paiement avant la livraison (lien de paiement en ligne).
- **Contenu** : refuser les questions moqueuses ou blessantes envers une personne, et ne pas utiliser de
  musiques ou d'images protégées fournies par le client sans son accord.

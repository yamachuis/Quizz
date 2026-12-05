# Passation — 5 décembre 2026

Résumé pour reprendre le travail dans une nouvelle conversation.

## 1. Le problème du nom « Cool Quiz »

- **Le 29 novembre**, la vérification du nom s'est faite par recherche web seulement : l'accès à YouTube
  était bloqué depuis l'environnement. Conclusion donnée à l'époque : « aucune chaîne Cool Quiz trouvée ».
  **C'était faux.**
- **Le 5 décembre**, une recherche « @coolquiz » dans l'app YouTube montre au moins 4 chaînes « Cool Quiz » :
  - @CoolQuiz : logo cerveau orange, 1 abonné, 1 vidéo. **C'est peut-être la chaîne de l'utilisateur**, avec
    l'ancienne photo encore en cache dans la recherche. À confirmer.
  - @CoolQuiz-n9c : guépard, 4 abonnés, 17 vidéos.
  - @CoolQuiz77 : requin « Quiz Time », 309 abonnés, 5 vidéos.
  - une 4ᵉ avec un logo rose « COOL ».
- **À décider :**
  - Si @CoolQuiz est bien la chaîne de l'utilisateur : garder le nom et l'identifiant.
    Ajouter « | Cool Quiz » à la fin des titres et dans les tags.
  - Sinon : se distinguer tout de suite, avec l'identifiant **@CoolQuizFR** et peut-être le nom
    « Cool Quiz FR ». Il faudra alors mettre à jour le logo, la bannière, les descriptions et `config/chaine.yaml`.
- **Leçon :** une recherche web qui ne trouve rien ne prouve pas qu'un nom est libre.
  Il faut toujours vérifier dans YouTube lui-même.

## 2. Le lancement

| Vidéo | État |
|---|---|
| Lancement, culture générale, 36 questions, 11:42 | **En ligne et publique.** Titre actuel : « Cool quiz culture générale ✅ ». **La description collée est la mauvaise** (celle des 30 questions rares) : il faut la remplacer par la bonne, avec les chapitres 00:07, 03:55, 08:02 et 11:31. Il faut aussi ajouter la miniature `out/culture_12min/miniature_lancement.jpg` (crayon en haut à gauche de l'image dans « Modifier la vidéo »). Nouveau titre conseillé : « QUIZ CULTURE GÉNÉRALE 🧠 36 questions pour tester ton niveau \| Cool Quiz ». |
| Culture générale, questions rares, 30 questions | Prête : `out/2026-12-04-culture_generale/` (vidéo 1080p, 4 Shorts, miniature). Pas encore publiée. |
| **QUIZ RÉBUS 🧠 Tu trouves combien de mots sur 30 ?** | Voix Hugo faite (1 102 crédits). Vidéo et Shorts montés dans `out/2026-12-09-rebus_emojis/`. Difficulté croissante. Publication conseillée : **dimanche 6 décembre à 10h**. |
| Quiz de Noël, 5-9 ans | Script validé (`docs/scripts/script_2026-12-06_noel.md`), voix pas encore faite (environ 3 000 crédits, **accord à demander**). |

## 3. Points ouverts

- **Transfert des fichiers vers le téléphone :** le bouton « Enregistrer » n'apparaît pas sur les fichiers
  envoyés. Pistes possibles :
  - un lien de téléchargement via vidIQ (gratuit) ;
  - une page web pour les miniatures (appui long pour enregistrer).
- **Public 5-10 / 11-16 ans :** la répartition proposée par Grow attend une validation
  (`docs/investissement/2026-12-03_grow_public_enfants.md`).
  - Vidéos déclarées « conçues pour les enfants » : Noël, rébus, animaux.
  - Les autres catégories ne sont pas déclarées.
- **Banques de questions vides :** continents, animaux, films, foot, vrai ou faux, Noël 2, Nouvel An.
- **Crédits ElevenLabs :** il en reste environ 114 000. Règle : toujours demander l'accord avant d'en utiliser,
  en donnant le coût estimé.
- **Branche Git :** `claude/sharp-brahmagupta-zwuzxf`. Les vidéos (`out/`) ne sont pas dans Git.
- **Sauvegardes dans Git :** voix Hugo + bornes dans `assets/voix/` (à recopier dans `out/voix/`), miniatures dans `assets/miniatures/`, scripts de rendu dans `scripts/`. Les vidéos se re-fabriquent sans nouveaux crédits (environ 7 min chacune).

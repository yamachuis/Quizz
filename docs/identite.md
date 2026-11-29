# Identité visuelle — Wizzigo (proposition)

Références fournies le 29/11/2026 : voir `docs/inspiration/`.

| Élément | Choix |
|---|---|
| Nom | **Wizzigo** (proposition, à confirmer) — slogan « Le quiz pour toute la famille ! » |
| Fond | orange clair au centre (`#FFB02E`) → orange foncé sur les bords (`#F25C05`), rayons de soleil |
| Contours et texte | violet (`#4C1D70`) et violet très foncé (`#2D1248`) |
| Cadres des réponses | blanc, bordure jaune (`#FFCD28`) ; lettres A rose, B bleu, C vert, D violet |
| Niveaux | Facile vert, Moyen orange, Difficile rouge, avec barre de progression à 3 points |
| Police | Baloo 2 (licence libre OFL), arrondie et très lisible, y compris pour les lettres seules |
| Mascotte | personnage orange au casque violet, gants blancs, baskets « W » |
| Illustrations | émojis Noto (licence libre) : aucun risque de droits d'auteur |
| Miniatures | bandeau rouge en haut (texte blanc + mot clé jaune), fond orange, élément central (lettres à trous ou 3 émojis) |
| Badge de catégorie | culture générale bleu, films rose, énigmes violet, musique rouge, intrus vert, continents turquoise, famille violet |

Formats disponibles dans le moteur de rendu :
- **QCM** : question, illustration, 4 réponses, chrono 10 s, révélation avec explication.
- **Devine le mot** : lettres à trous (ex. B _ N _ N _), chrono, révélation des lettres et de l'émoji.

Mascotte : le personnage de la proposition Wizzigo, détouré automatiquement
(`outils/detourer_mascotte.py` → `assets/mascotte/wizzigo.png`). Elle apparaît sur l'intro et la conclusion
(à gauche), les transitions de niveau (à droite) et les miniatures (en bas à droite).

À venir : poses supplémentaires de la mascotte (surprise, réflexion, victoire), animations, musique de fond.

# Identité visuelle — Cool Quiz

Références fournies le 29/11/2026 : voir `docs/inspiration/`.

| Élément | Choix |
|---|---|
| Public | **12–25 ans** (décidé le 30/11/2026) : chaîne non déclarée « pour enfants », commentaires et cloche actifs |
| Nom | **Cool Quiz** (choisi le 29/11/2026 ; « Cool » en blanc, « Quiz » en jaune) — slogan « Le quiz pour toute la famille ! » |
| Fond | orange clair au centre (`#FFB02E`) → orange foncé sur les bords (`#F25C05`), rayons de soleil |
| Contours et texte | violet (`#4C1D70`) et violet très foncé (`#2D1248`) |
| Cadres des réponses | blanc, bordure jaune (`#FFCD28`) ; lettres A rose, B bleu, C vert, D violet |
| Niveaux | Facile vert, Moyen orange, Difficile rouge, avec barre de progression à 3 points |
| Police | Baloo 2 (licence libre OFL), arrondie et très lisible, y compris pour les lettres seules |
| Mascotte | personnage orange au casque violet, gants blancs, baskets « W » |
| Illustrations | émojis Noto (licence libre) : aucun risque de droits d'auteur |
| Miniatures | bandeau rouge en haut (texte blanc + mot clé jaune), fond orange, élément central (lettres à trous ou 3 émojis) |
| Badge de catégorie | culture générale bleu, films rose, énigmes violet, musique rouge, intrus vert, continents turquoise, famille violet |

Formats disponibles dans le moteur de rendu (le rébus émojis est ajouté le 02/12/2026) :
- **Devine le mot en émojis** (rébus) : 1 à 4 émojis ou textes (ex. 🍎 + 2 + 🥖), chrono, réponse dans un bandeau vert
  avec l'explication. Exemple : [echantillon_rebus_short.mp4](apercu/echantillon_rebus_short.mp4).
- **QCM** : question, illustration, 4 réponses, chrono 10 s, révélation avec explication.
- **Devine le mot** : lettres à trous (ex. B _ N _ N _), chrono, révélation des lettres et de l'émoji.

Mascotte : le personnage de la proposition initiale (porte encore un « W » sur le casque et les baskets), détouré automatiquement
(`outils/detourer_mascotte.py` → `assets/mascotte/wizzigo.png`). Elle apparaît sur l'intro et la conclusion
(à gauche), les transitions de niveau (à droite) et les miniatures (en bas à droite).

À venir : poses supplémentaires de la mascotte (surprise, réflexion, victoire), animations, musique de fond.

## Intro de chaque vidéo (5 s, demandée le 30/11/2026)
Texte voulu : « Bienvenue sur Cool Quiz ! N'oublie pas de t'abonner en bas de cette vidéo pour de nouveaux
quiz fun. Connais-tu bien la géographie ? On y va ! »

Lu à voix haute, ce texte dure ≈ 8 à 9 s : pour tenir en 5 s, il est affiché en texte animé, en trois temps.
1. **Bienvenue sur COOL [mascotte] QUIZ** (≈ 1,7 s) : les mots claquent depuis les côtés, la mascotte surgit.
2. **N'oublie pas de t'abonner !** (≈ 1,6 s) : bouton « S'ABONNER » qui pulse puis passe à « ABONNÉ »,
   flèche vers le bas (le bouton d'abonnement est sous la vidéo), « pour de nouveaux quiz fun ! ».
3. **Accroche du thème puis ON Y VA !** (≈ 1,7 s) : la phrase change selon la catégorie (champ `accroche`
   de `config/chaine.yaml`, ex. « Connais-tu bien la géographie ? »).

**Gimmick de la chaîne (30/11/2026)** : la couronne tombe en tournant sur elle-même et se pose sur « QUIZ »,
refait un tour avec un « bling », puis tourne au-dessus de « ON Y VA ! ».

Effets : zoom, secousse et flash à chaque impact, fond à rayons qui tourne, boucle musicale rythmée
synthétisée (ou une musique libre de droits fournie via `musique_intro`). Aucune voix ElevenLabs utilisée.

Aperçu : [intro_5s.mp4](apercu/intro_5s.mp4)

## Fin des vidéos (30/11/2026)
Seulement deux appels : « Clique ici pour ton prochain défi ! » et « Abonne-toi ! », avec le logo Cool Quiz et la
mascotte sur le côté. Mode d'emploi YouTube (écran de fin cliquable et filigrane) : [youtube_ecran_de_fin.md](youtube_ecran_de_fin.md).

## Évolution du 30/11/2026 (références fournies : écrans de type « grande chaîne de quiz »)
- **Plus de mascotte** : la **couronne qui tourne** sert d'emblème entre COOL et QUIZ.
- **Fond animé** (version 2, après retour de l'investisseur) : 4 styles qui alternent toutes les 5 s avec un flash —
  rayons rapides, rayures diagonales, cercles qui s'agrandissent, formes qui rebondissent et tremblent — et
  4 couleurs qui alternent (la couleur de la catégorie et trois variantes). Motif de lettres flottantes supprimé ;
  **couleur de départ selon la catégorie**
  (culture générale bleu, énigmes rouge, films rose, continents turquoise, intrus vert, musique violet, famille orange).
- **Sous-titres** dans l'intro (texte de la voix off) et **logo vertical « COOL QUIZ »** sur les côtés des questions.
- **Écran de fin** : seulement **2 carrés** pour les prochaines vidéos (éléments « Vidéo » de YouTube), logo sur le côté ;
  la voix dira « Clique sur ta prochaine vidéo et n'oublie pas de t'abonner ! ».
- **Voix off** proposée : « Hugo – Punchy French Creator » (ElevenLabs, jeune homme, français). Pas encore générée :
  en attente de l'accord de l'investisseur sur les crédits.

Échantillons : [mini-vidéo](apercu/echantillon_video.mp4) · [short « Devine le mot »](apercu/echantillon_short.mp4)

## Musique (30/11/2026)
Choix de l'investisseur (02/12/2026) : **électro (2) et 8-bit (4) la plupart du temps**, pop (1) et trap (3) quand le
thème s'y prête. Réglage par catégorie : culture générale, films, continents → électro ; énigmes, intrus / émojis →
8-bit ; musique → trap ; grand quiz familial et quiz personnalisés → pop.

4 musiques synthétisées par le programme (libres de droits), réglables dans `config/chaine.yaml` (`musique` par catégorie) :
pop énergique, électro / house, trap / hip-hop, jeu vidéo 8-bit. Démonstration : [musiques_au_choix.mp4](apercu/musiques_au_choix.mp4).
La musique joue pendant tout le short (volume réglable) et pendant l'intro des vidéos longues.
Pour une qualité « studio », une vraie musique libre de droits peut être utilisée (`musique_intro`).

## Voix off (02/12/2026)
Voix choisie : **Hugo – Punchy French Creator** (ElevenLabs). Échantillon : [echantillon_voix_hugo.mp4](apercu/echantillon_voix_hugo.mp4)
(intro, 3 questions avec la réponse, fin). Coût mesuré : **498 crédits** pour ≈ 390 caractères, une seule version,
modèle eleven_flash_v2_5.
- Les phrases de l'intro sont accélérées de 15 % et les animations se calent sur la voix : l'intro dure ≈ 6,6 s
  (le texte complet ne tient pas en 5 s à l'oral).
- La voix lit chaque question au début, puis annonce la réponse à la révélation ; fin : « Clique sur ta prochaine
  vidéo et n'oublie pas de t'abonner ! ».
- La musique baisse sous la voix ; un limiteur doux évite la saturation.

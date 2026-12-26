# Paroles et anecdotes (site web)

## Suivi des syllabes horodatées · 1.69.1

Le panneau suit les repères de début et de fin du mot ou de la syllabe sans arrondir la position du lecteur.
Les mots horodatés de LRCLIB sont utilisés directement, même lorsque la réponse n’inclut pas de texte au
format LRC. Le fournisseur Better Lyrics conserve
les segments TTML imbriqués dans un mot lorsqu’ils sont horodatés, ordonnés et contenus dans ce mot.
L’option expérimentale cherche ces repères auprès de Better Lyrics. Quand seules les lignes sont horodatées,
le panneau suit leurs repères et n’estime plus les temps des mots. Les tests vérifient deux syllabes de
durées différentes, les limites à la milliseconde, la pause et le retour en arrière avec une horloge simulée.
Le site ne calcule pas ces repères à partir de la piste audio.

## Estimation des mots · de la 1.47 à la 1.69

La même case active le calcul dans le navigateur quand ni LRCLIB ni Better Lyrics ne fournissent de mots
horodatés. Dans `lyrics.js`, `estimateLyrics` répartit chaque ligne jusqu’à la suivante selon les groupes
de voyelles et la ponctuation. La durée du titre sert de borne finale. La cadence médiane limite les pauses
trop longues. La mention « Synchronisation estimée » distingue ce calcul du suivi fourni par les sources.
Aucune analyse audio. Les paroles sans horodatage restent inchangées. Décocher revient au suivi habituel.
`tests/e2e_lyrics.js` vérifie la pondération, les silences, la priorité des vrais temps et le retour aux lignes.

## Synchronisation enrichie expérimentale · 1.46

La case du panneau est décochée par défaut. Le navigateur mémorise le choix et ne recharge que les paroles.
Avec `better=1`, le service web consulte Better Lyrics si le résultat habituel ne contient aucun mot horodaté
et si l’album et la durée sont connus. Il transmet titre, artiste, album et durée en secondes, sans audio.
Le fournisseur `webapp/providers/betterlyrics.py` utilise PublicMetadata et un cache mémoire distinct.
Il convertit les segments TTML en LyricCue et TimedLyricLine. Les passages complexes restent synchronisés
à la ligne. Un refus, une panne ou un document sans mots exploitables laisse le résultat initial intact.
La source affichée indique le résultat retenu. La disponibilité dépend de l’édition et du cache du fournisseur.

Tests dans `test_betterlyrics.py`, `test_webapp_music.py` et `e2e_lyrics.js`. Les contrôles réels portent
sur la présence de temps exploitables, sans comparaison avec l’audio.

## Ce que ça fait
Bouton micro du lecteur ou touche L : panneau à droite **à la place du salon**. `GET /api/lyrics?artist=&title=&album=&duration=`
interroge LRCLIB (paroles synchronisées) puis lyrics.ovh, **sans passer par Subsonic** (décision : l'externe non essentiel
ne passe pas par Subsonic). Résultat gardé un jour. Paroles synchronisées : ligne chantée en surbrillance au milieu ;
paroles simples : défilement estimé.

**Coloration mot par mot (1.45)**. Quand LRCLIB fournit les temps de chaque mot, il s’allume à son passage
et reste coloré jusqu’à la fin de sa ligne. L’affichage suit l’horloge du lecteur en pause, à la reprise et après
un saut dans le morceau. Les débuts et fins indiqués permettent de suivre les voix qui se chevauchent et de
laisser les silences sans surbrillance. La coloration fonctionne dans le panneau latéral et dans les paroles
agrandies. Avec des temps à la ligne, la surbrillance commence à l’horodatage de la ligne. Les paroles simples
gardent leur défilement estimé.

**Mode karaoké (1.44)** : le bouton « Agrandir » du panneau l’étend depuis la droite sur toute la fenêtre,
au-dessus du lecteur. Navigation, page et anecdotes sont masquées ; les paroles s’affichent en grands caractères.
Le lecteur reste disponible, avec ses raccourcis et sa file. « Réduire » ou Échap rend le panneau à sa place,
en conservant les mêmes paroles, la lecture, les filtres, les sections ouvertes et le défilement de la page.
Échap ferme d’abord un éventuel dialogue ou la file avant de réduire le karaoké. Le bouton micro, L ou l’ouverture
du salon ferme les paroles et annule l’agrandissement ; la prochaine ouverture se fait dans le panneau habituel.
Le titre suivant conserve le mode karaoké. La ligne active est recentrée après le changement de dimensions,
sauf pendant la pause du suivi provoquée par un défilement manuel. La préférence de réduction des animations
est respectée. Les paroles simples gardent leur mention de défilement estimé.
Une vidéo officielle en cours reste visible en haut à droite ; son iframe n’est ni déplacée ni rechargée.
Ce mode remplit la fenêtre du site et conserve la barre du lecteur ; il ne demande pas le plein écran du navigateur.

**Titres YouTube (1.9.3, 11/11/2026)** : préparation des requêtes par la fonction pure
`lyrics_search_pairs`, séparée de l'envoi HTTP. Les métadonnées originales sont essayées en premier,
puis les variantes nettoyées, les crédits artiste/titre séparés par `;`, un tiret espacé ou `|` dans les deux
ordres, et le titre sans sous-titre final entre parenthèses ou crochets. Ainsi, « Destinée ; Guy Marchand »
de la chaîne AnyMusics retrouve Guy Marchand / Destinée, et « Delirium (Ma chérie je t'écris...) » retrouve
Delirium. Les titres affichés, la file et les favoris ne sont pas réécrits. `filter_lyrics_candidates`
écarte les autres artistes et titres voisins renvoyés par LRCLIB ; les comparaisons utilisent
`shared.text.normalize`. LRCLIB, lyrics.ovh, le choix par durée et le cache existants sont réutilisés.

**Anecdotes** (27/10/2026, comme sur le Pi) : cadre au-dessus des paroles, qui change toutes les 14 s (ou au clic) :
sortie de l'album (MusicBrainz), la chanson (Wikipédia), l'artiste (biographie Last.fm via Subsonic), photo Wikipédia.
`GET /api/facts?artist=&title=&album=&artistId=`, classe commune `FactsBuilder`, gardées un jour. Caché s'il n'y a rien. Photos : `upload.wikimedia.org` et `thumb.wikimedia.org` (hôte renvoyé par l'API Wikipédia depuis fin 2026 ; constaté le 31/10/2026) ajoutés à la politique de sécurité (`img-src`).

## Où
Le client `pimedia/shared/providers/lyrics.py` choisit l’enregistrement et utilise `lyricsfile.py` pour convertir
les données Lyricsfile 1.0 de LRCLIB en lignes et mots horodatés. En cas d’égalité de durée, il privilégie la
version mot par mot. Le service web `pimedia/webapp/lyrics.py` garde l’entité en cache et `controllers/lyrics.py`
la sérialise pour `/api/lyrics`. Un document illisible laisse le LRC disponible. L’édition Pi conserve sa réponse
historique par `pimedia/server/external.py`.

Le panneau, le suivi de l’horloge et le rendu sont dans `web-pc/static/js/lyrics.js`. La priorité d’Échap se
trouve dans `app.js`, les styles dans `static/css/layout.css` et `player.css`. Les anecdotes passent par
`pimedia/webapp/facts.py`, `controllers/facts.py` et `pimedia/shared/external.py`.

## Tests
`tests/test_lyrics.py` (fonctions pures, homonymes et titres voisins, priorité des métadonnées originales,
durée, repli lyrics.ovh), `tests/test_webapp_music.py` (HTTP et cache des deux cas Guy Marchand,
faux LRCLIB / lyrics.ovh, faux Wikipédia / MusicBrainz : `FakeInfoSites`), `tests/e2e_webapp.js`
(affichage des deux titres YouTube, paroles et parcours agrandir / Échap / retour au salon).
`tests/e2e_lyrics.js` couvre le panneau isolé : conservation du lecteur et des nœuds, priorité d’Échap, retour du
focus, fermeture, recentrage après transition, paroles simples, réduction des animations, changement de titre et
iframe vidéo inchangée. Les nouveaux tests ont été vus en échec avant l’implémentation.
Les cas ajoutés pour la 1.45 couvrent le choix de la version horodatée, le repli sur le LRC, la réponse JSON
mise en cache, le déclenchement de la couleur, les sauts, le silence horodaté et la pause.
Réponses publiques LRCLIB vérifiées le 11/11/2026 :
recherches originales vides, paroles synchronisées disponibles pour les deux titres courts avec Guy Marchand.

## N'existe pas / pas vérifié
- La coloration 1.45 est vérifiée avec des horodatages simulés. La précision sur un enregistrement réel reste à vérifier.
- Karaoké : contrôlé visuellement en navigateur sur le faux Subsonic (largeurs 1 280 et 390 px), sans lecture
  audio réelle ni appareil tactile physique. Le placement avec une vraie vidéo externe n’a pas été vérifié visuellement.
- Pas de saisie ni de correction manuelle des paroles ; pas d'autre source.
- Paroles simples : défilement estimé seulement (pas de synchronisation réelle).
- Pas de reconnaissance audio : les recherches restent fondées sur le titre et l'artiste ; un crédit absent
  des métadonnées et du titre YouTube ne peut pas être déduit.

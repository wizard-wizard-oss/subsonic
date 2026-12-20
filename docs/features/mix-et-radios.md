# Mix et radios (site web)

## Attente du serveur (1.65.3)

La génération d'un mix acoustique ou classique affiche un indicateur animé pendant la requête.
Dans la fenêtre de choix, l'indication couvre également le chargement des options. Si le mix acoustique
nécessite une analyse supplémentaire, le message indique cette étape puis la nouvelle requête. Le message
disparaît lorsque l'opération se termine ou qu'une nouvelle demande de lecture annule la génération acoustique.
Parcours de régression : `tests/e2e_acoustic_mix.js` et `tests/e2e_mix_playlist.js`.

## Priorité à la lecture et aux fondus (1.65.1)

Le lecteur précharge le flux suivant et suspend l'analyse du mix pendant le chargement, la recherche
de position et le fondu. Le morceau sortant garde son volume jusqu'à ce que le suivant soit en lecture.
Si le calage rythmique est incompatible, un fondu court sans changement de vitesse est préféré.
Le bouton Suivant peut aussi déclencher un fondu court. Si le nouveau flux tarde à démarrer, le lecteur
revient au chargement direct après une attente bornée à 1,5 seconde. L'analyse de la file reprend lorsque
le flux en cours est stable et suffisamment mis en mémoire tampon.

## Mix progressif enrichi à l'écoute (1.65)

Si le titre de référence n'a pas encore les mesures nécessaires, le navigateur réserve quelques
passages prioritaires, enregistre leur analyse V4 et relance le mix. Si les titres mesurés sont trop
peu nombreux, jusqu'à 24 signatures simples proches et d'artistes différents restent en réserve.
Le mix peut alors commencer par la référence, si elle a été demandée. Pendant la lecture, le client
enrichit les prochains titres incomplets puis les candidats en réserve. Le serveur tente d'insérer
chaque candidat mesuré à une position où sa progression, sa texture et ses deux transitions sont
compatibles, en conservant le titre en cours et le prochain. Les durées et la diversité restent
bornées ; une insertion peut être annulée. Les candidats incompatibles restent disponibles pour
d'autres usages grâce aux analyses enregistrées. Une nouvelle file ou un réordonnancement manuel
interrompt cet enrichissement de file ; les mesures déjà acquises sont conservées.

Depuis la 1.42.1, le mix et la radio parcourent les relations conservées à chacun des niveaux. Les fiches et
l'accueil continuent d'enrichir ce cache. Le rapprochement commence par les noms présents dans l'index local et
s'arrête dès qu'il y a assez de résultats. Quand les consultations Last.fm sont désactivées, les titres viennent des
albums locaux. Enregistrer un mix actualise la liste des playlists et ouvre la playlist créée.

Depuis la 1.42, les artistes proches utilisent le [cache commun conservé et complété](artistes-similaires.md) :
Last.fm importé en priorité, puis Deezer et les genres communs MusicBrainz. La fiche, l’accueil, les mix et
le radar relisent la même fonction ; les anciens passages ci-dessous décrivant une dépendance obligatoire à Last.fm
sont remplacés par ce fonctionnement.

## Ce que ça fait, de A à Z
- Page **Mix** (`#/mix`, lien dans le menu) : 4 mix rapides (au hasard, mes favoris, découverte, nouveautés) lancés d'un clic.
- **Créateur de mix** (porté du Pi) : artiste de départ (cherché, ou venu de la page artiste `#/mix/<id>`), styles de la
  bibliothèque regroupés avec leur nombre de titres, époques (décennies), 30/60/100 titres, favoris d'abord,
  profondeur des artistes proches, ordre chronologique. Boutons **Lancer le mix** et **Enregistrer en playlist** (droit `playlist` : nom
  proposé, playlist Subsonic créée).
- **Profondeur du créateur** (1.7.8) : choix exclusif de **1, 2, 3 ou 4 niveaux**, 4 par défaut. Niveau 1 : proches de
  l'artiste de départ ; niveau 2 : proches de ses proches, etc. La limite vaut pour l'écoute et l'enregistrement,
  et ne s'applique qu'à l'exploration depuis un artiste de départ. La recherche s'arrête plus tôt si elle a déjà assez
  d'artistes ou n'en trouve plus. Le choix reste valable pendant la création du mix ; ouvrir à nouveau la page
  rétablit 4. Le serveur valide un entier de 1 à 4 (`depth`) ; une ancienne page envoyant `wide` garde son comportement
  (false → 1, sinon 4). Depuis la 1.8.3, toutes les sources du créateur respectent le périmètre des artistes,
  les styles et les époques (voir ci-dessous).
- **Radio de l'artiste** (page artiste) : ses titres puis ceux des artistes proches (4 niveaux).
- **Radio de ce titre** (depuis la version 1.7.6) : bouton à l'icône d'ondes au bout des lignes des titres Subsonic
  (album, titres populaires, recherche, favoris et playlists). Le morceau choisi démarre, suivi des titres proches
  renvoyés par `/api/radio/song` ; la nouvelle sélection remplace la file. Sans suggestion Last.fm, le service existant
  essaie le même genre, puis des titres au hasard. Pas de bouton pour les titres d'ailleurs ni sans le droit `stream`.
  Le bouton est désactivé et marqué occupé pendant le chargement ; une erreur est expliquée sans changer la file
  ni la lecture en cours. Le double-clic sur ce bouton ne déclenche pas la lecture de la ligne d'album.
- Tout est calculé **par le serveur du site** (mêmes résultats pour tous) à partir de `getRandomSongs`, `getSimilarSongs2`,
  `getTopSongs`, `getArtistInfo2`, `getGenres` (Last.fm configuré dans Subsonic).

## Où
`pimedia/webapp/mixes.py`, `controllers/mixes.py` (`/api/mix`, `/api/mix/genres`, `/api/mix/build`, `/api/radio/song`,
`/api/radio/artist`) ; page : `web-pc/static/js/mix.js`, bouton radio dans `views.js`. Source d'origine côté Pi :
`web/static/js/mixes.js`, `mixbuilder.js`, `similar.js`.

## Tests
Correction **1.9.1 (déployée le 10/11/2026)** : les résultats de la recherche d'artistes peuvent maintenant désigner
directement un dossier. Le choix manuel utilise la même résolution vers `id3Id` que le départ depuis une fiche,
en conservant les styles et les autres réglages. Écoute et sauvegarde attendent cette résolution ; un dossier
sans identifiant musical laisse les actions bloquées avec l'erreur existante de sélection vide. Les réponses
d'une page quittée sont ignorées. `tests/e2e_webapp.js` vérifie un nom partiel sans accent, l'attente de la fiche,
puis l'envoi de l'identifiant musical (jamais du dossier) dans le mix.

Correction **1.8.3 (09/11/2026)** : avec un artiste de départ, seuls ses titres et ceux des artistes du graphe
borné par `depth` alimentent le créateur. Les titres populaires sont vérifiés par identifiant d’artiste, ou nom
normalisé lorsque l’identifiant manque ; les albums locaux complètent cette source sans Last.fm. Les artistes
absents de la bibliothèque (identifiant `-1`) sont ignorés. `getSimilarSongs2`, dont la profondeur interne n’est
pas contrôlée ici, et le tirage global ne participent plus à ce parcours. Sans artiste, le tirage par styles et
époques reste disponible. Sans style explicite, les genres renseignés des titres du départ servent de filtre ;
si aucun genre n’est renseigné, seul le périmètre d’artistes peut être garanti. Un style choisi remplace ce repère.
Les genres et décennies s’appliquent à toutes les sources ; les favoris restent aussi dans les artistes retenus.
Une sélection insuffisante reste courte. Les limites par artiste et l’espacement utilisent leur identifiant ou
le nom normalisé, pour éviter de traiter des variantes orthographiques comme des artistes distincts.
Depuis `#/mix/<id>`, écoute et sauvegarde attendent le chargement de cet artiste. Une erreur reste visible et
bloque les actions jusqu’au choix manuel d’un autre artiste ; elle ne lance plus un mix sans artiste par défaut.
Le formulaire garde l’identifiant musical `id3Id` renvoyé par la fiche, et non son identifiant de dossier.
Les deux actions sont verrouillées ensemble pendant une construction.

Régressions couvertes par les tests HTTP : départ « Raz Fresco X », suggestions et titres populaires pollués par
du rock/métal, arrêt à chaque profondeur, filtre automatique du style, styles et décennies explicites, favoris
sans rapport, artiste absent et lecture des albums locaux sans Last.fm. Le parcours jsdom couvre l’attente et
l’échec du départ depuis la fiche, puis la récupération par un choix manuel. Pas de vérification contre la
bibliothèque réelle de Raz Fresco X.
Validation : 617 tests Python et syntaxe JavaScript passent dans Docker sans réseau externe. Les quatre parcours
Pi passent ; le parcours PC passe intégralement après relance isolée, à la suite d’un dépassement de son attente
initiale de connexion lors du lancement global (les cas de mix y passaient déjà).
Déployée le 09/11/2026 sur `music2.foos.fr` : conteneur sain, HTTPS 200, version publique 1.8.3, les 202 fichiers
applicatifs identiques aux sources testées et textes/JavaScript servis conformes. Création de mix protégée,
base intègre au schéma 16 inchangé, sauvegarde cohérente et image précédente conservées. Recharger la page
(Cmd+Maj+R). Le mix réel de Raz Fresco X n’a pas été exécuté avec un compte de production.

Depuis la 1.7.9, les genres utilisent `shared.text.normalize`, comme les autres comparaisons de noms musicaux.
Les profondeurs et tailles sont définies une seule fois dans `mixes.py` ; `/api/mix/genres` transmet aussi les options
et leurs valeurs initiales à la page. Les décennies sont calculées jusqu’à la décennie courante à partir de celles de
la bibliothèque. La collecte des titres parcourt les niveaux demandés sans énumérer quatre listes en dur.
Vérification locale 1.7.9 : 531 tests Python et parcours jsdom PC passent ; le parcours modifie les options de la
réponse serveur pour vérifier qu’elles pilotent bien les choix et les valeurs initiales du formulaire. Non déployé.

`tests/test_webapp_music.py` (unitaires + HTTP, `FakeSubsonicFull`, dont validation de profondeur, compatibilité `wide`,
chaîne de cinq artistes vérifiant l'arrêt à chacun des quatre niveaux, radio d'un titre avec / sans Last.fm),
`tests/e2e_webapp.js` (mix rapide, créateur, choix exclusif et accessible des quatre profondeurs, transmission à l'écoute
et à l'enregistrement ; radio d'un titre : morceau de départ, voisins sans doublon,
chargement unique, erreur sans perdre la file, droit d'écoute et exclusion des titres d'ailleurs).
Vérifié sur music.foos.fr côté serveur (mix de 30 titres en 5,6 s, radio de 100 titres en 6,1 s).
Profondeur 1.7.8 vérifiée dans Docker le 07/11/2026 : 52 tests Python ciblés (`test_webapp_music`, `test_versions`),
syntaxe JavaScript du composant et du parcours, puis parcours jsdom PC complet, tous passent.
Validation finale avant déploiement : 525 tests Python et les cinq parcours jsdom passent dans l'image reconstruite.
Version 1.7.8 déployée le 07/11/2026 sur `music2.foos.fr` : santé HTTPS, numéro public, libellés et JavaScript servis
vérifiés ; les quatre fichiers du conteneur correspondent aux sources testées, intégrité de la base OK (schéma 15).

## N'existe pas / pas vérifié
- Le choix de profondeur 1.7.8 est déployé ; son parcours dans un navigateur connecté contre le vrai Last.fm reste
  à vérifier. La radio de l'artiste et le créateur de l'édition Pi gardent leur comportement actuel.
- Le bouton « Radio de ce titre » est déployé avec la version 1.7.7 le 07/11/2026 (HTTPS, version et fichiers servis vérifiés). Ses interactions sont vérifiées avec le faux Subsonic et jsdom, pas dans un navigateur connecté au serveur de production.
- Sans Last.fm : radio d'un titre → même style ; radio d'artiste → erreur `mix.no_lastfm`.
- Pas de mix sauvegardé « vivant » (une playlist enregistrée est figée).

## Mix acoustique expérimental (1.53)

Depuis Mix, choisir un titre déjà analysé et pondérer genre, esthétique sonore et construction musicale.
Le bouton de mix sur un titre privilégie le genre (4) et l’esthétique (5) à partir de la version 1.54. Le mix part dans la file du lecteur, où
l’enregistrement en playlist reste disponible. Voir [Analyse acoustique](analyse-acoustique.md).

Depuis la correction 1.56.2, le mix continue le classement après les titres inaccessibles au compte.

## Même ambiance (1.57)

Le lecteur affiche le lien **Même ambiance** sous le titre en cours. Dans les listes, le raccourci
musical reste visible sans survol. Il lance jusqu'à 30 titres par d'autres artistes, en privilégiant
le genre (poids 4) et la proximité de sonorités (poids 5). Une proximité cosinus minimale de 0,8
évite de remplir la file avec des titres trop éloignés. Les signatures des générations précédentes
restent utilisables. Le titre de départ et les titres du même artiste sont exclus de ce raccourci.
La file peut être enregistrée comme playlist avec la commande existante. Le mode à pondération
manuelle depuis Mix conserve son comportement. Tests : `test_acoustic_legacy.py`,
`e2e_player_controls.js`, `e2e_song_actions.js`, `e2e_acoustic_mix.js`.

## Profils acoustiques expérimentaux (1.60)

La page Mix et la fenêtre accessible par l'icône musicale d'un titre proposent trois profils.
Dans le lecteur, la commande Même ambiance reste directe et les points de suspension ouvrent cette fenêtre.
Le morceau choisi sert de référence aux calculs. La case « Commencer par le titre de référence »
permet de le retirer de la file générée. Un mix comporte jusqu'à 30 titres.

- **Découverte transgenre** : rapprochement de la texture, de la répétition, des graves, de la pulsation,
  de la construction et des scores d'ambiance, avec changement progressif de famille de genre.
- **Tempo et énergie progressifs** : sélection dans la famille musicale de départ et ordonnancement par
  pulsation estimée, avec des objectifs de continuité sonore et de montée d'énergie.
- **Montée en puissance** : même socle, avec une progression principale de l'énergie acoustique.

Les paramètres sont définis côté serveur dans `acoustic/presets.py`, avec des surcharges par famille musicale.
La requête `POST /api/acoustic/mix` accepte `{song, preset, includeReference}`. Les profils et leurs
paramètres sont réutilisables indépendamment du genre. Les options publiques donnent les noms des profils.
Le moteur balaie les signatures disponibles par pages et examine les passages détaillés des meilleurs
candidats (limite interne ajustable). Il utilise au plus trois passages représentatifs par candidat.
Les profils progressifs nécessitent une mesure exploitable du critère de départ. Le transgenre utilise
les signatures précédentes en complément si les mesures détaillées manquent.

Le profil de tempo retourne des plans de transition pour les paires successives. Le lecteur Web combine
deux flux Subsonic et applique un fondu à puissance constante. Lorsque les attaques estimées en fin et début
de titre sont suffisamment régulières, le plan prévoit le début du fondu, un décalage d'entrée et une faible
adaptation de la vitesse. Les transitions simples restent possibles lorsque la pulsation ne permet pas
ce calage. Si deux pulsations marquées sont incompatibles, les titres se suivent sans chevauchement.
Le navigateur reprend la lecture normale si le deuxième flux échoue. Le plan est lié aux deux titres :
un changement de file, un saut manuel ou une répétition du titre peuvent annuler le fondu.
Les fichiers et le tempo natif sont conservés. Une playlist enregistrée contient les titres dans l'ordre.

Tests : `test_acoustic_presets.py`, `e2e_acoustic_mix.js`, `e2e_song_actions.js`,
`e2e_player_controls.js`. Les tempos et calages reposent sur des extraits de cinq secondes ;
l'écoute réelle, les volumes et la synchronisation selon les navigateurs restent à évaluer.

## Sélection progressive, diversité et affinage rythmique (1.62)

Les trois profils prédéfinis privilégient un artiste distinct pour chaque morceau, y compris les
deux modes progressifs. La présélection réserve des places aux profils détaillés et aux autres
familles dans le transgenre. Le parcours SQLite par identifiant utilise la clé primaire
(`storage/acoustic.py`), évitant un tri complet à chaque page. Les variantes normalisées des genres
composés sont retrouvées par le classement commun des familles.
Le raccourci Même ambiance utilise en plus la construction temporelle lorsqu'elle est disponible,
et ne sélectionne qu'un morceau par artiste. Les anciennes signatures restent utilisables.

`acoustic/selection.py` conserve plusieurs chemins compatibles à chaque étape, avec coût de
transition, diversification des artistes et progression du critère choisi. Un morceau de référence
sans genre renseigné peut tout de même guider une sélection acoustique. La montée en puissance
combine niveau RMS, attaques, graves et entropie spectrale. Les deux modes progressifs limitent
les écarts de brillance et de scores d'ambiance autour de la référence. Les paramètres restent
définis dans `acoustic/presets.py`.
Les profils progressifs visent une durée minimale de 75 minutes et peuvent s'étendre à 120 minutes
si le réservoir de titres compatibles le permet. Ils exigent une progression acoustique minimale
et privilégient une trajectoire ascendante en fonction de la durée. Pour la montée d'intensité,
la pulsation peut varier autour du tempo de départ ; une pénalité souple s'applique au-delà de
la fenêtre initiale de 10 BPM.

Les trois profils transmettent des plans de fondu. Le point d'entrée peut utiliser un passage
mesuré plus tard dans le titre suivant. Les plans sont conservés dans la copie locale de la file ;
le lecteur tient compte de la durée réelle du flux lorsqu'une transition doit être recalée.
Après un calage, l'ajustement de vitesse revient progressivement au tempo d'origine (8 secondes
par défaut), avec conservation de la hauteur lorsque le navigateur le permet.
Environ 20 à 45 secondes avant une transition non alignée, le lecteur peut demander un affinage
par `POST /api/acoustic/transition`. Le serveur décode au plus 12 secondes de chaque fichier local
autorisé (mono à 8 kHz, FFmpeg), calcule l'enveloppe et la pulsation, puis renvoie un plan uniquement
si le calage est exploitable. Un seul calcul de paire a lieu simultanément et les enveloppes
sont mises en cache. Aucun flux Subsonic d'analyse ni scrobble n'est déclenché. Aucun passage V4
n'est écrasé et une transition préparée reste utilisable si l'affinage échoue.

Tests : `test_acoustic_presets.py`, `test_acoustic_cues.py`, parcours du lecteur, du mix
et de persistance de la file. Les mesures d'intensité restent à calibrer par écoute humaine.

## Priorité à la signature sonore (1.63)

Le raccourci Même ambiance sélectionne selon la proximité des signatures disponibles
(cosinus d'au moins 0,88, pondérations de texture 5 et construction 2), sans filtrer par le genre ID3.
La construction complète les signatures détaillées et le classement conserve la diversité des artistes.
Les profils progressifs utilisent les passages déjà analysés pour mesurer l'intensité et la pulsation.
La famille musicale est estimée à partir des sorties MusiCNN suffisamment distinctes, sans dépendre
du genre des fichiers. Les écarts de spectre, brillance, ambiance et présence vocale limitent les ruptures.
La durée est contrôlée également après résolution des métadonnées actuelles des titres dans Subsonic.
La fenêtre de choix reste ouverte lorsqu'un morceau de référence n'a pas encore l'analyse requise.
Le titre « Marsch » de Spitzer disposait d'une signature simple lors du diagnostic ; « Grec » de
Sébastien Tellier était absent de l'index acoustique utilisable. La cause exacte de la file observée
de 41 titres n'a donc pas été reproduite avec le sélecteur progressif de la 1.62.

## Préparation des transitions dans le navigateur (1.64)

Le lecteur prépare successivement les deux prochaines paires pendant l'écoute d'un mix. La route
`POST /api/acoustic/transition` accepte `client: true` et renvoie deux courts extraits mono PCM, les
paramètres de calage et les signatures disponibles. Le serveur autorise et extrait les passages
locaux avec FFmpeg, sans calculer leur pulsation et sans compter une écoute technique. Le worker
Web dédié (`transition-worker.js`) réutilise le calcul d'enveloppe de l'analyse acoustique ; il estime
la périodicité des attaques, la phase et la vitesse d'adaptation, puis propose une durée de fondu
en nombre de temps. La route précédente reste utilisable par les anciennes pages.

Le premier examen couvre au plus 12 secondes de chaque titre. Si nécessaire, les passages V4 situés
au début du titre suivant sont comparés à la dernière signature détaillée du titre courant. Le
second examen sélectionne une fenêtre centrée sur la position acoustique retenue (30 secondes,
ou 60 autour d'un passage plus éloigné ou sur les titres longs). La recherche est limitée aux deux
premières minutes et au premier quart du titre suivant. Aucune analyse exhaustive du titre n'est
nécessaire. Lorsqu'une paire est clairement incompatible, le lecteur renonce à son chevauchement
et examine le titre suivant de la file ; un retrait intervient seulement si la nouvelle paire est
calée et sa signature compatible. La commande Annuler permet de restaurer le titre écarté.

Tests ciblés : `test_acoustic_cues.py` et `e2e_player_controls.js`, y compris un calcul de pulsation
sur PCM synthétique, les points d'entrée au-delà de l'introduction et le retrait annulable. L'écoute
musicale réelle reste nécessaire pour évaluer la sélection des phrases et le rendu des fondus.

## Pistes pour le calage des fondus

Les travaux de Flexer et al. (ISMIR 2008) proposent une trajectoire entre deux titres à partir de
la seule similarité acoustique. [Playlist Generation Using Start and End Songs](https://archives.ismir.net/ismir2008/paper/000143.pdf).

Le système DnB AutoDJ (Vande Veire et De Bie, 2018) combine détection des temps et débuts de mesures,
choix de points d'entrée et de sortie, similitude des attaques rythmiques et limitation des voix
superposées. Il est conçu pour la drum and bass ; les méthodes doivent être évaluées dans les autres
styles. [From raw audio to a seamless mix](https://link.springer.com/article/10.1186/s13636-018-0134-8).

Une première piste légère pour notre affinage à la volée est la mesure des temps avec aubio, à
comparer à la pulsation calculée actuellement sur les enveloppes RMS et aux contraintes des extraits
courts. [Documentation aubio](https://aubio.org/manual/latest/py_analysis.html).

## Retours d'écoute envisagés

Une action dans le lecteur d'un mix acoustique pourrait signaler la transition du titre précédent
au titre en cours. Les motifs envisagés sont le tempo ou le calage, l'intensité, les sonorités,
l'ambiance, le fondu et le rapprochement musical jugé hors sujet. Le profil de mix et les deux
titres permettraient de retrouver les conditions du rapprochement lors de la calibration.
Le rejet global d'un rapprochement transgenre doit être interprété en tenant compte du profil
de découverte choisi et de la diversité des goûts. Une appréciation « rapprochement inattendu
mais réussi » pourrait documenter les ponts entre genres qui plaisent à l'écoute.
Les retours sur le calage ou la progression
pourraient servir à calibrer les mesures correspondantes. Ces catégories restent à définir
après les premiers essais d'écoute ; aucun ajustement automatique des paramètres n'est prévu
à ce stade.

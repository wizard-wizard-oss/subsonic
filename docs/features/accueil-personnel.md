# Accueil personnel du site · 1.25

Depuis la 1.63, l'encart acoustique explique d'abord comment contribuer en laissant un onglet ouvert
en arrière-plan. La progression et le classement des cinq comptes ayant terminé le plus d'analyses
approfondies restent visibles lorsque le détail du message est replié. Le classement provient de la
même requête `/api/acoustic/coverage` ; les comptes sont crédités de leur travail déjà attribué,
sans compter une analyse inachevée ni inventer d'attribution pour les signatures anciennes.

Depuis la 1.42, les artistes proches utilisent le [cache commun conservé et complété](artistes-similaires.md) :
Last.fm importé en priorité, puis Deezer et les genres communs MusicBrainz. La fiche, l’accueil, les mix et
le radar relisent la même fonction ; les anciens passages ci-dessous décrivant une dépendance obligatoire à Last.fm
sont remplacés par ce fonctionnement.

Sur ordinateur, l’accueil présente la reprise de la file puis une grande rangée défilante par thème : recommandations
reçues, albums écoutés personnellement sur le site, sélections personnelles par album et par grand style, sorties de la semaine, derniers ajouts et compilations au hasard.
Les écrans tactiles sans survol jusqu’à 1100 px conservent la disposition mobile ; une fenêtre étroite sur ordinateur
garde le menu du bureau. IBM Plex Mono et le choix du thème s’appliquent à tout le site.

## Navigation et présentation

Le bouton ☰ replie le menu de gauche. Il réunit Accueil, Bibliothèque (la page Albums existante), Favoris,
À écouter (onglet des marque-pages), Créer un mix, Webzines, Sorties et Envoyer un album selon les droits.
Les playlists existantes restent en dessous, avec leurs filtres, création, import et glisser-déposer.
Compilations apparaît dans les filtres de la page Bibliothèque, juste après Nouveaux, à partir des dossiers épinglés
existants. Un échec de chargement propose de réessayer sur place. La liste permanente des artistes disparaît sur
ordinateur ; les recherches et fiches restent disponibles.

La barre du haut conserve la recherche et le salon, fermé à chaque activation du bureau. Le bouton point
d'interrogation ouvre la page Help existante. Les réglages, raccourcis et versions
se trouvent dans le menu du compte. La recherche mesure au plus 480 px, avec une hauteur de 42 px et des bords arrondis.
Les adaptateurs déplacent puis rendent les mêmes nœuds lors des changements de disposition.

Depuis la 1.29, le sous-marin est décoratif entre ☰ et le libellé Musique, lui aussi non cliquable.
Les accents verts sont retirés :
les fonds actifs et les survols utilisent la marque `#220022`, les textes et les indicateurs une teinte lisible
de cette même couleur selon le thème. Les couleurs de danger et de notation conservent leur rôle.

Chaque rangée se parcourt au doigt ou au pavé tactile, avec inertie native et défilement fluide ; ses flèches restent
disponibles. L’historique et le radar chargent la page suivante à leur extrémité. Les pochettes mesurent de 150 à 180 px,
sans cadre autour des titres et artistes. Les titres des rangées ouvrent leur page, sans bouton « Tout voir ».
Une erreur se réessaie dans la seule rangée concernée. La reprise suit le lecteur et sa file restaurée, sans lancer
la lecture à l’ouverture. Les recommandations viennent en première rangée après la reprise, uniquement si elles
existent, avec « Conseillé par… ». Leurs commentaires restent sur la page complète. Cet aperçu reprend le cache
À écouter et ne marque rien comme lu. Les sorties utilisent les mêmes appels et cartes `WeeklyRadar` que la page Sorties.

Dans les tableaux de morceaux, le bouton de lecture est toujours visible à gauche du numéro : `▶ 1 Titre`.
Sa colonne reste disponible si le compte masque les numéros de piste.

IBM Plex Mono est servie localement en WOFF2, avec sa licence SIL dans `static/fonts/ibm-plex-mono/`.
Le texte courant utilise la graisse 400 et les titres la graisse 500.
Source : [Google Fonts, IBM Plex Mono](https://github.com/google/fonts/tree/main/ofl/ibmplexmono).
Le thème initial est sombre pour tous les comptes, indépendamment du système. Chacun peut choisir Clair ou Sombre
dans Réglages ou Mon compte ; le choix est conservé par le service de préférences existant. L’essai ne nécessite
aucune migration des préférences. Les boutons pleins utilisent `--button-bg: #220022` avec un texte clair ;
les couleurs de danger et les commandes transparentes gardent leur rôle.

## Sources de personnalisation

1. Les écoutes confirmées sur le site, propres au compte et à la bibliothèque Subsonic configurée.
2. En l’absence de référence encore accessible, le morceau courant de `getPlayQueue`.
3. Les favoris du compte réunis par le service `Favorites` (tags et dossiers, titres, albums, artistes).
4. Les albums attribués aux envois de ce compte, confirmés par leur chemin lu dans Subsonic.
5. Sans ces sources, les derniers ajouts déjà présentés par l’accueil.

La consultation de la file ne crée aucune écoute. Les titres à venir dans cette file ne sont pas considérés comme
écoutés. Les listes globales `recent` et `frequent` de Subsonic ne sont pas utilisées pour établir les goûts personnels.
Depuis la 1.30, quatre rangées reprennent `AlbumRail` et les cartes de pochettes existantes :

- Deux sélections partent d’albums de familles musicales différentes. Un autre sous-genre de metal ne suffit pas à
  créer la deuxième. Les proches sont lus par `Library.similar_artists` (Last.fm via Subsonic), avec un album par
  artiste local ; les albums du genre exact complètent la sélection. Aucun second client Last.fm n’est ajouté.
- Deux sélections réunissent les sous-genres des grandes familles préférées. Le classement compte les écoutes
  confirmées sur 90 jours, dans les 80 titres distincts les plus récemment écoutés ; les répétitions comptent.
  Les favoris départagent ou complètent ensuite, puis les envois. Un album n’est compté qu’une fois par source
  favoris/envois, même si plusieurs de ses titres sont favoris. La file en cours est un indice de dernier recours
  pour ce classement. Les tailles et limites vivent dans `personal_home/entities.py`.

Les favoris viennent de deux pages du service existant, avec au plus 80 références. Jusqu’à seize albums envoyés
sont lus dans le dépôt, filtrés par compte et racine musicale. Leur recherche puis leur chemin sont confirmés par
l’API Subsonic, sans lecture directe des fichiers ni déduction du genre à partir du nom d’un dossier.
Les familles sont définies une seule fois dans `personal_home/families.py`, affichées via les traductions et sans
modifier les tags. Les tags composites prennent leur première famille reconnue selon l’ordre de cette table.
Les genres inconnus peuvent servir à la sélection exacte, sans inventer une grande famille.

Les quatre rangées excluent leurs albums de départ et les albums déjà affichés dans une sélection précédente,
par identifiant ou artiste/titre normalisés. Chaque rangée garde au plus un album par artiste, reconnu par son
identifiant ou son nom normalisé. Les textes et pochettes d’origine sont conservés. Des artistes inconnus sans
identité commune ne sont pas fusionnés. Chaque requête parcourt au plus douze pages de source ; la navigation peut ensuite reprendre
à cette position pour poursuivre la rangée. Les familles alternent leurs sous-genres pour éviter qu’une seule niche occupe toute la rangée.
Une panne conserve les albums déjà trouvés. Le cache technique de lectures est bref et distingue les comptes.

Un compte sans historique utilise sa file, ses favoris ou ses envois avec un titre adapté (« Autour de votre écoute
en cours », « D’après vos favoris », « Autour de vos envois »). Aucun passage dans Mix n’est nécessaire. Une source
insuffisante donne moins de rangées ou de cartes, sans prétendre à une écoute ni ajouter des styles arbitraires.
La pagination des écoutes récentes conserve les rangées, leur position et leur défilement.
Les sorties de la semaine et les articles restent accessibles séparément par Sorties et Webzines ; leurs onglets
communs sont masqués sur ordinateur et conservés dans la disposition mobile. L’accueil ne crée aucun second fournisseur de sorties.

## Pagination et renouvellement · 1.32

Chaque lot contient jusqu’à douze albums. Arriver à l’extrémité d’une rangée, au pavé tactile ou avec la flèche,
charge le lot suivant sans reconstruire les autres rangées ni remplacer les cartes précédentes. La lecture
continue jusqu’à la fin des candidats disponibles. Les premières pages ne sont pas relues pour retrouver la suite.

`CandidatePages.page` est le parcours commun aux proches Last.fm, au complément par genre et aux grands styles.
Il reçoit des positions de sources, applique `AlbumSelection`, puis renvoie les albums et les positions suivantes.
Les positions sont transmises au navigateur et restent utilisables après un redémarrage du serveur ; aucune
session de navigation ni copie de tags n’est ajoutée en base. Les exclusions sont des clés opaques calculées par
le serveur avec la normalisation musicale commune. Le navigateur les conserve sans réimplémenter les comparaisons.
Les chargements des rangées sont sérialisés pour éviter les doublons après deux demandes simultanées.

Une génération quotidienne UTC, propre au compte, détermine le départ dans chaque sous-genre et l’ordre des albums.
Les pages d’une navigation gardent cette génération même quand le jour change ; la nouvelle génération est utilisée
au prochain chargement de l’accueil. « Autre sélection » renouvelle uniquement la rangée de style choisie, en évitant
les albums déjà proposés et en conservant les autres défilements. Si aucun autre album n’est disponible, les cartes
actuelles restent visibles avec une explication. Une recherche interrompue par sa borne peut être poursuivie.

L’API `POST /api/home/selection` demande la session et le CSRF habituels. Elle valide les positions, les clés et le
renouvellement avant toute lecture. Une panne conserve les cartes affichées et permet de réessayer au même endroit.
Le nombre de lectures par requête, la taille d’un lot et les bornes de transport sont définis côté serveur.
Tests : `test_home_selection_paging.py`, `test_personal_home_http.py`, `e2e_desktop_home.js` et
`e2e_home_suggestions.js` (95 albums accessibles, pagination au-delà de vingt, doublons, génération stable,
renouvellement, reprise après panne, CSRF, requêtes simultanées et conservation des rangées).

## Temps d’affichage · 1.37.1

Mesure en production avant la correction (compte le plus actif, 30/11/2026) : `GET /api/home/personal` prenait
9,1 s à froid et 2,6 s même juste après, pour 342 appels Subsonic. 7,1 s venaient des signaux de goût : 179
`getMusicDirectory` en série pour retrouver l’album ID3 de chaque album favori par dossier, `getStarred` (1,4 s),
80 `getSong` et 8 `search3` des envois, relus à chaque ouverture et recalculés en même temps par les compilations.
Les quatre rangées elles-mêmes coûtaient environ 0,35 s chacune ; les albums récents 0,2 s.

- Les albums récents (`/api/home/personal`) ne calculent plus les rangées : ils s’affichent aussitôt, et
  `GET /api/home/selections` arrive à part, rangées placées sous « Écoutés récemment ».
- 1.37.2 : les écoutes sont relues à chaque visite (base locale ; titres gardés un jour par `HomeCatalog.songs`,
  `SONG_SECONDS`) ; seuls favoris et envois restent gardés. Chaque écoute enregistrée (`ListeningHistory.on_record`)
  fait reconstruire le plan en arrière-plan (`HomeSelections.refresh`, ~0,6 s en prod) : au retour sur l’accueil, les
  rangées partent déjà de ce qui vient d’être écouté. En 1.37.1, une écoute n’y comptait qu’après dix minutes.
- 1.37.5 : départs par album (`personal_home/starts.py`) : les titres d’un même album sont regroupés, l’album prend
  le style le plus écouté de ses titres ; plusieurs artistes = compilation, sans artistes proches, titrée avec l’artiste
  de l’album (`HomeSelections._named`). Un départ qui ne donne rien laisse la place à l’album suivant (au plus
  `SEED_ATTEMPTS` lectures). Une rangée dont le style exact est épuisé avant `PAGE_SIZE` albums se complète avec les
  autres styles de la famille (`HomeCatalog._completed_by_family`), sans répéter un artiste. Cas réel : compilation
  « Northern Girls », titres en partie sans style ni artiste reconnu : rangée vide ou de 3 albums, changeant à chaque
  titre, devenue une rangée stable de 14 albums.
- 1.37.4 : « Écoutés récemment » lit les pages d’historique suivantes (au plus `RECENT_HISTORY_PAGES`, 8 × 12
  titres) jusqu’à douze albums différents ; avant, douze titres d’un même album remplissaient la page et la rangée
  n’affichait que lui.
- 1.37.3 : une lecture Subsonic ratée pendant le calcul (artistes proches, genres, pages d’un style) marque la page
  `AlbumPage.complete = False` et le plan `SelectionPlan.complete = False`. Un plan incomplet est servi une fois puis
  refait en arrière-plan dès la visite suivante, au lieu de rester dix minutes sans ses rangées (vu en prod juste après
  le déploiement de la 1.37.2, Subsonic saturé). Une rangée vide faute d’albums proches n’est pas un échec.
- Favoris et envois (`HomeSources`) et plan des rangées (`HomeSelections`) sont gardés par compte dans un `RefreshingCache`
  (`library/cache.py`) : frais 10 minutes (`TASTE_SECONDS`), puis servis tels quels pendant leur recalcul en
  arrière-plan, jusqu’à une semaine (`TASTE_KEEP_SECONDS`). Un seul calcul à la fois par compte : l’accueil et les
  compilations partagent les mêmes signaux. Le plan est reconstruit dès que les signaux ou le jour de rotation changent.
- Un favori ajouté ou retiré sur le site (`Favorites.on_change`) efface signaux et plan du compte ; les favoris changés
  dans une autre application sont pris en compte au renouvellement suivant.
- Premier calcul : écoutes, favoris et envois sont lus en même temps ; les dossiers des albums favoris sont résolus
  par quatre (`FOLDER_REQUESTS`) et leur identité ID3 est gardée un jour (`FOLDER_IDENTITY_SECONDS`, effacée après
  une écriture de tags).

Après correction (même compte, même serveur) : albums récents 0,2 s ; réouverture des rangées 0 s sans appel
Subsonic, compilations 0,2 s ; après un changement de favori 3,3 s. Le tout premier calcul après un redémarrage du
site reste d’environ 7,5 s : Subsonic sature ses deux cœurs, lire en parallèle n’y change presque rien.

## Compilations au hasard · 1.33

Dernière rangée de l’accueil ordinateur : vingt albums (`COMPILATION_COUNT`, douze en 1.33) tirés du dossier réglé par `COMPILATIONS_FOLDER`
(`Compilations` par défaut), cherché dans la liste des artistes du compte et comparé par `normalize`. Environ deux tiers
du tirage (`COMPILATION_STYLE_SHARE`) viennent des deux grandes familles du compte, calculées par `favorite_families`
sur les mêmes signaux que les sélections (écoutes, favoris, envois) ; le reste vient des autres familles, puis de ce qui
reste si le dossier est petit. Sans signal ou sans genre reconnu, le tirage est entièrement au hasard. Les familles d’un
compte sont gardées 10 minutes (`TASTE_SECONDS`) pour que ↻ reste rapide. Seules les compilations tirées
cherchent une pochette dans leurs disques (`Folders.fill_covers`).

Le bouton ↻ « D’autres compilations » (icône `refresh`) remplace uniquement les cartes de la rangée. Le titre ouvre le dossier entier
(`#/artist/<dossier>`). Sans dossier réglé ou présent pour le compte, la rangée reste cachée. Pas de rangée sur la
disposition mobile ; pas d’exclusion des albums déjà proposés par les autres rangées ni d’un tirage à l’autre.

Code : `personal_home/compilations.py`, entité `CompilationPick`, `GET /api/home/compilations` dans
`controllers/personal_home.py`, `Folders.child_albums` et `fill_covers`, rangée dans `desktop-home.js`.
Tests : `tests/test_home_compilations.py` (tirage, goûts, dossier absent, HTTP) et `tests/e2e_desktop_home.js`.

## Redécouvrir dans les grands styles · 1.35

Dans les rangées par grand style (`SelectionCursor` en mode `family`), chaque page de genre lue dans Subsonic est
triée par écoutes croissantes après la rotation du jour : les albums jamais écoutés passent devant, puis les moins
écoutés ; à écoutes égales, l’ordre du jour reste. Le compteur est celui de Subsonic, pour tout le serveur, pas par
compte (choix de l’utilisateur du 30/11/2026). Le tri se fait page par page (40 albums de la bibliothèque) : un album
jamais écouté d’une page lointaine ne remonte pas avant les albums écoutés des premières pages. Les rangées autour
d’un album (mode `related`) gardent l’ordre de la bibliothèque. Pas de requête supplémentaire : `plays` vient des listes
d’albums déjà lues (`Album.plays`, absent de `to_api`). Tests : `tests/test_home_catalog_selections.py`.

## Enregistrement

Le lecteur enregistre une écoute d’un titre de la bibliothèque après la moitié de sa durée (à partir de 30 secondes)
ou quatre minutes effectivement écoutées. Une avance rapide ne remplit pas ce seuil. Les limites sont définies côté
serveur dans `ListeningPolicy` et envoyées au navigateur par `/api/me`.

Le nouveau dépôt `storage/listening_history.py` conserve des événements, pas de copies des tags. Chaque événement
référence une cible `listening_targets`, son compte, la date et un identifiant de requête. Répéter une requête conserve
le même événement ; réécouter le morceau avec un autre identifiant crée un événement distinct.
La migration 32 ajoute la table et son index sans transformer les anciennes données. Aucune purge n’est activée.
La lecture regroupe les morceaux par leur dernière écoute, avec pagination par identifiant d’événement.

Le signalement à Subsonic conserve son fonctionnement et son droit `scrobble`. L’historique propre au site demande le
droit `stream`, la session et l’en-tête CSRF habituel. Les requêtes ne permettent pas de choisir un autre destinataire.

## Code et vérifications

- Entités et limites dans `personal_home/entities.py`, familles dans `families.py`, signaux dans `sources.py`,
  classement et choix des rangées dans `selections.py`, identités communes dans `selection.py` ; catalogue et
  assemblage dans le même paquet `webapp/personal_home/`.
- SQL dans `webapp/storage/listening_history.py`, migration dans `webapp/schema.py`.
- HTTP dans `controllers/personal_home.py` : `GET /api/home/personal?before=` (albums récents seuls),
  `GET /api/home/selections` (les quatre rangées), `POST /api/home/selection` et `POST /api/listening/history`.
- Affichage dans `desktop-home.js`, `album-rail.js`, `home-resume.js` ; cadre dans `desktop-navigation.js`
  et `css/desktop-layout.css`, suivi de l’écoute dans `player.js`. `mobile/bootstrap.js` choisit l’adaptateur.
- `library-shortcuts.js` réutilise les raccourcis chargés par `sidebar.js` et ses événements, sans second catalogue.
- Typographie dans `fonts.css` et `base.css` ; thèmes dans `preferences.py`, exposés par `/api/me`, appliqués
  dans `app.js` et proposés par `Dialogs.display`.
- Tests `test_personal_home.py`, `test_home_catalog.py`, `test_personal_home_http.py`, `e2e_personal_home.js`.
  Ils couvrent les replis, les favoris de différents types, les données supprimées, la pagination, les doublons,
  les comptes séparés, CSRF, le seuil de lecture, les réponses tardives et une migration depuis une base 30 remplie.
- `e2e_desktop_home.js`, `e2e_desktop_navigation.js`, `e2e_desktop_page.js` : composants et vraie page connectée,
  réutilisation du radar, reprise, pagination, changements de compte, menu, marque-pages, Webzines/Sorties,
  playlists, Help, thèmes, ressources de police et allers-retours mobile. `PreferencesTest` couvre le thème initial
  et le choix clair conservé pour un seul compte.
- `e2e_home_suggestions.js` et son serveur dédié vérifient la vraie page et l’API Subsonic paginée : deux familles,
  quatre rangées de douze artistes, des premières pages dominées par un seul artiste et aucun album répété.
- `test_home_catalog.py`, `test_home_catalog_selections.py`, `test_home_sources.py`, `test_home_selections.py` et
  les parcours HTTP couvrent les proches, les familles, les sources de goûts, les envois seuls, les bornes, les
  métadonnées incomplètes, les comptes séparés et la conservation des résultats pendant une panne.
- `e2e_desktop_breakpoint.js`, `e2e_library_shortcuts.js` et `e2e_song_actions.js` couvrent le choix tactile/bureau,
  Compilations dans les filtres et le bouton de lecture visible avant le numéro.

Validation historique de la préparation 1.25, le 28/11/2026 : 1046 tests Python et 19 parcours jsdom complets réussis avant les derniers ajustements
de présentation. Ces ajustements ont ensuite été vérifiés par les parcours ciblés et dans le navigateur local.
Les suites complètes ne sont pas relancées à la demande de l’utilisateur. Docker n’est pas démarré ; la commande
Compose n’a pas pu démarrer les tests. Aucun déploiement effectué.

## Limites actuelles

Validation de la 1.32 : 1 140 tests Python et 28 parcours jsdom passent dans Docker, puis 47 tests ciblés sur la
livraison exacte conservant le correctif RSS publié. La 1.32 est publiée par la PR 16 (`2f2892b`), image
`9db7a2d97142` : HTTPS, santé du service, 355 fichiers applicatifs et 91 scripts/styles vérifiés ; schéma 33 intègre.
Les contrôles réels en lecture seule atteignent 32/32 albums dans les grands styles du compte témoin et 33/36 dans
ceux du compte avec historique, avec une suite disponible. Le renouvellement fournit sept et onze nouveaux albums
sans doublons. Une borne de recherche peut donner un lot plus court, dont la suite reste accessible avec la flèche.
Une rangée s’arrête lorsque ses candidats sont épuisés, même si le reste du catalogue contient d’autres styles ou
d’autres albums des artistes déjà proposés. Aucun état musical réel modifié par ces contrôles.

Validation de la 1.30 : 86 tests Python ciblés et quatre parcours jsdom, puis la suite complète Docker
(1 120 tests Python et 27 parcours jsdom) passent. Deux anciens montages jsdom ont été corrigés avant le second
passage complet, lui-même vert. Tests de la fonctionnalité et parcours vus en échec avant le code. Après autorisation explicite de l’utilisateur, le calcul candidat a été
exécuté dans un processus temporaire sur les données réelles d’un compte sans historique : quatre rangées de
douze albums, sans doublon entre rangées et sans artiste répété dans une rangée, en 2,51 s. Les favoris et les
envois suffisent à déterminer les familles hip-hop et soul/funk/R&B ; la file fournit aussi un point de départ.
SQLite ouvert en lecture seule et appels Subsonic limités aux lectures. Aucun état du compte ni code de production
modifié pendant cet essai. La 1.30 est ensuite publiée par la PR 12 (`f1b2d07`), image `ffc73b3cc99f`.
Vérification après publication : service sain, HTTPS 1.30, 352 fichiers applicatifs et 90 scripts/styles conformes,
schéma 33 intègre. Le service réel donne quatre rangées de douze albums au compte sans historique et onze
propositions autour d’Ulcerate, plus trois rangées de douze albums, au compte avec historique. Pas de doublon
entre sélections ni d’artiste répété dans une rangée. Ces contrôles n’écrivent ni écoute, ni favori, ni envoi.

L’historique commence à l’installation. Il n’importe pas les anciennes écoutes de Subsonic ni celles des applications
mobiles. Ces dernières peuvent contribuer au point de reprise lorsqu’elles utilisent `savePlayQueue`.
Les sources YouTube, Jamendo et SoundCloud ne sont pas encore enregistrées dans cet historique personnel.
Une panne réseau au moment de la confirmation peut faire perdre ce signalement ; aucune file hors ligne n’est ajoutée.
Le profil porte sur des échantillons bornés et sur les écoutes confirmées par ce site ; il ne représente pas
l’historique complet de toutes les applications. Le classement des familles est une table explicite, pas une
reconnaissance musicale : les styles inconnus ne sont pas regroupés automatiquement.

## Lecture aléatoire d'une rangée

Chaque rangée d’albums de la bibliothèque (récents, sélections, derniers ajoutés, compilations) a un bouton
aléatoire (`HomePage.addRandom`, `AlbumRail.action`). Depuis la 1.40, son réservoir contient aussi les pages non
affichées : historique entier du compte pour les récents, suite de la sélection pour les rangées personnelles,
liste Nouveaux complète pour les derniers ajouts, dossier entier pour les compilations. Les recommandations
et les sorties de la semaine gardent leurs propres cartes et n’ont pas de bouton de mix de rangée.

`HomeAlbumSource` parcourt les API paginées existantes avec une copie des curseurs et exclusions. Il ne modifie
ni les cartes, ni le défilement, ni les positions de pagination. Une actualisation qui remplace la sélection
invalide un tirage en préparation. Une pagination sans progrès est arrêtée avec une erreur, sans boucle infinie.

`POST /api/home/mix` reçoit les identifiants du réservoir ; `personal_home/playback.py` (`HomeAlbumMix`) mélange
les albums puis lit leurs titres via `Folders.album`, donc accepte aussi les identifiants de dossier. Il continue
sur d’autres albums si nécessaire pour obtenir 30 titres uniques (minimum des tailles de mix existantes, défini
côté serveur). Si tout le réservoir contient moins de titres, il les propose tous sans répétition. Les albums
retirés sont ignorés ; une panne Subsonic est signalée. Le droit `stream`, l’authentification et CSRF sont requis.
Les appels simultanés reprennent la limite commune aux mixes. Aucune nouvelle copie de tags ni route externe.

La validation des identifiants est commune dans `library/identifiers.py` ; les anciens imports depuis le
contrôleur sont conservés. Assemblage du service dans `personal_home/assembly.py`, contrôleur sans logique métier.
Tests ciblés : `test_home_album_mix.py`, `test_webapp_routes.py`, `e2e_home_album_source.js`, `e2e_desktop_home.js`.

## Sections repliables (1.40)
Une croix réduit chaque section de l’accueil ordinateur à son titre ; la flèche la rouvre. Cela inclut la reprise,
l’invitation au vote, les conseils, les écoutes récentes, les sélections, le radar, les nouveautés et les compilations.
L’état se conserve dans `App.local` (localStorage), par compte et identifiant de section, sans cookie transmis,
API de réglage ni stockage en base. Les sections sans données restent masquées selon leurs règles existantes.
Le repli garde les nœuds, filtres et données en place, et suspend le chargement automatique de la suite d’une rangée.
Les commandes existantes de renouvellement sont conservées ; aucun rechargement général n’est ajouté.
Code : `home-sections.js`, assemblage `desktop-home.js` et `home-votes.js`, garde de pagination `album-rail.js`.
Tests : `e2e_home_sections.js`, `e2e_desktop_home.js`. Effacer le stockage du navigateur efface ces choix.

Correctif 1.40 : l’identité locale des sélections repose sur leur type et leur famille, ou sur `albumId || id`
comme le regroupement des écoutes au serveur. Un changement de piste, de style ou de pochette du même départ
ne réinitialise donc pas le repli. Le parcours `e2e_desktop_home.js` vérifie le passage d’une à deux pistes ;
`e2e_home_sections.js` garde le premier compte replié lors de la bascule vers le second.

Correctif 1.40.1 : le mix réutilise `mixes.spread_artists` pour alterner les artistes autant que leur répartition
le permet ; le lecteur conserve l’ordre préparé au lieu de le remélanger. Le trait de réduction remplace la croix,
et la flèche de réaffichage est conservée. Tests ciblés : `test_home_album_mix.py`, `e2e_desktop_home.js`,
`e2e_home_sections.js`.

Depuis la 1.57.1, l'onglet Albums → Écoutés récemment réutilise le même historique confirmé en agrégeant
les comptes (`GET /api/albums/recent`), sans exposer leur identité. L'accueil personnel reste isolé par compte.
L'analyse acoustique n'a jamais enregistré de ligne dans `listening_history`. Les écoutes comptées par les
applications externes et les écoutes antérieures à l'historique local ne sont pas importées.

Version 1.58 : encart de contribution acoustique sur les accueils ordinateur et mobile, fermable et
mémorisé localement pour le compte. Le mode de contribution est indépendant de la fermeture du message.
En 1.59.2, le titre de l'encart reste visible avec une commande Déplier ou Replier ; la préférence
est mémorisée comme auparavant et réversible sur place.
En 1.59.3, l'encart est déplié à chaque nouvelle visite de l'accueil ; son repli reste possible sur place.
En 1.60, l'encart présente les trois premiers profils expérimentaux, les accès depuis les titres, le lecteur
et Mix, le choix du titre de référence et l'état encore incomplet de l'analyse.
Il affiche les titres repérés ayant seulement une signature utilisable, les analyses détaillées et leur
couverture de la collection. `GET /api/acoustic/coverage` est accessible aux comptes ayant le droit
d'écoute. Les compteurs sont mis en cache et actualisés par sondage à intervalles croissants, avec reprise manuelle.
En 1.61, l'introduction d'origine et l'explication de la contribution précèdent les premiers profils de mix,
présentés dans un paragraphe distinct.

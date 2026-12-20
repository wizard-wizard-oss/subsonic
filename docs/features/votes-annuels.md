# Vote annuel des meilleurs albums (site web)

## Écouter avant de voter (1.40)
La grille utilise la carte commune de la bibliothèque (`Views.albumCard`) : lien vers l’album, lecture et ajout
à la file sur la pochette, glisser vers une playlist si autorisé. Un bouton distinct choisit ou retire le candidat
du top ; les outils de la carte ne modifient pas le vote. La pochette reste celle archivée dans la campagne. Le top personnel et le classement proposent aussi la lecture. Le droit `stream` reste nécessaire.
Le bouton aléatoire parcourt toutes les pages de la campagne, indépendamment de la recherche affichée.
La 1.41 inclut un titre de chaque album disponible, sans plafond de longueur : indice de popularité Deezer en
priorité, compteur d'écoute Subsonic en secours, puis hasard. Les égalités sont départagées au hasard.
La classe Deezer commune est réutilisée : recherche par titre d'album, vérification de l'artiste et du titre
avec `shared.text.normalize`, puis lecture de l'album et de ses titres avec leurs indices `rank`.
Les correspondances de morceaux vérifient artiste et titre et gardent les identifiants Subsonic pour lire les fichiers.
Aucune requête individuelle Deezer par morceau. En général deux appels pour un album inconnu du cache
(recherche puis album) ; les très longs albums utilisent des pages supplémentaires. La recherche examine
au plus cinq pages de cent albums, puis le repli est appliqué si aucune identité exacte ne correspond.

Le cache technique `music_metadata` existant conserve les réponses Deezer **une semaine**, y compris les
recherches sans résultat. Il est partagé entre les utilisateurs et survit au redémarrage. Le socle commun
assure cadence, verrou par clé (demandes simultanées regroupées), reprise et ancienne copie de secours en cas
de panne (moins de trente jours). Aucun appel Deezer à l'ouverture de la page : uniquement au clic sur Écouter.
Les imports de playlists utilisent la même instance Deezer mais relisent leur contenu actuel (cache frais désactivé).
Un album retiré de Subsonic ou vide est ignoré. Une panne Deezer ne retire pas l'album de la file : Subsonic puis hasard.
La progression est affichée ; quatre albums au plus sont préparés simultanément, selon la limite commune du serveur.
Une nouvelle intention de lecture arrête la collecte et empêche une réponse tardive de remplacer la file choisie.
Aucune migration, nouvelle table, nouvelle clé externe ni copie des tags.

Code : `album_votes/playback.py`, `album_votes/service.py`, classe partagée `shared/providers/deezer.py`,
`vote-playback.js`, `votes-shared.js`, cartes communes dans `views.js` et les vues de votes.
Route : `GET /api/votes/album-song?campaign=&album=` ; vérifie la visibilité de la campagne,
l'appartenance du candidat et le droit `stream`. Le contrôleur ne porte aucune sélection musicale.
Tests ciblés : `test_deezer_album.py` (pagination, cache sept jours, redémarrage, concurrence, absence),
`test_vote_album_playback.py` (priorités et correspondances), parcours dédié de `test_album_votes_http.py`,
`e2e_vote_album_selection.js` (75 albums), `e2e_votes_playback.js` (page, erreurs, annulation), `e2e_votes.js`.

Publication 1.41 du 04/12/2026 vérifiée : 188 albums du catalogue 2026 représentés, dont 160 via Deezer,
18 via Subsonic et 10 au hasard. Aucun appel par titre ; 257 appels Deezer mesurés pour cette préparation,
puis zéro lors d'un second passage avec une nouvelle instance sur le même cache persistant. La campagne
2026 comporte 184 candidats. Aucun lecteur lancé et aucune playlist créée par la vérification.

Vérification de source : Crystalpunk de Chalk est bien présent sur Deezer, avec dix titres et un indice pour
chacun ; Longer ressort en tête. Le choix de Deezer remplace la piste Last.fm non publiée, bloquée par
l'abonnement Pro demandé pour ses compteurs et son API de classement d'artiste.

Correctif 1.40 : les commandes du top personnel occupent une ligne distincte sous le libellé de l’album
(`e2e_votes_top.js`, vérification visuelle aux largeurs de panneau 280 et 320 px). `Player.requestPlayback`
identifie les préparations de lecture ; une nouvelle demande sur une carte ou un mix, une lecture directe ou
une sortie de session invalide les préparations précédentes. Une restauration passive ne les annule pas,
et reste disponible si le nouvel album ne peut pas être chargé. Un mix tardif ne peut ainsi remplacer un choix
plus récent. `e2e_votes_playback.js` utilise le lecteur réel et des réponses retardées ; il vérifie aussi les titres
issus des pages suivantes, et non uniquement les appels réseau.

La fiche artiste propose « Tout lire » pour tous ses titres populaires, même ceux au-delà des cinq affichés
initialement (`views.js`, test `e2e_song_actions.js`).

## Ce que ça fait
- **Campagne annuelle créée par un administrateur** depuis le site (`#/votes/admin`), sans toucher au code : titre,
  année, taille du top (3, 5 ou 10), dates d'ouverture et de clôture (jours entiers, fuseau Europe/Paris),
  visibilité des résultats (« à la clôture » par défaut, ou « en direct »), liste des albums en lice (recherche dans la
  bibliothèque Subsonic). Boutons Enregistrer, Ouvrir, Clôturer, Rouvrir (avec une nouvelle date de clôture). Le lien
  « Administrer » de la page Votes n'apparaît qu'aux administrateurs, y compris quand aucune campagne n'existe.
- **Vote** (`#/votes`, entrée « Votes » du menu, après « À écouter ») : chaque personne connectée classe son top de N
  albums, le modifie jusqu'à la clôture ; le brouillon du top reste dans le navigateur (par compte) jusqu'à
  l'enregistrement ; un top incomplet n'envoie rien (« Il manque N albums »). Un seul vote par compte. Une campagne
  ouverte avant sa date d'ouverture est « à venir » : albums en lice visibles, vote pas encore possible.
- **Classement** (`#/votes/<id>`) : points (rang 1 = N points … rang N = 1), barres, nombre de votants, détail « n°1 : x
  votes » par album ; à points égaux, départage par le nombre de premières places, puis le nombre de votants, puis
  l'artiste (ordre alphabétique, clé `normalize`), puis l'identifiant de l'album dans la campagne. Masqué jusqu'à la
  clôture si la campagne est « à la clôture » (les administrateurs le voient toujours). Les éditions passées restent
  lisibles (liste paginée, sélecteur) : titre, artiste, année et pochette sont **copiés** dans la campagne, donc le
  classement survit à un rescan de la bibliothèque.
- **Invitation sur l'accueil ordinateur** : rangée « vote ouvert » tant que la personne n'a pas voté (albums en lice
  dans un ordre mélangé, le même toute la journée pour un compte ; « + » pour ajouter au top, bouton « Voter », jours
  restants et votants) ; si le top est déjà complet, « + » n'ajoute rien et la page de vote affiche une fois « Votre
  top N est complet ». Après son vote : encadré « Vote enregistré » avec le lien « Modifier mon vote ». Campagne close
  depuis au plus 30 jours **et ayant au moins un vote** : encadré avec son n°1 et le lien « Voir le classement ». Rien
  sinon (pas de campagne, close depuis plus de 30 jours, ou close sans aucun vote).
- **Vote 2026 préparé par la migration 34** : brouillon « Meilleurs albums 2026 » (top 5, résultats à la clôture,
  du 1er au 31 décembre 2026 ; ces dates sont une valeur par défaut que l'admin peut changer), sans album et invisible
  hors administrateurs. Pour le lancer : Votes > Administrer > « Meilleurs albums 2026 », ajouter au moins 5 albums,
  puis Ouvrir. Les valeurs de la migration sont figées (une migration n'importe pas les constantes du site).
- Une seule campagne ouverte (ou à venir) à la fois ; la taille du top est verrouillée après le premier vote ; un album
  ne se retire plus après le premier vote (on peut en ajouter), et une campagne ouverte garde au moins N albums. Un
  brouillon ne s'ouvre jamais tout seul. Si l'album à retirer ne l'était déjà plus, l'écran le dit et relit la liste.

## Où
Serveur : `pimedia/webapp/album_votes/` (`entities.py` constantes et entités, `rules.py` état et classement,
`fields.py` validation, `campaigns.py` et `admin.py` administration, `views.py` vues, `service.py` service),
`storage/album_votes.py` (SQL), `controllers/album_votes.py` (routes), migration web 34 dans `schema.py`
(tables `vote_campaigns`, `vote_campaign_albums`, `vote_ballots`, `vote_ballot_picks`, et brouillon 2026), erreur `AlbumVoteError` dans
`errors.py`. Les vérifications suivies d'une écriture (ouvrir, rouvrir, régler, clôturer, retirer un album, voter)
passent sous un même verrou du service (`AlbumVotes.lock`). Un identifiant envoyé par la page doit être un entier de 1 à
2⁶³ − 1 (`IDENTITY_LIMIT`), sinon la requête est refusée (400 ou 404). L'adresse d'une pochette porte l'album Subsonic
(`v=`) : un identifiant d'album réutilisé ne ressert pas l'ancienne pochette depuis le cache (un jour).
Routes : `GET /api/votes/campaign`, `/editions`, `/results`, `/cover`, `/api/home/votes` ; `POST /api/votes/ballot` ;
administrateur : `/api/votes/admin/create`, `update`, `album/add`, `album/remove`, `open`, `close`, `reopen`.
Front : `votes.js`, `votes-ballot.js`, `votes-results.js`, `votes-editions.js`, `votes-shared.js`, `votes-admin.js`,
`votes-admin-form.js`, `votes-admin-albums.js`, `home-votes.js`, `votes.css`, textes `webapp.votes.*` dans `fr.yaml`.

## Tests
`tests/test_album_votes_storage.py` (migration 34, dépôt, entités), `test_album_votes_rules.py` (états, points),
`test_album_votes_service.py` (cycle de vie, droits, vote, résultats, accueil), `test_album_votes_http.py` (routes,
403 non-admin, CSRF, 401), `tests/e2e_votes.js` (parcours jsdom page et administration),
`tests/e2e_desktop_home.js` (rangée d'accueil), `tests/data/schema_v34.sql`.

## N'existe pas / pas vérifié / limites connues
- La lecture et le cache de la 1.41 ont été vérifiés sur le vrai catalogue et via l’API avec une session membre
  temporaire, supprimée ensuite. Le classement a été vu en navigateur bureau/mobile en 1.40.2.
  L’administration et le bulletin restent principalement couverts par le faux Subsonic et les parcours jsdom ;
  aucune lecture sonore réelle n’a été lancée pendant les contrôles de production.
- Le formulaire « Nouvelle campagne » n'a pas de dates par défaut : il faut remplir les deux.
- Ouvrir, Clôturer et Rouvrir n'enregistrent pas les modifications non enregistrées du formulaire (aucun
  avertissement) : cliquer d'abord sur Enregistrer.
- Le nombre de votants affiché en en-tête ne se met à jour qu'à la visite suivante, pas juste après son propre vote.
- Sur l'accueil, la pochette et le titre d'un album ne sont pas des liens (seuls « + » et « Voter » agissent).
- Les 30 jours d'affichage du gagnant sur l'accueil se comptent à partir de la date de clôture prévue, même
  après une clôture manuelle anticipée (la date réelle de clôture n'est pas stockée).
- Une campagne arrivée à son terme garde l'état « ouverte » en base (l'état clos est calculé à la lecture).
- Recherche d'albums de l'administration sans garde contre les réponses dans le désordre ; Retirer sans garde contre
  le double clic ; l'année est limitée à 1000–9999 hors de `limits_api` ; copie de la pochette sans contrôle du type
  d'image ; pochette servie en `image/jpeg` quel que soit le format.
- Le verrou du service ne vaut que pour un seul processus (le site tourne en un processus à plusieurs fils).
- Le « + » de l'accueil compte comme complet un brouillon qui contiendrait un album retiré depuis de la campagne.
- `VotesUI.day` (format « 31 décembre 2026 ») double le `day()` de `versions.js` et les formats de date de `news.js`
  et `library-statistics.js` au lieu d'un utilitaire commun de `core.js` (règle 13 d'`AGENTS.md`).
- Pas de vote sans compte, pas d'édition Pi, pas de plusieurs campagnes ouvertes en même temps, pas de quiz.

Correctif 1.40.2 : les commandes communes en mode compact ont une taille fixe de 36 px et une forme ronde.
Le classement les regroupe dans une ligne indépendante des libellés, à côté du titre lorsque la largeur le permet,
sous le libellé sur les petits écrans. Les mêmes outils restent utilisés dans le top personnel. Tests ciblés :
`e2e_votes_results.js` (style, lecture, file et détails indépendants) et `e2e_votes_top.js`.

Le correctif 1.56.1 ajoute la migration 35 dans le dépôt. Elle complète les colonnes de recherche et de pochette lorsqu’elles manquent dans le schéma 34.
Elle accepte également le schéma 34 présent dans le dépôt. Le test de migration vérifie les votes, les pistes
de recherche, les références de pochette et les clés étrangères dans les deux cas.

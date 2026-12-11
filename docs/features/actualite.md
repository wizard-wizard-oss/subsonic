# Actualités : flux RSS des webzines (site web)

Depuis la 1.42, les artistes proches utilisent le [cache commun conservé et complété](artistes-similaires.md) :
Last.fm importé en priorité, puis Deezer et les genres communs MusicBrainz. La fiche, l’accueil, les mix et
le radar relisent la même fonction ; les anciens passages ci-dessous décrivant une dépendance obligatoire à Last.fm
sont remplacés par ce fonctionnement.

## Ce que ça fait
Page **« Actualités »** (`#/news`, lien **Webzines** dans le menu gauche sur ordinateur) : les derniers articles des webzines suivis par le site,
du plus récent au plus ancien, 40 par page avec « Afficher plus ». Depuis la 1.29, chaque article est une carte :
image du flux au format paysage, webzine, date, titre et deux lignes de résumé. Toute la carte ouvre l'article
chez le webzine dans un nouvel onglet. Image absente ou cassée : le nom du journal conserve sa place.
La même carte, plus compacte, accompagne la section « Dans la presse » des artistes.

Correctif 1.31.1 : le fil « Tout » mélange les sources par date de publication, y compris entre les pages.
La priorité des dates est explicite : `pubDate`, `published`, `date`, puis `updated` en dernier recours,
indépendamment de leur ordre dans le XML. Une date illisible laisse essayer la suivante.
Une relecture corrige la date des articles déjà connus sans changer leur identifiant ; l'absence de date
ne remplace pas une date connue. Les nouveaux articles sans date ont la valeur technique zéro, sont placés
après les articles datés et affichent « Date inconnue », sans utiliser la date d'import.
Après un ajout depuis « Tout », les pastilles et les pages déjà chargées sont actualisées sur place ;
le formulaire, son état ouvert et les commandes sont conservés. Depuis un flux précis, l'ajout revient à « Tout ».
Les anciennes dates ne peuvent être réparées que si l'article est encore fourni avec une date lisible par son flux.

Les images sont extraites de Media RSS, des pièces jointes image et du HTML RSS/Atom, sans visiter les articles.
Elles passent par un relais authentifié lié à l'identifiant de l'article, sans URL arbitraire fournie au navigateur
ni élargissement de la CSP. HTTP commun : adresses publiques et redirections contrôlées, formats JPEG/PNG/WebP/GIF
reconnus par leurs octets, 4 Mio au plus par image, cache mémoire de 16 Mio / 64 images pendant une heure et chargement paresseux.
La migration 33 ajoute seulement `image_url`. La prochaine lecture enrichit les articles encore présents dans leurs
flux sans changer leur identifiant. Les articles plus anciens gardent le repli textuel.

La 1.25 sépare Webzines et Sorties (`#/news/releases`) dans le menu de gauche. Les deux onglets de la page sont
masqués sur ordinateur ; l’accueil montre aussi une rangée du radar des sorties existant. `e2e_desktop_page.js`
vérifie les deux destinations, leur surlignage distinct et l’absence d’onglets dupliqués. La disposition mobile
conserve son lien Actualités et les deux onglets.

- **Filtre par webzine** : une pastille par flux (`#/news/<id>`), avec le nombre d'articles gardés et ⚠ si la
  dernière lecture a échoué.
- **Ajouter un flux** : n'importe qui colle l'adresse d'un flux RSS / Atom **ou d'un site** (`noisemag.net`) : le site
  cherche alors le flux annoncé par la page (`<link rel="alternate" type="application/rss+xml">`, celui des articles
  avant celui des commentaires). Le flux est lu tout de suite. **Un flux ajouté sert à tout le monde.** 200 flux au plus.
- **Chacun choisit ce qu'il voit** : case à cocher sur chaque pastille. Par défaut tout est coché ; un flux décoché
  est masqué **pour soi seulement** (dans « Tout » et dans « Dans la presse »), il reste suivi pour les autres et se
  consulte toujours en cliquant sa pastille. Table `news_hidden_feeds` (personne, flux).
- **Retirer un flux** (×) : l'admin Subsonic, ou la personne qui l'a ajouté ; les flux de départ, l'admin seulement.
  Ses articles gardés sont oubliés.
- **Lecture toutes les heures** par le serveur ; **chaque article est gardé** (titre, lien, date, début du résumé) :
  un flux ne contient que ses 10 à 20 derniers articles, la base se remplit avec le temps.
- **Page d'un artiste** : section **« Dans la presse »** sous les albums (8 articles au plus) : les articles gardés dont
  le **titre** contient le nom de l'artiste, en mots entiers, sans accents ni ponctuation (« Fontaines D.C. » ne trouve
  pas « Les Fontainesques », « Bjork » trouve « Björk »). Rien d'affiché si aucun article ne le cite.
- Flux de départ (migration 10, Inrocks changé par la 11) : **Les Inrocks – Musique** (rubrique seulement), Mowno,
  New Noise (vérifiés lisibles le 26/10/2026).
- Adresse d'une **rubrique** collée (`lesinrocks.com/musique/`) : le flux de la rubrique est préféré à celui du site.
- Flux lus avec indulgence : RSS 0.9x / 1.0 / 2.0 et Atom ; préfixes non déclarés (« media: » de WordPress, cas des
  Inrocks) retirés avant relecture ; résumé « Cet article … est apparu en premier sur … » effacé ; seuls les liens
  `http(s)` gardés. Sécurité : mêmes protections que les podcasts (`FeedFetcher` : pas d'adresse locale ou privée, même
  après redirection, 6 Mo au plus, pas d'entités XML).

## Où
`pimedia/webapp/news/` : lecture XML dans `parsing.py`, extraction d'image dans `images.py`, entités dans `entities.py`
et règles de compte dans `service.py`. SQL dans `storage/news.py`, HTTP dans `controllers/news.py`.
Transport RSS et images unique dans `shared/providers/feeds.py`, partagé avec les podcasts ; dates/texte dans
`server/podcasts/feeds.py` et recherche par mots dans `server/podcasts/relevance.py`.
Page : `web-pc/static/js/news.js` et `css/news.css`. Masquer un flux ne reconstruit que les articles ; commandes,
filtre et nombre de pages déjà chargées sont conservés. Les comptes sont obtenus en une agrégation par flux.
Routes : `GET /api/news[?feed=&beforeDate=&beforeId=]`, `GET /api/news/feeds`, `GET /api/news/artist?name=`,
`POST /api/news/feed/add {address}`, `POST /api/news/feed/show {id, shown}`, `POST /api/news/feed/remove {id}`.
`GET /api/news/image?id=` relaie uniquement l'image d'un article enregistré, après contrôle de session.
**Édition web seulement** : le Pi ne s'en sert pas.

## Tests
`tests/test_webapp_news.py` (faux sites : RSS WordPress, Atom, page qui annonce son flux), `tests/e2e_webapp.js`
(parcours : ajout d'un site, liens, « déjà suivi », flux décoché puis recoché, « Dans la presse », retrait).
`test_news_images.py` couvre les formats de flux, les adresses refusées, le relais authentifié, le cache borné,
la reprise des articles existants et la migration depuis une base 32 remplie. `e2e_news_cards.js` couvre les images
cassées, les textes sûrs, la pagination et le maintien des commandes lors du masquage d'un flux.
Ces tests couvrent aussi la priorité des dates, le mélange d'un nouveau flux avec les sources existantes sur
deux pages (dates égales comprises), la réparation des dates gardées, les articles sans date et l'ajout sans
quitter « Tout » ni perdre le formulaire ouvert.
La 1.31.1 a été publiée le 29/11/2026 : service sain, code et ressources HTTPS conformes à l'instantané,
base au schéma 33 intègre ; la première page consultée en lecture seule contient 40 articles de quatre sources.
Sources et tests réintégrés au dépôt le 30/11/2026 : 45 tests ciblés, puis 1 145 tests Python et 28 parcours
jsdom passent dans Docker avec les sélections 1.32. Les fichiers applicatifs correspondent à la production.

## N'existe pas / pas vérifié
- Pas de recherche dans les archives des webzines (API WordPress `wp-json/wp/v2/posts?search=`, recherche en RSS
  `?s=…&feed=rss2`) ni de Google Actualités : seulement ce qui passe dans les flux depuis leur ajout.
- Pas de reconnaissance des artistes de la bibliothèque dans la page Actualités (pastille « parle de … »).
- Noms courts ou communs (« Air », « Justice ») : des articles sans rapport peuvent apparaître sous l'artiste.
- Les articles ne sont jamais effacés (sauf avec leur flux).
- Mowno est derrière Cloudflare : son flux répond aujourd'hui, sa recherche non.
- **Pas vérifié** sur le vrai serveur (lecture toutes les heures dans le conteneur) ; les trois flux de départ ont été
  lus une fois depuis le Mac avec le code du site.

## Sorties de la semaine : le radar

Dans l’édition web, l’onglet `#/news/releases` ouvre le **radar** du compte : les albums et EP dont la première
sortie tombe dans la semaine (lundi → dimanche, date locale du lecteur), pour **tout ce que la personne suit**.
Conception : `docs/superpowers/specs/2026-11-27-radar-sorties-design.md` ; plan : `docs/superpowers/plans/2026-11-27-radar-sorties.md`.

### Ce que ça fait (version 2, 1.24)
- **Sources** d’un compte (table `release_sources`) : styles (nom exact du catalogue MusicBrainz), labels et artistes
  (MBID). Origine : `manual` (ajoutée par la personne) ou `trends` (d’après ses favoris). Une source retirée est
  **masquée**, pas effacée : le calcul suivant ne la remet pas ; l’ajouter à la main la réactive.
- **Tendances**, recalculées à chaque synchronisation, d’après les **favoris seulement** (`getStarred2` : artistes,
  albums, morceaux) :
  - artistes (500 au plus ; MBID de Subsonic, sinon recherche MusicBrainz au nom exact, gardée dans
    `artist_resolutions` ; un nom introuvable ou porté par plusieurs artistes est recherché de nouveau après 30 jours) ;
  - labels des albums favoris (lien album ↔ label gardé dans `album_labels`, « rien trouvé » compris) ;
  - **styles dominants** : les 3 premiers tags du catalogue de chaque artiste, lus par lots de 20 artistes en une
    requête ; un style porté par moins de 3 artistes est écarté ; les 5 premiers sont proposés.
  - **Sans favori** : styles génériques calculés de la même façon sur les albums les plus écoutés du sub
    (`getAlbumList2 type=frequent`, liste commune au serveur) ; la page le dit (`radar_profiles.basis = 'site'`).
- **Page (1.26)** : toutes les sorties affichées à l’arrivée, filtres repliés. Navigation par petites flèches,
  choix d’une date dans le libellé de la semaine et retour à cette semaine dans ce menu. « Filtrer » ouvre
  les origines (Tout, Labels, Mes artistes, avec leurs nombres), un sélecteur de style et « Découvrir autour
  d’un artiste ». Chaque sélection remplace la précédente, referme le panneau et laisse une seule pastille
  retirable avec « Modifier ». Styles et artistes suivis se recherchent côté serveur avec la normalisation
  commune, cinq suggestions par page, sans afficher tous les noms ni faire d’appel externe. Un style à zéro
  sortie reste accessible avec son nombre. Le menu `…` regroupe les suivis, l’actualisation et sa date.
  Sur téléphone tactile jusqu’à 600 px, les filtres s’ouvrent en bas ; Échap et les boutons de fermeture
  permettent de sortir des panneaux. La grille seule est mise à jour ; semaine, filtres et défilement restent
  en place. Chaque carte dit pourquoi elle est
  là ; cartes par date puis titre ; « Ouvrir l’album » quand l’album est déjà dans la bibliothèque (rapprochement
  serveur, gardé 5 min). 48 cartes par page. Pochette Cover Art Archive : miniature 250 px, sinon l’image d’origine
  (archive.org ne fabrique pas tout de suite les miniatures des sorties récentes), sinon pochette vide.
- **« Écouter l’album »** (sortie absente de la bibliothèque) : `#/listen/<artiste>/<titre>` cherche l’album lui-même
  dans YouTube Music (même recherche sans clé que le reste du site, `YouTubeMusicSearch.album` : titre et artiste
  égaux après normalisation, puis ses morceaux lisibles ici), route `GET /api/ext/album?artist=&title=` ; introuvable :
  lien vers la recherche habituelle (`web-pc/static/js/weekly-listen.js`).
- **« Autour de… »** : on choisit un de ses artistes ; Last.fm donne ses proches (une requête) ; on cherche leurs
  sorties parmi celles de ListenBrainz déjà en base (MBID quand Last.fm le donne, sinon nom normalisé).
- **Anciennes semaines** : les trois derniers mois sont gardés ; plus loin dans le passé, la semaine du radar est synchronisée à la demande pour les sources du compte. Les semaines récentes sont relues chaque nuit, les plus anciennes une fois par semaine (comportement publié en 1.24.2 et conservé).

### Synchronisation de fond
- Fil lancé par `app.run()` (`ReleaseSync.run`) : au démarrage si la dernière synchronisation complète date de plus
  de 24 h, puis chaque nuit à 4 h ; vérification toutes les 15 min.
- Ordre : sources déjà suivies (styles, labels), puis **ListenBrainz** (`explore/fresh-releases`, deux requêtes pour
  tout le site : 14 jours avant, 60 après, albums et EP, gardés avec leurs artistes crédités dans
  `radar_release_artists`), puis tendances de chaque compte, puis sources nouvelles. Un style = une requête
  MusicBrainz par semaine de la fenêtre ; un label = ses éditions de la fenêtre puis une requête groupée `rgid:` pour
  ne garder que les nouveautés.
- **Pas de cache de 7 jours pour le radar** : ListenBrainz est lu en direct ; ce que le radar garde est dans ses tables.
- Une panne garde les sorties déjà en base, note l’échec (`radar_sync.failed_at`) et sa raison dans le journal ; la
  source est réessayée 10 min plus tard. Une panne pendant les tendances n’en retire aucune. Sorties de plus de 120 jours
  purgées.
- Ajouter une source la synchronise tout de suite ; « ↻ » relance ListenBrainz, les tendances et les sources du
  compte, une fois toutes les 10 min (refus : 429 `weekly.refresh_too_soon`). Une seule file de travail, sans doublon.
- Valeurs (fenêtre, seuils, délais) : `webapp/weekly_releases/limits.py`.

### Où
Paquet `webapp/weekly_releases/` : `radar.py` (page, « Autour de… », sources), `trends.py`, `sync.py`, `entities.py`,
`limits.py`, `assembly.py` (câblage) ; `service.py` (consultation par style). Dépôts : `storage/release_radar.py`,
`storage/weekly_releases.py`. Migrations 29 à 31 (la 31 publiée ajoute les pochettes et la date de relecture des anciennes semaines). Requêtes : `MusicBrainz` (`label_groups`, `release_label`,
`search_labels`, `artists_tags`, `weekly_groups`), `webapp/providers/listenbrainz.py`, `LastFm.similar_artists`.
Page : `web-pc/static/js/weekly-radar.js`, `weekly-sources.js`, `weekly-releases.js` (vue par style, pochettes),
`weekly-week.js` (navigation commune), `weekly-filters.js` (choix actif), `weekly-source-picker.js`
(recherche paginée) ; styles des commandes dans `static/css/weekly-releases.css`.
Routes : `GET /api/news/releases/radar?monday=&filter=&offset=`, `GET …/around?name=&mbid=&monday=&offset=`,
`GET …/sources`, `GET …/sources/choices?kind=style|artist&q=&offset=` (sources visibles du compte seulement),
`POST …/sources/add {kind, identity, name}`, `POST …/sources/hide {id}`,
`GET …/search?kind=label|artist&q=`, `POST …/refresh` ; et toujours `GET /api/news/releases`, `GET …/genres`,
`POST …/follow`.

### Tests
`tests/test_release_radar_storage.py` (dont migration 29 depuis une base remplie), `test_musicbrainz_radar.py`,
`test_lastfm_similar.py`, `test_listenbrainz.py`, `test_release_trends.py`, `test_release_sync.py`, `test_release_radar_service.py`,
`test_weekly_releases.py` (routes, session, CSRF, 429) ; parcours jsdom `e2e_weekly_radar.js` et
`e2e_weekly_releases.js` et `e2e_weekly_filters.js` (500 artistes, pagination, recherche, sélection/retrait,
maintien des nœuds et du défilement, calendrier, Échap, réponses tardives).
Contrôle visuel local de la 1.26 en clair et sombre, sur ordinateur (1440/800 px) et téléphone tactile
(390/320 px), avec 500 artistes suivis : filtres ouverts/fermés, cinq suggestions, sélection active et
absence de débordement horizontal ou d’erreur JavaScript. Bibliothèque fictive ; pas de validation en production.

### N’existe pas / pas vérifié
- Pas de partie communauté (« ce que suivent les autres ») ni de projets parallèles via les relations MusicBrainz.
- « Autour de… » depuis la page d’un artiste : pas encore (seulement depuis le radar).
- ListenBrainz date les éditions : une réédition d’un artiste suivi peut apparaître dans « Mes artistes ».
- Pas d’historique d’écoute par compte (le site ne garde pas les écoutes).
- **Pas vérifié** sur le vrai serveur : durée de la première synchronisation, part des proches Last.fm avec MBID.

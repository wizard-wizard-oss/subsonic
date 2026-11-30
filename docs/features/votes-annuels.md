# Vote annuel des meilleurs albums (site web)

## Ce que ça fait
- **Campagne annuelle créée par un administrateur** depuis le site (`#/votes/admin`), sans toucher au code : titre,
  année, taille du top (3, 5 ou 10), dates d'ouverture et de clôture (jours entiers, fuseau Europe/Paris),
  visibilité des résultats (« à la clôture » par défaut, ou « en direct »), liste des albums en lice (recherche dans la
  bibliothèque Subsonic). Boutons Enregistrer, Ouvrir, Clôturer, Rouvrir (avec une nouvelle date de clôture).
- **Vote** (`#/votes`, entrée « Votes » du menu, après « À écouter ») : chaque personne connectée classe son top de N
  albums, le modifie jusqu'à la clôture ; le brouillon du top reste dans le navigateur (par compte) jusqu'à
  l'enregistrement ; un top incomplet n'envoie rien (« Il manque N albums »). Un seul vote par compte.
- **Classement** (`#/votes/<id>`) : points (rang 1 = N points … rang N = 1), barres, nombre de votants, détail « n°1 : x
  votes » par album ; départage par le nombre de premières places puis l'ordre des identifiants. Masqué jusqu'à la
  clôture si la campagne est « à la clôture » (les administrateurs le voient toujours). Les éditions passées restent
  lisibles (liste paginée, sélecteur) : titre, artiste, année et pochette sont **copiés** dans la campagne, donc le
  classement survit à un rescan de la bibliothèque.
- **Invitation sur l'accueil ordinateur** : rangée « vote ouvert » (albums en lice, « + » pour ajouter au top, bouton
  « Voter », jours restants et votants), message « vous avez voté », ou gagnant d'une campagne close il y a moins de
  30 jours ; rien s'il n'y a pas de campagne.
- Une seule campagne ouverte à la fois ; la taille du top est verrouillée après le premier vote ; un album ne se retire
  plus après le premier vote (on peut en ajouter). Un brouillon ne s'ouvre jamais tout seul.

## Où
Serveur : `pimedia/webapp/album_votes/` (`entities.py` constantes et entités, `rules.py` état et classement,
`fields.py` validation, `campaigns.py` et `admin.py` administration, `views.py` vues, `service.py` service),
`storage/album_votes.py` (SQL), `controllers/album_votes.py` (routes), migration web 34 dans `schema.py`
(`vote_campaigns`, `vote_albums`, `vote_ballots`, `vote_picks`), erreur `AlbumVoteError` dans `errors.py`.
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
- Pas essayé avec un vrai compte Subsonic ni sur le vrai serveur : tout est testé avec le faux Subsonic et jsdom.
  La rangée d'accueil et les écrans d'administration ne sont vus que dans jsdom (aucun contrôle visuel en navigateur) ;
  CSS non vérifié à l'œil. Non déployé.
- Le formulaire « Nouvelle campagne » n'a pas de dates par défaut : il faut remplir les deux.
- Ouvrir, Clôturer et Rouvrir n'enregistrent pas les modifications non enregistrées du formulaire (aucun
  avertissement) : cliquer d'abord sur Enregistrer.
- Le nombre de votants affiché en en-tête ne se met à jour qu'à la visite suivante, pas juste après son propre vote.
- Sur l'accueil, la pochette et le titre d'un album ne sont pas des liens (seuls « + » et « Voter » agissent).
- Les 30 jours d'affichage du gagnant (accueil et pastille) se comptent à partir de la date de clôture prévue, même
  après une clôture manuelle anticipée (la date réelle de clôture n'est pas stockée).
- Une campagne arrivée à son terme garde l'état « ouverte » en base (l'état clos est calculé à la lecture).
- Recherche d'albums de l'administration sans garde contre les réponses dans le désordre ; Retirer sans garde contre
  le double clic ; pas de lien « vote » sur la pochette de l'accueil ; l'année est limitée à 1000–9999 hors de
  `limits_api` ; copie de la pochette sans contrôle du type d'image ; pochette servie en `image/jpeg` quel que soit le format.
- Pas de vote sans compte, pas d'édition Pi, pas de plusieurs campagnes ouvertes en même temps, pas de quiz.

# Vote annuel des meilleurs albums (site web)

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
- Pas essayé avec un vrai compte Subsonic ni sur le vrai serveur : tout est testé avec le faux Subsonic et jsdom.
  La rangée d'accueil et les écrans d'administration ne sont vus que dans jsdom (aucun contrôle visuel en navigateur) ;
  CSS non vérifié à l'œil. Non déployé.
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

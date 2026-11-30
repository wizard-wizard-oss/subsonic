# Vote annuel des meilleurs albums : plan de réalisation

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal :** campagnes de vote annuelles créées par un admin depuis le site ; vote d'un top N, classement par points, rangée d'invitation sur l'accueil ordinateur.

**Architecture :** paquet `webapp/album_votes/` (entités, règles pures, service), SQL dans `webapp/storage/album_votes.py`, un contrôleur, câblage dans `app.py` à côté de `listen_later`. Front : deux pages (`votes.js`, `votes-admin.js`) et une rangée d'accueil (`home-votes.js`). Vignettes de pochette copiées en base via `getCoverArt?size=300` de Subsonic (aucune bibliothèque d'image dans le projet : Subsonic réduit lui-même).

**Tech Stack :** Python stdlib + SQLite (`pimedia.storage.database.Database`), JS sans build (`App.el`, `App.t`, `Views.*`), jsdom pour les parcours, `unittest`.

**Spec :** `docs/superpowers/specs/2026-11-30-vote-annuel-albums-design.md` (à lire avant toute tâche, avec `AGENTS.md`).

## Global Constraints

- Site PC seulement ; aucune modification de l'édition Pi.
- Droits : admin = `user.is_admin` (colonne `users.is_admin`) ; contrôle dans le **service**, exception de `webapp/errors.py` (`Forbidden`).
- Tailles de top permises : 3, 5, 10 ; défaut 5. Points du rang `r` = `N - r + 1`. Résultats : `on_close` (défaut) ou `live`.
- Dates en jours entiers `YYYY-MM-DD`, fuseau `Europe/Paris` ; état calculé à la lecture ; un brouillon ne s'ouvre jamais seul ; clôture auto à la fin du jour de clôture ; **une seule campagne ouverte** (refus à l'ouverture).
- Badge « classement » de l'accueil : 30 jours après la clôture. Limites (3/5/10, 30 jours, longueur de titre 120) définies **une seule fois** dans `album_votes/entities.py`, envoyées au front par l'API.
- Départage : points, puis votes n°1, puis nombre de votants, puis `pimedia.shared.text.normalize(artiste)` croissant.
- Compte → `users.id` avec `ON DELETE CASCADE`. Migration **34** (schéma publié : 33), jamais modifier une migration publiée.
- SQL seulement dans `webapp/storage/` ; contrôleur sans règle ; service renvoie des entités avec `to_api()` ; texte venant des gens ou de Subsonic via `textContent` / `App.el(..., {text})` ; mise à jour partielle de la page ; listes paginées sans sous-requête corrélée par ligne.
- Textes dans `src/i18n/fr.yaml` (clés anglaises, famille `votes.*`) ; entrée `src/i18n/versions.yaml` **1.38** (mineure) ; doc `docs/features/votes-annuels.md` ; mise à jour de `docs/ETAT.md`.
- Tests écrits et **vus en échec** avant le code. Commits sur la branche `feat/votes-annuels` (jamais sur `main`) ; ni push ni déploiement sans accord de l'utilisateur. Co-Authored-By en fin de message de commit, comme dans le dépôt.

## Review Focus

Entrées ou conditions que la spec implique mais qu'aucune tâche « nominale » n'exerce ; chacune a son test dans la tâche qui possède le code :

1. Vote avec albums en double, mauvais nombre, ou album d'une autre campagne → 400, **l'ancien vote reste intact** (Tâche 4).
2. Compte non admin appelant une route admin avec un corps valide → 403 (Tâche 5).
3. Dernier jour (`closes_on == today`) : vote accepté ; lendemain : refusé ; réouverture avec date passée : refusée (Tâches 2 et 4).
4. Résultats masqués avant clôture : l'API ne renvoie **aucun classement** à un non-admin, même appelée directement (Tâche 4).
5. Album disparu de Subsonic ou Subsonic en panne à l'ajout : la campagne s'affiche quand même ; sans vignette, on montre un repli et l'ajout réussit (Tâche 4) ; titre contenant `<b>` affiché tel quel (Tâche 6).

---

### Task 1 : Migration 34, entités, limites

**Files :**
- Create : `src/pimedia/webapp/album_votes/__init__.py` (vide), `src/pimedia/webapp/album_votes/entities.py`
- Modify : `src/pimedia/webapp/schema.py` (ajouter une entrée à la fin de `MIGRATIONS`, commentaire `# 34 : …`)
- Test : `tests/test_album_votes_storage.py` (classe `AlbumVotesMigrationTest`)

**Interfaces :**
- Produces (`entities.py`) : constantes `TOP_SIZES = (3, 5, 10)`, `DEFAULT_TOP_SIZE = 5`, `TITLE_MAX = 120`, `VISIBILITIES = ("on_close", "live")`, `RECENT_CLOSED_DAYS = 30`, `TIMEZONE = "Europe/Paris"` ; dataclasses figées `Campaign(id, title, year, top_size, opens_on, closes_on, results_visibility, state, created_at)` (`state` stocké : `draft|open|closed`), `CampaignAlbum(id, campaign_id, subsonic_id, title, artist, year, has_cover)`, `Ballot(campaign_id, user_id, album_ids: tuple, updated_at)` avec `from_row(row)` et `to_api()` ; `limits_api() -> dict` (tailles, défaut, longueur de titre) envoyé au front.
- Tables : `vote_campaigns(id, title, year, top_size, opens_on, closes_on, results_visibility, state, created_at)` ; `vote_campaign_albums(id, campaign_id → vote_campaigns ON DELETE CASCADE, subsonic_id, title, artist, year, cover BLOB NULL)` ; `vote_ballots(id, campaign_id → CASCADE, user_id → users ON DELETE CASCADE, updated_at, UNIQUE(campaign_id, user_id))` ; `vote_ballot_picks(ballot_id → vote_ballots CASCADE, rank, album_id → vote_campaign_albums ON DELETE RESTRICT, PRIMARY KEY(ballot_id, rank), UNIQUE(ballot_id, album_id))`. Index `vote_campaign_albums(campaign_id)` et `vote_ballot_picks(album_id)`. Aucun CHECK qui recopie `TOP_SIZES` (règle 12).

- [ ] **Step 0 : créer la branche** `git switch -c feat/votes-annuels` depuis `main` à jour ; vérifier la commande de test ciblée (`PYTHONPATH=src python -m unittest tests.test_listen_later -v` ; sinon profil Docker de `AGENTS.md`).
- [ ] **Step 1 : tests en échec** — `test_migration_34_keeps_existing_data` (base `Database(path, MIGRATIONS[:33])` remplie : un compte, un `listen_later`, une recommandation ; puis `Database(path, MIGRATIONS)` : mêmes lignes, `PRAGMA foreign_key_check` vide) ; `test_one_ballot_per_user_per_campaign` (second insert → `sqlite3.IntegrityError`) ; `test_deleting_a_user_deletes_the_ballot_and_picks` ; `test_deleting_a_campaign_deletes_albums_ballots_picks` ; `test_a_picked_album_cannot_be_deleted` (RESTRICT). Compléter si besoin `tests/test_database_migrations.py::test_all_migrations_give_the_same_schema` (doit rester vert).
- [ ] **Step 2 : lancer** `tests.test_album_votes_storage` → échec (table inconnue).
- [ ] **Step 3 : écrire** la migration 34 et `entities.py` aux signatures ci-dessus.
- [ ] **Step 4 : lancer** `tests.test_album_votes_storage tests.test_database_migrations` → verts.
- [ ] **Step 5 : commit** `feat(votes): tables et entités des campagnes de vote (migration 34)`.

### Task 2 : Règles pures (état, points, classement)

**Files :**
- Create : `src/pimedia/webapp/album_votes/rules.py`
- Test : `tests/test_album_votes_rules.py`

**Interfaces :**
- Consumes : constantes de `entities.py`, `pimedia.shared.text.normalize`.
- Produces : `effective_status(state: str, opens_on: str, closes_on: str, today: date) -> str` renvoie `"draft" | "upcoming" | "open" | "closed"` ; `points(top_size: int, rank: int) -> int` ; `Standing(album_id, points, rank_counts: tuple[int, ...], voters)` ; `rank_standings(albums, picks) -> list[Standing]` où `picks` = itérable `(ballot_id, rank, album_id)` ; `today_in_paris(clock) -> date`.

- [ ] **Step 1 : tests en échec** : `effective_status("draft", …) == "draft"` même date d'ouverture passée ; `("open", "2026-12-01", "2026-12-31", date(2026,12,31)) == "open"`, `date(2027,1,1) == "closed"`, `date(2026,11,30) == "upcoming"` ; `("closed", …)` reste `closed` ; `points(5, 1) == 5`, `points(5, 5) == 1`, `points(3, 2) == 2` ; `rank_standings` : égalité de points départagée par votes n°1, puis votants, puis artiste (« Éloïse » avant « Zed » via `normalize`) ; album sans vote présent avec 0 point ; `today_in_paris` donne le jour de Paris (23:30 UTC le 30/12 = 31/12 à Paris).
- [ ] **Step 2 : lancer** → échec. **Step 3 : implémenter** (fonctions pures, aucune base). **Step 4 : lancer** → verts.
- [ ] **Step 5 : commit** `feat(votes): règles d'état, de points et de classement`.

### Task 3 : Dépôt SQL

**Files :**
- Create : `src/pimedia/webapp/storage/album_votes.py`
- Test : `tests/test_album_votes_storage.py` (classe `AlbumVotesRepositoryTest`)

**Interfaces :**
- Produces : `AlbumVotesRepository(db)` avec `create_campaign(fields: dict, now: int) -> Campaign` ; `update_campaign(id, fields: dict) -> Campaign` ; `set_state(id, state) -> Campaign` ; `campaign(id) -> Campaign | None` ; `campaigns(before_id: int | None, limit: int) -> list[Campaign]` (pagination par `id` décroissant) ; `open_campaigns() -> list[Campaign]` (état stocké `open`) ; `add_album(campaign_id, subsonic_id, title, artist, year, cover: bytes | None) -> CampaignAlbum` (ignore un doublon `subsonic_id` dans la même campagne) ; `remove_album(campaign_id, album_id) -> bool` ; `albums(campaign_id) -> list[CampaignAlbum]` (sans lire le blob : `has_cover` = `cover IS NOT NULL`) ; `cover(campaign_id, album_id) -> bytes | None` ; `ballot_count(campaign_id) -> int` ; `ballot(campaign_id, user_id) -> Ballot | None` ; `save_ballot(campaign_id, user_id, album_ids: tuple, now: int) -> Ballot` (transaction : remplace les `picks`) ; `all_picks(campaign_id) -> list[tuple[int, int, int]]` (`ballot_id, rank, album_id`, une seule requête).

- [ ] **Step 1 : tests en échec** : création et relecture ; `add_album` deux fois le même `subsonic_id` → une seule ligne ; `campaigns(before_id=None, limit=2)` sur 3 campagnes renvoie les 2 plus récentes, puis `before_id` donne la suivante ; `save_ballot` deux fois → un seul vote, picks remplacés, ancien vote intact si la seconde écriture échoue (album d'une autre campagne → exception, transaction annulée) ; `all_picks` renvoie tous les picks en une requête ; `remove_album` d'un album voté → `False` ou exception `sqlite3.IntegrityError` capturée en `False` (choisir `False`).
- [ ] **Step 2 : lancer** → échec. **Step 3 : implémenter** (SQL ici seulement, renvoie des entités). **Step 4 : lancer** → verts.
- [ ] **Step 5 : commit** `feat(votes): dépôt SQL des campagnes et des votes`.

### Task 4 : Service

**Files :**
- Create : `src/pimedia/webapp/album_votes/service.py`, `src/pimedia/webapp/album_votes/views.py` (entités de lecture : `CampaignView`, `Results`, `HomeState`, `EditionsPage`, chacune avec `to_api()`)
- Modify : `src/pimedia/webapp/errors.py` (ajouter `class AlbumVoteError(ValueError)` ; la faire traduire en 400 comme les autres erreurs de saisie du site : repérer dans `app.py` la fonction `error_reply` et l'étendre) 
- Test : `tests/test_album_votes_service.py` (faux dépôt = vrai `AlbumVotesRepository` sur base temporaire ; faux Subsonic de `tests/fake_subsonic.py` ; horloge injectée)

**Interfaces :**
- Consumes : `AlbumVotesRepository`, `rules.*`, `LibraryCatalog.search(user, query)` et `album_brief(user, album_id)` de `webapp/library/catalog.py`, `Subsonic.open(credentials, "getCoverArt", [("id", cover_id), ("size", 300)])` (cf. `LibraryController.cover`).
- Produces : `AlbumVotes(repository, library, subsonic, clock=time.time)` avec, **admin** (lèvent `Forbidden` si `not user.is_admin`) : `create(user, fields) -> Campaign` (valide titre ≤ `TITLE_MAX`, `top_size ∈ TOP_SIZES`, dates ISO et `opens_on <= closes_on`, visibilité ∈ `VISIBILITIES`) ; `update(user, id, fields) -> Campaign` (`top_size` immuable si `ballot_count > 0`) ; `add_album(user, id, subsonic_album_id) -> CampaignAlbum` (copie titre/artiste/année via `album_brief`, vignette via `getCoverArt` ; en cas d'échec Subsonic sur la vignette, ajoute sans vignette ; si l'album est introuvable, `AlbumVoteError`) ; `remove_album(user, id, album_id) -> bool` ; `open(user, id) -> Campaign` (refus si moins de `top_size` albums, ou si une autre campagne est effectivement ouverte — message nommant celle-ci) ; `close(user, id)` ; `reopen(user, id, closes_on)` (date future obligatoire) ; **voter** : `campaign(user, id=None) -> CampaignView` (sans id : la campagne ouverte, sinon la plus récente close ; contient albums, état effectif, vote de la personne, `limits`) ; `vote(user, campaign_id, album_ids: list) -> Ballot` ; `results(user, campaign_id) -> Results` ; `editions(user, before: int | None) -> EditionsPage` ; `home(user) -> HomeState` ; `cover(user, campaign_id, album_id) -> bytes | None`.
- Règles : `vote` n'accepte que si l'état effectif est `open`, exactement `top_size` identifiants distincts de cette campagne ; sinon `AlbumVoteError`, sans toucher à l'ancien vote. `results` : si `results_visibility == "on_close"` et campagne non close et utilisateur non admin → `Results(visible=False, voters=n)` sans classement. `home` : `kind` = `vote` (ouverte, pas de vote), `voted` (ouverte, vote), `closed` (close depuis ≤ 30 jours et résultats visibles ; contient le n°1), sinon `none`. `HomeState.to_api()` d'une campagne ouverte contient jusqu'à toutes les pochettes (id d'album de campagne, titre, artiste) dans un **ordre mélangé** (graine = id du compte + jour, pour que la rangée soit stable dans la journée).

- [ ] **Step 1 : tests en échec** (un test par comportement) : `test_non_admin_cannot_create` ; `test_create_rejects_bad_top_size_and_dates` ; `test_add_album_copies_fields_and_cover` ; `test_add_album_without_cover_when_subsonic_cover_fails` ; `test_open_needs_enough_albums` ; `test_second_campaign_cannot_open` ; `test_vote_exact_count_and_distinct` (Review Focus 1, vérifier l'ancien vote intact) ; `test_vote_on_last_day_ok_next_day_refused` (3) ; `test_vote_replaces_previous` ; `test_top_size_locked_after_first_vote` ; `test_reopen_needs_future_date` ; `test_results_hidden_before_close_for_voter_shown_for_admin` (4) ; `test_results_points_and_rank_counts` ; `test_home_states` (none/vote/voted/closed, y compris 31 jours après la clôture → `none`) ; `test_home_shuffle_is_stable_within_a_day`.
- [ ] **Step 2 : lancer** → échec. **Step 3 : implémenter** (petites fonctions, une tâche chacune ; la logique de date passe uniquement par `rules.effective_status`). **Step 4 : lancer** → verts.
- [ ] **Step 5 : commit** `feat(votes): service des campagnes, du vote et des résultats`.

### Task 5 : Contrôleur, routes et câblage

**Files :**
- Create : `src/pimedia/webapp/controllers/album_votes.py`
- Modify : `src/pimedia/webapp/app.py` (créer `self.album_votes = AlbumVotes(AlbumVotesRepository(self.db), self.library, self.subsonic)` dans `_build_listening_lists` à côté de `listen_later` ; instancier `AlbumVotesController(self.album_votes)` dans la fonction qui renvoie les contrôleurs et l'ajouter au tuple)
- Test : `tests/test_album_votes_http.py` (`WebAppTestCase`, alice = admin, bob = simple compte)

**Interfaces :**
- Produces (`AlbumVotesController(votes)`, méthodes `(self, request, user[, body])` renvoyant `ok(entité.to_api())`) et routes :
  - `GET /api/votes/campaign?id=` (sans `id` : la courante) ; `GET /api/votes/editions?before=` ; `GET /api/votes/results?id=` ; `GET /api/votes/cover?campaign=&album=` (octets `image/jpeg`, 404 sinon ; cache navigateur long) ; `POST /api/votes/ballot` corps `{campaignId, albumIds}` ; `GET /api/home/votes` ;
  - admin : `POST /api/votes/admin/create`, `/update`, `/album/add`, `/album/remove`, `/open`, `/close`, `/reopen`.
- Toutes les routes exigent la session et, pour les écritures, l'en-tête `X-Requested-With: pmw` (comportement de `post`).

- [ ] **Step 1 : tests en échec** : parcours complet alice (crée, ajoute 5 albums du faux Subsonic, ouvre), bob (voit la campagne, vote, revote, lit la pochette), puis clôture et résultats ; `test_non_admin_cannot_call_admin_routes` : chaque route admin avec un corps valide répond 403 pour bob (Review Focus 2) ; `test_vote_without_csrf_header_refused` ; `test_results_not_exposed_before_close` pour bob (4) ; `test_unauthenticated_gets_401`.
- [ ] **Step 2 : lancer** → échec. **Step 3 : implémenter** le contrôleur (aucune règle) et le câblage. **Step 4 : lancer** `tests.test_album_votes_http tests.test_architecture` → verts (`test_architecture.py` vérifie les couches).
- [ ] **Step 5 : commit** `feat(votes): routes HTTP des campagnes et du vote`.

### Task 6 : Page de vote et classement (front)

**Files :**
- Create : `src/web-pc/static/js/votes.js` (`Views.votes`), `src/web-pc/static/css/votes.css`
- Modify : `src/web-pc/index.html` (balises `<link>` et `<script>` avec `?v={{V}}`, lien de menu `#/votes` avec `data-t="nav.votes"`) ; `src/web-pc/static/js/app.js` (`MusicApp.parse` : `view === "votes"` → `{view, id, admin: rest[0] === "admin"}` ; mettre à jour le commentaire des routes) ; `src/web-pc/static/js/desktop-navigation.js` (libellé et icône `votes` de la même façon que `later`) ; `src/web-pc/static/js/icons.js` (une icône « trophée » ou réutiliser une existante) ; `src/i18n/fr.yaml` (`nav.votes`, `votes.*`)
- Test : `tests/e2e_votes.js` (jsdom, modèle `tests/e2e_desktop_home.js`) ; ajouter `("e2e_votes.js", PC_HARNESS)` dans `tests/run_e2e.py`

**Interfaces :**
- Consumes : routes de la tâche 5 ; `App.el`, `App.t`, `App.post/get` (comme les autres pages) ; `Views.albumGrid` non utilisé (cartes propres, pochette via `/api/votes/cover`).
- Produces : routes `#/votes` (campagne courante) et `#/votes/<id>` ; classe `VotesPage` ; fonction exposée `VotesUI.addToDraft(campaignId, albumId)` et `VotesUI.draft(campaignId) -> number[]` (brouillon dans `localStorage`, clé `votes.draft.<id>`, enveloppé de `try/catch`) utilisés par la rangée d'accueil (tâche 8).

- [ ] **Step 1 : parcours en échec** : (a) campagne ouverte : grille d'albums, clic = ajout au « Mon top N » avec ses points, clic sur un album classé = retrait, au-delà de N message « top complet » ; (b) « Valider » avec top incomplet → message « Il manque k albums… » et **aucun appel réseau** ; (c) validation complète → `POST /api/votes/ballot` avec `albumIds` dans l'ordre ; (d) un vote enregistré pré-remplit le top ; (e) un titre `<b>x</b>` s'affiche en texte (Review Focus 5) ; (f) campagne close avec résultats : barres, points, dépliage du détail par rang ; (g) résultats masqués : message « résultats à la clôture » ; (h) sélecteur d'éditions précédentes (page suivante au bouton) ; (i) le brouillon ignore un album absent de la campagne ; (j) un changement de rang ne redessine pas toute la page (conserver le défilement).
- [ ] **Step 2 : lancer** `node tests/e2e_votes.js <port> <jsdom>` via `python tests/run_e2e.py` (voir README) → échec.
- [ ] **Step 3 : implémenter** la page ; limites (N, longueurs) lues dans la réponse `limits`, jamais codées dans le JS ; ajouter les textes `votes.*` à `fr.yaml`.
- [ ] **Step 4 : lancer** le parcours → vert ; vérifier à la main dans le navigateur à largeur mobile (grille à 1–2 colonnes).
- [ ] **Step 5 : commit** `feat(votes): page de vote et de classement`.

### Task 7 : Écran d'administration (front)

**Files :**
- Create : `src/web-pc/static/js/votes-admin.js` (`VotesAdmin`, monté par `Views.votes` quand `route.admin`)
- Modify : `src/web-pc/index.html` (script) ; `src/web-pc/static/css/votes.css` ; `src/i18n/fr.yaml` (`votes.admin.*`) ; `src/web-pc/static/js/votes.js` (lien « Administrer » visible seulement si `App.user.isAdmin`)
- Test : `tests/e2e_votes.js` (nouveaux cas)

**Interfaces :**
- Consumes : routes `/api/votes/admin/*`, recherche existante `GET /api/search?q=` (albums) pour choisir les albums ; `limits` de la tâche 4.
- Produces : routes `#/votes/admin` (liste des campagnes, bouton « Nouvelle campagne ») et `#/votes/admin/<id>` (formulaire : titre, année, taille du top, deux dates, visibilité, albums en lice avec retrait, boutons Enregistrer / Ouvrir / Clôturer / Rouvrir).

- [ ] **Step 1 : parcours en échec** : un compte non admin n'a ni lien ni accès (la page affiche un refus si on tape l'adresse) ; l'admin crée une campagne (champs envoyés tels quels), cherche un album, l'ajoute puis le retire ; « Ouvrir » refusé affiche l'erreur du serveur à côté du bouton (campagne déjà ouverte / pas assez d'albums) ; le sélecteur de taille propose exactement les valeurs de `limits.topSizes` ; après un vote, le champ taille est désactivé ; l'ajout d'un album déjà présent n'ajoute pas de doublon.
- [ ] **Step 2 : lancer** → échec. **Step 3 : implémenter.** **Step 4 : lancer** → vert.
- [ ] **Step 5 : commit** `feat(votes): écran d'administration des campagnes`.

### Task 8 : Rangée d'invitation sur l'accueil

**Files :**
- Create : `src/web-pc/static/js/home-votes.js` (`HomeVotes`)
- Modify : `src/web-pc/static/js/desktop-home.js` (appeler `HomeVotes` dans `start()` en tête, **sous la reprise** ; ne pas dépasser le gabarit des autres rangées) ; `src/web-pc/index.html` ; `src/web-pc/static/css/votes.css` ; `src/i18n/fr.yaml`
- Test : `tests/e2e_desktop_home.js` (cas ajoutés) ou `tests/e2e_votes.js` si plus simple

**Interfaces :**
- Consumes : `GET /api/home/votes` (`HomeState.to_api()` : `kind`, campagne, `daysLeft`, `voters`, `candidates[]`, `winner`) ; `VotesUI.addToDraft`.
- Produces : trois états rendus selon `kind` ; `none` ne crée aucun nœud. Le « + » d'une pochette appelle `VotesUI.addToDraft` puis `location.hash = "#/votes/<id>"`. Une erreur de chargement n'affecte que cette rangée (bouton « Réessayer », comme `load()` d'`HomePage`).

- [ ] **Step 1 : parcours en échec** : `kind=vote` → rangée de pochettes, jours restants, votants, bouton « Voter » vers `#/votes/<id>`, « + » ajoute au brouillon et navigue ; `kind=voted` → encadré « Vote enregistré · Modifier mon vote » ; `kind=closed` → encadré avec le n°1 et lien classement ; `kind=none` → aucune trace dans le DOM ; une erreur réseau montre « Réessayer » sans toucher aux autres rangées ; titres en texte (pas de HTML).
- [ ] **Step 2 : lancer** → échec. **Step 3 : implémenter.** **Step 4 : lancer** `tests/e2e_desktop_home.js` et `tests/e2e_votes.js` → verts (l'accueil existant ne régresse pas).
- [ ] **Step 5 : commit** `feat(votes): rangée d'invitation au vote sur l'accueil`.

### Task 9 : Documentation, version et suite complète

**Files :**
- Create : `docs/features/votes-annuels.md` (ce que ça fait, où, tests, ce qui n'existe pas / pas vérifié, comme `docs/features/notes-et-commentaires.md`)
- Modify : `src/i18n/versions.yaml` (entrée `1.38`, date du jour, texte pour les gens du site, la plus récente **en premier**) ; `docs/ETAT.md` (section en tête) ; `docs/features/README.md` (ligne d'index) ; `docs/architecture/` si la liste des paquets y est tenue ; `tests/test_versions.py` reste vert

- [ ] **Step 1 : relire `AGENTS.md`** (liste de 23 règles) et cocher chaque point contre le diff ; corriger les écarts.
- [ ] **Step 2 : écrire** la doc, l'entrée de version et la section `ETAT.md` (sans prétendre à une vérification non faite : pas de test sur le vrai Subsonic, rangée d'accueil non vue avec un compte réel).
- [ ] **Step 3 : lancer la suite complète** `docker compose --profile tests run --rm tests` → verte (aucun parcours en échec) ; un échec intermittent connu (YouTube, Bibliothèque, haute fidélité) se relance seul et se signale.
- [ ] **Step 4 : commit** `docs(votes): fonctionnalité, version 1.38 et état du projet`.
- [ ] **Step 5 : s'arrêter avant la PR** : annoncer à l'utilisateur la branche, les résultats des tests et ce qui n'est pas vérifié ; la PR (un sujet, titre et description clairs) et le déploiement (`deploy/pc/push.sh`, sauvegarde préalable comme pour 1.35) ne se font que sur son accord.

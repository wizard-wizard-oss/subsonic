# Vote annuel : choix d'albums par filtres et longues listes — plan de réalisation

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax.

**Goal :** l'admin trouve des albums par filtres (texte, année, style) et les ajoute en bloc ; les votants parcourent tous les albums d'une campagne par pages avec recherche ; classement et accueil adaptés aux longues listes.

**Architecture :** on étend le paquet existant `webapp/album_votes/` (nouveau module `finder.py`, lecture paginée, pochettes à la demande), le dépôt `storage/album_votes.py`, le contrôleur et les trois fichiers front de la fonctionnalité. Migration 35 (la 34 est publiée, intouchable).

**Tech Stack :** Python stdlib + SQLite, JS sans build, jsdom, unittest, Subsonic (`getAlbumList2` byYear/byGenre, `search3`, `getCoverArt`).

**Spec :** `docs/superpowers/specs/2026-11-30-vote-annuel-albums-selection-design.md` (complète `2026-11-30-vote-annuel-albums-design.md`). Lire aussi `AGENTS.md`.

## Global Constraints

- Limites définies une seule fois dans `album_votes/entities.py` et envoyées au front dans `limits` : `MAX_ALBUMS = 1000`, `ALBUMS_PAGE = 48`, `FIND_PAGE = 50`, `FIND_CAP = 1000`, `SUBSONIC_PAGE = 500`, `RESULTS_PAGE = 20`, `HOME_CANDIDATES = 30`, `COVER_MAX_BYTES`.
- Aucun appel Subsonic par album à l'import ; aucune réponse qui contient toute la liste d'albums d'une campagne ; ordre de la grille stable (artiste `normalize`, titre).
- Filtre par label : hors périmètre ; style = valeur exacte de `/api/genres`.
- Droits admin contrôlés dans le service (`require_admin`) ; verrou existant pour toute modification de campagne ; plafond 1 000 albums vérifié sous le verrou.
- AGENTS.md : SQL dans `webapp/storage/` seulement, services renvoient des entités avec `to_api()`, contrôleurs minces, texte des gens via `textContent`, mises à jour partielles, textes en « vous » dans `src/i18n/fr.yaml` (`votes.*`), tests écrits et vus en échec avant le code.
- **CORRECTION (30/11, soir)** : la migration 34 est **publiée et déjà appliquée en production** (le site tourne en 1.39). Elle ne se modifie JAMAIS (AGENTS règle 14). Les colonnes `cover_ref`, `sort_key`, `search_key` et l'index vont dans une **migration 35** (voir Task 5b) ; `tests/data/schema_v34.sql` et le texte de la migration 34 reviennent exactement à leur état publié (commit 499bcfb) ; `tests/data/schema_v35.sql` est créé ; `tests/data/routes.txt` (`WRITE_ROUTES=1`, diff = lignes attendues seulement).
- Commandes de test : `docker compose --profile tests run --rm -v "$PWD/src:/app/src" -v "$PWD/tests:/app/tests" tests python3 -m unittest <modules> -v` ; parcours jsdom : voir la section « Test commands » ci-dessous. Branche `feat/vote-annuel-albums` (celle de la PR 33) ; commits en français avec `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>` ; ni push ni déploiement.

## Review Focus

1. Recherche avec filtres combinés (genre + année + texte) : seuls les albums qui satisfont **tous** les filtres sont renvoyés ; aucun filtre → refus ; plus de 1 000 résultats → `truncated` (T2).
2. Ajout en bloc : album déjà présent jamais en double ; dépassement des 1 000 albums → rien n'est ajouté ; un identifiant envoyé qui n'est pas dans les résultats de la recherche est ignoré/refusé (T2).
3. Pochette à la demande : échec ou réponse non image → 404 et rien d'enregistré ; deuxième demande servie depuis la base sans appel Subsonic (T3).
4. Pagination : offset hors limites, `ids` en trop (> top_size), `q` avec `%`/`_` (caractères LIKE échappés) → réponses 4xx/vides correctes, jamais 500 (T3).
5. Résultats masqués avant clôture : la pagination du classement ne laisse rien fuiter (T4).

## Test commands

Parcours jsdom (voir les rapports précédents de la PR) : `docker compose --profile tests run --rm -v "$PWD/src:/app/src" -v "$PWD/tests:/app/tests" tests python3 -m tests.run_e2e` lance tout ; pour un seul parcours, démarrer le serveur du harnais (`tests/e2e_votes.js` s'enregistre dans `tests/run_e2e.py` avec `PC_HARNESS`) comme le fait `run_journey`, ou adapter la commande si `run_e2e` accepte un nom de script. Dire dans le rapport la commande exacte qui marche.

---

### Task 1 : Base et dépôt (colonnes, import en bloc, lecture paginée)

**Files :** Modify `src/pimedia/webapp/schema.py` (migration 34), `src/pimedia/webapp/album_votes/entities.py`, `src/pimedia/webapp/storage/album_votes.py`, `tests/data/schema_v34.sql` ; Test `tests/test_album_votes_storage.py`.

**Interfaces :**
- Produces (`entities.py`) : constantes de limites ci-dessus ; `CampaignAlbum` gagne `cover_ref: str` (identifiant de pochette Subsonic ; jamais exposé par `to_api`) et son `has_cover` devient « blob présent ou `cover_ref` non vide » ; `limits_api()` envoie `maxAlbums`, `albumsPage`, `findPage`, `resultsPage`, `homeCandidates`. `AlbumDraftRow(subsonic_id, title, artist, year, cover_ref, sort_key, search_key)` (dataclass figée) pour l'import en bloc.
- Produces (`AlbumVotesRepository`) : `add_albums_bulk(campaign_id: int, rows: list[AlbumDraftRow]) -> int` (nombre réellement ajoutés ; ignore les `subsonic_id` déjà présents ; une transaction) ; `album_count(campaign_id) -> int` ; `albums_page(campaign_id, offset: int, size: int, query_key: str = "") -> list[CampaignAlbum]` (tri `sort_key`, `id` ; `query_key` : sous-chaîne de `search_key`, avec échappement de `%`, `_` et `\` dans la clause LIKE) ; `albums_by_ids(campaign_id, ids: list[int]) -> list[CampaignAlbum]` ; `albums_matching_count(campaign_id, query_key) -> int` ; `known_subsonic_ids(campaign_id) -> set[str]` ; `save_cover(campaign_id, album_id, blob: bytes) -> None` ; `cover_ref(campaign_id, album_id) -> str | None`. `add_album` (existant) reçoit `cover_ref`, `sort_key`, `search_key`.
- Migration 34 (en place) : colonnes `cover_ref TEXT NOT NULL DEFAULT ''`, `sort_key TEXT NOT NULL DEFAULT ''`, `search_key TEXT NOT NULL DEFAULT ''` sur `vote_campaign_albums`, index `(campaign_id, sort_key, id)`. La campagne 2026 préparée en brouillon reste inchangée.

- [ ] **Step 1 : tests en échec** — `test_bulk_add_skips_existing_subsonic_ids_and_counts`; `test_bulk_add_is_one_transaction` (une ligne invalide annule tout) ; `test_albums_page_is_sorted_by_sort_key_then_id_and_paged` ; `test_albums_page_query_matches_search_key_and_escapes_like_characters` (une requête `%` ou `_` ne matche pas tout) ; `test_albums_by_ids_only_returns_that_campaign` ; `test_has_cover_true_with_only_a_cover_ref` ; `test_save_cover_then_cover_returns_bytes` ; migration : le test de migration 34 existant reste vert et `schema_v34.sql` régénéré (vérifier qu'il ne contient aucune donnée) ; `test_all_migrations_give_the_same_schema` vert.
- [ ] **Step 2 : lancer** `tests.test_album_votes_storage tests.test_database_migrations` → échec.
- [ ] **Step 3 : implémenter** (SQL ici seulement ; `sort_key`/`search_key` reçus déjà calculés par l'appelant, pas de `normalize` dans le dépôt).
- [ ] **Step 4 : lancer** les mêmes tests + `tests.test_album_votes_rules tests.test_architecture tests.test_code_size` → verts.
- [ ] **Step 5 : commit** `feat(votes): colonnes de tri, de recherche et de pochette, import en bloc`.

### Task 2 : Recherche d'albums et import (service)

**Files :** Create `src/pimedia/webapp/album_votes/finder.py` ; Modify `src/pimedia/webapp/library/catalog.py` (méthode publique), `src/pimedia/webapp/album_votes/admin.py`, `src/pimedia/webapp/album_votes/service.py`, `src/pimedia/webapp/album_votes/views.py` ; Test `tests/test_album_votes_finder.py` (nouveau), `tests/test_album_votes_service.py`.

**Interfaces :**
- Consumes : `Library.genres(user)`, `Library._album_list(user, kind, size, offset, extra)` et le client Subsonic via la bibliothèque (ne crée aucun second client) ; `pimedia.shared.text.normalize` ; `AlbumVotesRepository` de la tâche 1.
- Produces (`catalog.py`) : `Library.album_source(user, kind: str, size: int, offset: int, extra: tuple = ()) -> list[dict]` — méthode **publique** qui renvoie des fiches (`album_card`) pour `byYear` (extra `fromYear`/`toYear`), `byGenre` (`genre`) et `search` (texte, via `search3` avec `albumCount`/`albumOffset`), pour que le finder n'appelle pas une méthode privée.
- Produces (`finder.py`) : `AlbumFinder(library, clock=time.time, ttl=300)` avec `find(user, filters: Filters) -> FoundAlbums` ; `Filters(q: str, year_from: int | None, year_to: int | None, genre: str)` (dataclass figée, hashable, `from_body(dict)` qui valide : au moins un filtre, entiers, `year_from <= year_to`, textes bornés) ; `FoundAlbums(albums: tuple[FoundAlbum, ...], truncated: bool)` ; `FoundAlbum(subsonic_id, title, artist, year, genre, cover_ref)` ; la source est choisie comme dans la spec ; lectures par pages de `SUBSONIC_PAGE` jusqu'à `FIND_CAP` ; filtres restants appliqués localement avec `normalize` ; tri artiste/année/titre ; résultat mis en cache mémoire (compte + filtres, `ttl` secondes).
- Produces (service/facade `AlbumVotes`, toutes `require_admin` + verrou pour les écritures) : `find(user, campaign_id, filters_body: dict, offset: int) -> FoundPage` (page de `FIND_PAGE`, chaque album avec `inCampaign: bool` d'après `known_subsonic_ids`, plus `total`, `truncated`, `offset`) ; `genres(user) -> list[str]` (délègue à la bibliothèque, admin seulement) ; `add_found(user, campaign_id, body: dict) -> AddResult` avec `body = {filters…, ids: [...]}` **ou** `{filters…, all: true, exclude: [...]}` ; `AddResult(added: int, already: int, total_albums: int)`. L'ajout relit les fiches dans le cache du finder (relance la recherche si absente), ignore tout identifiant absent des résultats, saute les albums déjà présents, refuse sans rien ajouter si `album_count + à_ajouter > MAX_ALBUMS` (`AlbumVoteError("votes.too_many_albums", free=…)`), calcule `sort_key`/`search_key` avec `normalize`, appelle `add_albums_bulk`.
- `add_album` existant : applique aussi le plafond, renseigne `cover_ref`, `sort_key`, `search_key`.

- [ ] **Step 1 : tests en échec** — finder : `test_requires_at_least_one_filter`; `test_genre_source_then_local_year_and_text_filters` (faux Subsonic de `tests/fake_subsonic.py` : si besoin y ajouter `byYear`/`byGenre`/`search3` paginés et des albums supplémentaires de 2026 avec styles variés, sans casser les autres tests) ; `test_year_range_source` ; `test_text_only_uses_search` ; `test_results_sorted_by_artist_year_title` ; `test_cap_sets_truncated` (FIND_CAP abaissé par injection) ; `test_results_cached_for_pagination` (second appel sans nouvel appel Subsonic). service : `test_find_marks_albums_already_in_campaign`; `test_non_admin_cannot_find_or_add` ; `test_add_found_by_ids_ignores_ids_not_in_results` (Review Focus 2) ; `test_add_found_all_minus_exclude` ; `test_add_found_twice_adds_only_missing` ; `test_add_found_over_cap_adds_nothing` ; `test_add_found_makes_no_cover_calls` (aucun `getCoverArt` pendant l'import) ; `test_filters_validation_errors_are_albumvote_errors`.
- [ ] **Step 2 : lancer** les modules concernés → échec. **Step 3 : implémenter** (petites fonctions ; pas de SQL ; limites depuis `entities.py`). **Step 4 : lancer** → verts + `tests.test_architecture tests.test_code_size tests.test_album_votes_storage`.
- [ ] **Step 5 : commit** `feat(votes): recherche d'albums par filtres et import en bloc`.

### Task 3 : Albums paginés et pochettes à la demande

**Files :** Modify `src/pimedia/webapp/album_votes/service.py`, `views.py`, `campaigns.py`, `src/pimedia/webapp/controllers/album_votes.py`, `tests/data/routes.txt` ; Test `tests/test_album_votes_service.py`, `tests/test_album_votes_http.py`.

**Interfaces :**
- Produces (facade) : `albums(user, campaign_id, offset: int, query: str, ids: list | None) -> AlbumsPage` — lecture pour tout compte qui voit la campagne (brouillon : admin seulement), `size = ALBUMS_PAGE`, `offset ≥ 0` borné, `query` normalisé puis `albums_page(..., query_key)`, `ids` (au plus `top_size`, sinon `AlbumVoteError`) ⇒ `albums_by_ids` ; réponse `{albums, total (selon q), offset, pageSize}`.
- `CampaignView` : **ne contient plus la liste des albums** ; contient `albumCount`, `limits`, `rankPoints`, le vote de la personne **avec les fiches de ses albums classés** (`ballot: {albumIds, albums}`), état effectif, etc. (mettre à jour `to_api`).
- Cover : `AlbumVotes.cover(user, campaign_id, album_id) -> bytes | None` — blob en base, sinon `cover_ref` ⇒ `getCoverArt` taille 300 via le client Subsonic existant, refus si le `Content-Type` n'est pas `image/*` ou si la taille dépasse `COVER_MAX_BYTES` (lecture bornée), enregistrement via `save_cover` ; échec ⇒ `None`, rien d'enregistré.
- Routes (contrôleur mince) : `GET /api/votes/albums?campaign=&offset=&q=&ids=` ; le contrôleur analyse `ids` (liste d'entiers séparés par des virgules, `int_param` strict pour le reste) ; routes admin ajoutées : `GET /api/votes/admin/genres`, `GET /api/votes/admin/find` (paramètres `campaign`, `q`, `yearFrom`, `yearTo`, `genre`, `offset`), `POST /api/votes/admin/add-found` (corps de `add_found`). Régénérer `tests/data/routes.txt`.
- Mise à jour des tests existants qui lisaient `albums` dans la vue de campagne (service, HTTP, et plus tard les parcours).

- [ ] **Step 1 : tests en échec** — `test_albums_page_paginates_and_searches_accent_insensitively`; `test_albums_page_draft_hidden_from_non_admin`; `test_albums_ids_limited_to_top_size`; `test_albums_offset_out_of_range_and_negative` et `q` avec `%`/`_` (Review Focus 4) ; `test_campaign_view_has_no_album_list_but_count_and_ballot_albums`; `test_cover_fetched_on_demand_then_served_from_db` (compteur d'appels faux Subsonic = 1 après deux demandes) ; `test_cover_failure_or_non_image_returns_404_and_stores_nothing` (Review Focus 3) ; HTTP : les 4 nouvelles routes (401 sans session, 403 admin pour find/genres/add-found, entiers invalides → 400, jamais 500) ; une campagne de 120 albums importée en bloc se lit en 3 pages de 48.
- [ ] **Step 2 : lancer** → échec. **Step 3 : implémenter.** **Step 4 : lancer** `tests.test_album_votes_service tests.test_album_votes_http tests.test_webapp tests.test_webapp_routes tests.test_architecture tests.test_code_size` → verts.
- [ ] **Step 5 : commit** `feat(votes): albums paginés avec recherche et pochettes à la demande`.

### Task 4 : Classement paginé et accueil

**Files :** Modify `service.py`, `views.py`, `controllers/album_votes.py` ; Test `tests/test_album_votes_service.py`, `tests/test_album_votes_http.py`.

**Interfaces :**
- `Results` : paginé — `results(user, campaign_id, offset: int = 0) -> Results` renvoie `standings` de `RESULTS_PAGE` à partir de `offset`, `total`, `offset`, `pageSize` ; mêmes règles de visibilité (masqué ⇒ aucun classement, aucune fuite via `offset`). Route `GET /api/votes/results?id=&offset=`.
- `HomeState` (état `vote`) : au plus `HOME_CANDIDATES` candidats (mélange existant, graine compte + jour, sur l'ensemble des albums puis troncature) et `albumCount` ; état `closed` inchangé. Pour le mélange sur de longues listes : lire tous les ids/titres légers en une requête (pas de pochette) ou un échantillon déterministe ; ne pas charger les blobs.
- [ ] **Step 1 : tests en échec** — `test_results_are_paged_with_total`; `test_results_offset_for_hidden_results_leaks_nothing` (Review Focus 5) ; `test_results_albums_without_votes_come_last`; `test_home_vote_state_limits_candidates_and_gives_album_count` ; `test_home_shuffle_still_stable_within_a_day`.
- [ ] **Step 2–4 :** échec, implémenter, vert (`tests.test_album_votes_service tests.test_album_votes_http tests.test_architecture tests.test_code_size`).
- [ ] **Step 5 : commit** `feat(votes): classement paginé et rangée d'accueil limitée`.

### Task 5 : Page de vote paginée (front)

**Files :** Modify `src/web-pc/static/js/votes.js`, `votes-ballot.js`, `votes-shared.js`, `votes-results.js`, `src/web-pc/static/css/votes.css`, `src/i18n/fr.yaml` ; Test `tests/e2e_votes.js`.

**Interfaces :** Consumes `GET /api/votes/albums`, la vue de campagne sans liste d'albums (`albumCount`, `ballot.albums`), `GET /api/votes/results?offset=` (tâches 3-4). Produces : grille paginée (48, bouton « Afficher plus » ou pages, au choix cohérent avec la bibliothèque : « Afficher plus ») avec zone de recherche (envoi après saisie, sans rechargement de la page entière, ignore les réponses périmées) ; un cache `Map` id → fiche des albums déjà vus ; `VotesUI.draft` conserve des identifiants et les fiches manquantes sont lues via `?ids=` ; classement : 20 premiers + « Afficher plus ». Aucune limite en dur dans le JS (`limits`).

- [ ] **Step 1 : parcours en échec** : 120 albums ⇒ 48 d'abord, « Afficher plus » ajoute les suivants sans effacer le top ni le défilement ; la recherche filtre (« Aurore » trouve ses albums, sans accent aussi) et une réponse périmée n'écrase pas une plus récente (deux saisies rapides) ; un album classé n'appartenant pas à la page courante reste dans « Mon top N » avec sa pochette et ses points ; brouillon avec ids hors page ⇒ fiches récupérées par `ids` ; le « + » de l'accueil pour un album non chargé fonctionne ; classement paginé (20 puis suite) ; titre `<b>` en texte ; aucune requête réseau pour « Valider » incomplet (inchangé) ; nombre total « 143 albums » affiché.
- [ ] **Step 2–4 :** échec, implémenter, vert (`e2e_votes`, `e2e_desktop_home`, `e2e_mobile`, `e2e_desktop_page` + `tests.test_architecture tests.test_code_size`). `e2e_desktop_page.js` est connu pour être intermittent (relancer seul, 2 fois max).
- [ ] **Step 5 : commit** `feat(votes): page de vote paginée avec recherche`.

### Task 6 : Panneau admin « Trouver des albums » (front)

**Files :** Create `src/web-pc/static/js/votes-admin-finder.js` ; Modify `votes-admin-albums.js` (liste paginée des albums de la campagne via `GET /api/votes/albums`), `votes-admin-form.js` (monte le panneau), `src/web-pc/index.html`, `votes.css`, `fr.yaml` ; Test `tests/e2e_votes.js`.

**Interfaces :** Consumes `GET /api/votes/admin/genres`, `/admin/find`, `POST /api/votes/admin/add-found`, `limits`. **Ajout demandé par l'utilisateur (30/11) : « il faut juste prendre l'année de sortie »** : en tête du panneau, un gros bouton « Importer tous les albums sortis en <année de la campagne> » (une seule action : envoie `{yearFrom: année, yearTo: année, all: true, exclude: []}` à `add-found`, affiche « N albums ajoutés, M déjà présents », puis la liste des albums de la campagne se rafraîchit) ; les filtres (texte, plage d'années, style) et les cases à cocher restent dessous pour affiner ; le champ année du panneau est pré-rempli avec l'année de la campagne. Produces : panneau avec champs texte, année de/à, liste déroulante des styles (valeurs de `/admin/genres`), bouton « Rechercher » ; résultats par pages de 50 avec cases à cocher, **toutes cochées par défaut** sur l'ensemble des résultats (toutes pages) : le navigateur retient seulement l'ensemble des albums **décochés** et un seul bouton « Ajouter les N albums cochés » envoie `{filters, all: true, exclude}` (N = total moins décochés moins déjà présents) ; un bouton « Tout décocher » passe en **mode manuel** (rien de coché, on coche album par album) où le même bouton envoie `{filters, ids}` ; un bouton « Tout cocher » revient au mode par défaut ; albums `inCampaign` marqués et non cochables, exclus du décompte ; message « plus de 1 000 résultats, affinez » si `truncated` ; erreurs du serveur (`votes.too_many_albums` avec `free`, filtre manquant…) affichées près des boutons ; mises à jour partielles. L'ajout un par un via recherche existante est conservé ou remplacé par ce panneau (garder la recherche rapide par texte actuelle si elle est déjà utilisée par des tests, sinon la fusionner dans le panneau — le dire dans le rapport).

- [ ] **Step 1 : parcours en échec** : sans filtre ⇒ message d'erreur sans appel d'ajout ; recherche par année 2026 ⇒ liste, total, pages ; style dans la liste = valeurs du serveur ; cocher 2 albums puis « Ajouter la sélection » ⇒ corps `{filters, ids}` ; « Ajouter les N résultats » ⇒ corps `{filters, all: true, exclude: [...]}` ; albums déjà présents marqués ; dépassement ⇒ message avec le nombre de places ; titres en texte ; la liste des albums de la campagne est paginée et « Retirer » fonctionne encore (`removed:false` géré).
- [ ] **Step 2–4 :** échec, implémenter, vert. **Step 5 : commit** `feat(votes): panneau « Trouver des albums » pour l'admin`.

### Task 7 : Documentation, version, suite complète

**Files :** Modify `docs/features/votes-annuels.md`, `docs/ETAT.md`, `src/i18n/versions.yaml` (compléter l'entrée 1.38 : l'admin choisit les albums par filtres ; les votants parcourent la liste complète avec recherche), `docs/architecture/README.md` si besoin.

- [ ] **Step 1 :** relire AGENTS.md (23 règles) contre `git diff main...HEAD` de cette extension ; corriger ce qui est trivial, lister le reste.
- [ ] **Step 2 :** mettre à jour la fiche (filtres, plafond, pochettes à la demande, pagination, ce qui n'existe pas : label, familles de styles), `ETAT.md`, l'entrée 1.38.
- [ ] **Step 3 :** reconstruire l'image (`docker compose --profile tests build tests`) puis lancer la suite complète (`docker compose --profile tests run --rm tests`, en arrière-plan, attentes bornées) ; relancer seul un parcours intermittent connu (max 2 fois). `tests/data/routes.txt` et `schema_v34.sql` à jour.
- [ ] **Step 4 :** commit `docs(votes): choix d'albums par filtres, version 1.38`. Ne pas pousser.

### Task 5b : Migration 35 à la place de la modification de la migration 34 (correctif de plan)

**Pourquoi :** la tâche 1 a modifié la migration 34 en place, la croyant non publiée ; elle l'est (production en 1.39). Une base de production déjà en schéma 34 n'aurait jamais reçu les colonnes.

**Files :** Modify `src/pimedia/webapp/schema.py` (rétablir le texte de la migration 34 **à l'identique** de `git show 499bcfb:src/pimedia/webapp/schema.py`, ajouter une migration 35), `tests/data/schema_v34.sql` (identique à 499bcfb), Create `tests/data/schema_v35.sql` ; Test `tests/test_album_votes_storage.py`, `tests/test_database_migrations.py`.

- Migration 35 : `ALTER TABLE vote_campaign_albums ADD COLUMN cover_ref TEXT NOT NULL DEFAULT ''`, idem `sort_key` et `search_key`, index `(campaign_id, sort_key, id)`, puis rattrapage des lignes existantes : `sort_key = lower(artist) || ' ' || lower(title)`, `search_key = lower(title) || ' ' || lower(artist)` (approximation sans accents pour les albums ajoutés avant la 35 ; le dire en commentaire SQL, sans point-virgule dans les commentaires, cf. test_comments_never_contain_a_semicolon).
- [ ] **Step 1 : tests en échec** — migration : partir d'une base `MIGRATIONS[:34]` remplie (compte, campagne seedée + une campagne avec 2 albums, un vote avec picks) ; après `MIGRATIONS` : mêmes lignes, `foreign_key_check` vide, colonnes présentes, rattrapage `sort_key`/`search_key` non vides pour les albums existants, `cover_ref` vide ; `test_all_migrations_give_the_same_schema` vert avec `schema_v35.sql` ; `git diff 499bcfb -- tests/data/schema_v34.sql` vide et le texte de la migration 34 identique à 499bcfb (test d'immuabilité si le projet en a un ; sinon le vérifier dans le rapport).
- [ ] **Step 2–4 :** échec, implémenter, vert (`tests.test_album_votes_storage tests.test_database_migrations tests.test_webapp tests.test_architecture tests.test_code_size` + modules vote).
- [ ] **Step 5 : commit** `fix(votes): colonnes de recherche dans une migration 35, la 34 reste intacte`.

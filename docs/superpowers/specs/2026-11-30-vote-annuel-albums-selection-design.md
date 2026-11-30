# Vote annuel : choisir les albums par filtres et voter sur une longue liste (complément de conception)

Date : 30/11/2026 · Complète `2026-11-30-vote-annuel-albums-design.md` (qui reste la référence) · Même PR (33), version 1.38.

## Intention

L'admin ne connaît pas tous les albums de 2026 de la bibliothèque : il doit pouvoir **trouver des albums par filtres**
(texte album/artiste, année ou plage d'années, style) et les ajouter en bloc ou un par un, et **tous les albums
retenus doivent être affichés** aux votants, même s'ils sont des centaines.

## Objectifs

- Panneau admin « Trouver des albums » : filtres combinables, résultats paginés avec cases à cocher, « Ajouter la
  sélection » et « Ajouter les N résultats » ; albums déjà présents marqués et jamais ajoutés deux fois.
- Import **instantané** : on ne demande pas la pochette de chaque album à l'ajout.
- Pochettes : copie en base **à la première demande**, à partir de l'identifiant de pochette Subsonic gardé dans la
  campagne ; une fois en base, la campagne n'en dépend plus.
- Page de vote : tous les albums, par pages de 48, triés par artiste puis titre, avec recherche titre/artiste ;
  « Mon top N » indépendant de la page affichée.
- Classement paginé (20 premiers, puis la suite) ; rangée d'accueil limitée à 30 albums mélangés + lien « Voir les N
  albums ».
- Plafond : 1 000 albums par campagne.

## Hors périmètre

- **Filtre par label** : Subsonic ne fournit pas le label et le site ne le connaît que par MusicBrainz/Discogs,
  une requête par album, lente et peu fiable. À traiter dans une fonctionnalité séparée (index des labels, cf.
  `docs/features/navigation-labels.md`).
- Familles de styles (« grands styles ») : seul le style exact de la bibliothèque est filtrable.
- Mise à jour automatique d'une campagne quand la bibliothèque change : l'admin relance l'ajout, qui n'ajoute que
  les albums manquants.

## À ne pas faire

- Appeler Subsonic une fois par album pendant l'import ; charger toute la liste d'albums d'une campagne dans une
  seule réponse ; remélanger l'ordre des albums à chaque page (l'ordre de la grille est stable : artiste, titre).

## Comportement

### Recherche d'albums (admin)

Entrée : `q` (texte, facultatif), `yearFrom`, `yearTo` (facultatifs, entiers), `genre` (facultatif, valeur exacte de
`/api/genres`). Au moins un filtre est obligatoire (sinon refus : « Choisissez au moins un filtre »).

Source choisie par le serveur : `genre` donné → liste Subsonic par style (`byGenre`) ; sinon `yearFrom`/`yearTo` donné →
liste par année (`byYear`, plage) ; sinon texte → `search3` (albums). Les autres filtres s'appliquent ensuite sur les
fiches reçues (année dans la plage, style identique après `normalize`, texte contenu dans titre ou artiste après
`normalize`). Lectures Subsonic par pages de 500 (limite `SUBSONIC_PAGE`) jusqu'à `FIND_CAP` = 1 000 résultats ou fin de
liste ; au-delà, `truncated: true` (« plus de 1 000 résultats, affinez »). Résultats triés par artiste (`normalize`),
année, titre. Les résultats d'une même recherche sont gardés quelques minutes en cache mémoire (clé : compte + filtres)
pour paginer sans réinterroger Subsonic. Réponse : `{albums (50 par page, avec `inCampaign`), total, truncated, offset}`.

### Ajout

- « Ajouter la sélection » : identifiants cochés (parmi les résultats de la recherche courante).
- « Ajouter les N résultats » : tous les résultats des filtres, moins les identifiants décochés (`exclude`).
- Dans les deux cas le serveur relit les fiches dans le cache de recherche (ou relance la recherche) : il ne fait
  confiance qu'à des albums présents dans les résultats, jamais à un titre envoyé par le navigateur.
- Dépassement de 1 000 albums : refus avec le nombre de places restantes, rien n'est ajouté.
- L'ajout un par un existant (`album/add`) reste, avec le même plafond ; il conserve la copie immédiate de la pochette.
- Droits, verrou et règles du cycle de vie inchangés (ajout permis même après le premier vote).

### Albums d'une campagne

Colonnes en base ajoutées à `vote_campaign_albums` : `cover_ref` (identifiant de pochette Subsonic), `sort_key` et
`search_key` (calculés à l'ajout avec `normalize`). Lecture paginée : `offset` + taille de page (48, limite serveur),
`q` filtre `search_key` (contient), tri `sort_key` puis id. Lecture par identifiants (`ids`, au plus `top_size`)
pour les albums d'un brouillon ou d'un vote qui ne sont pas dans la page affichée.

### Pochettes à la demande

La route de pochette d'une campagne : blob en base s'il existe ; sinon, si `cover_ref` est connu, demande à Subsonic
(taille 300), vérifie `Content-Type: image/*` et une taille maximale (`COVER_MAX_BYTES`), l'enregistre puis la sert ;
en cas d'échec : 404 sans rien enregistrer (nouvel essai à la visite suivante). `hasCover` = blob présent ou
`cover_ref` connu.

### Votants, classement, accueil

- La vue de campagne n'envoie plus la liste des albums : `albumCount`, le vote de la personne avec les fiches de ses
  albums classés, et les limites. Les albums viennent de la lecture paginée.
- Classement : `offset`/pages de 20 (`RESULTS_PAGE`), total envoyé ; mêmes règles de visibilité qu'avant.
- Accueil, état « vote » : au plus 30 candidats (`HOME_CANDIDATES`), mélangés comme avant (graine compte + jour),
  `albumCount` pour le lien « Voir les N albums ».
- L'écran admin d'une campagne liste ses albums avec la même lecture paginée (boutons « Retirer »).

## Contraintes du dépôt

Celles de la conception principale. Limites nouvelles (`MAX_ALBUMS` 1 000, `ALBUMS_PAGE` 48, `FIND_PAGE` 50,
`FIND_CAP` 1 000, `SUBSONIC_PAGE` 500, `RESULTS_PAGE` 20, `HOME_CANDIDATES` 30, `COVER_MAX_BYTES`) définies **une
seule fois** dans `album_votes/entities.py` et envoyées au front dans `limits`. Migration 34 modifiée en place (non
publiée) ; `tests/data/schema_v34.sql` et `tests/data/routes.txt` régénérés. Aucun SQL hors `webapp/storage/` ;
une seule classe cliente Subsonic (on ajoute les méthodes manquantes à la bibliothèque existante).

## Décisions du concepteur (à vérifier)

- Pas de filtre par label ; style exact uniquement.
- Plafond de 1 000 albums par campagne et par recherche.
- Ordre de la grille : artiste puis titre (stable), pas mélangé.
- Pochette récupérée à la première demande, pas à l'import.

## Laissé au constructeur

Nom exact des routes et des méthodes, durée du cache de recherche (quelques minutes), gabarit visuel du panneau.

# Artistes proches

Depuis la 1.43, les fiches artiste et album affichent le bloc « Artistes similaires » juste sous les boutons.
Les pastilles s'adaptent à la largeur et occupent au plus deux lignes au départ. « Afficher plus » ouvre la suite
en place, puis « Réduire » revient aux deux lignes. Chaque pastille ouvre la fiche correspondante.
Sur l'album, la recherche utilise l'identité ID3 de l'artiste crédité par Subsonic. Le lien dans l'en-tête
continue d'ouvrir le dossier parent. Sans identité ID3, le bloc est absent.

La 1.42.1 donne la priorité aux correspondances dans l'index local et termine leur résolution dès que la sélection
est suffisante. Les mix et radios suivent les relations en cache à chaque niveau, sans attendre un complément externe.
Sur la fiche, le chargement, l'absence de correspondance et l'échec temporaire sont distingués. Le parcours jsdom
`e2e_artist_similarities.js` vérifie ces états et `e2e_mix_playlist.js` vérifie l'enregistrement à quatre niveaux.

## Fonctionnement

Une seule fonction dans `webapp/artist_similarities/service.py` construit et relit les relations musicales publiques.
`Library.similar_artists` sert les fiches artiste et album et le « Parce que vous avez écouté… » de l'accueil personnel ;
les mix, les radios et le radar « Autour de… » reçoivent la même instance. Une découverte faite depuis l'accueil
alimente donc le même cache que les autres écrans. L'historique et les droits des comptes restent personnels.

Le cache passe en premier. Les relations Last.fm importées gardent leur priorité et n'expirent pas. Les compléments
encore non consultés sont interrogés même si la liste existante est déjà longue : Deezer apporte des proches,
puis MusicBrainz des artistes partageant les deux genres
musicaux les plus votés de l'artiste. Il s’abstient si deux genres ne sont pas documentés et vérifie leur présence exacte chez les candidats. MusicBrainz n'est pas présenté comme un moteur de similarité d'écoute.
Chaque fournisseur conserve son client unique, sa cadence et son cache HTTP existants (sept jours pour ces recherches).
Le rapprochement de noms utilise `shared.text.normalize`, avec rejet des homonymes ambigus.

`ArtistRelationsCache`, dans `artist_similarities/cache.py`, centralise le nom des clés, l'union, le dédoublonnage,
la réciprocité et les états de consultation. Cette classe n'appelle aucun service distant. Le service d'enrichissement
appelle les trois clients existants, puis lui confie leurs entités.

L'union reste dans `music_metadata`, sous `artist-relations:`, sans purge ni expiration. Les nouvelles réponses
ajoutent des relations et des provenances ; elles ne retirent jamais les anciennes. Pour chaque complément sont
gardés la tentative, le dernier succès, la prochaine tentative et l'erreur éventuelle. `complete` devient vrai après
deux consultations réussies, même vides. Les caches anciens sans ces états sont enrichis à leur prochaine utilisation.
Une consultation réussie est réutilisée sept jours ; un échec impose une pause d'une minute. Les limites sont
définies dans `artist_similarities/entities.py`.

Une relation directe A → B ajoute B → A avec ses sources marquées comme inverses, sans score inventé et sans
copier les états de consultation de A vers B. Une confirmation directe ultérieure retire la mention inverse pour
la source concernée. Les relations directes sont prioritaires, Last.fm en tête. Les deux sens sont enregistrés dans
la même transaction ; les voisins restent à compléter auprès de leurs propres fournisseurs. Les anciennes relations
déjà réunies reçoivent leurs inverses à leur prochaine utilisation, sans appel réseau pour cette étape.
Les listes distantes sont bornées ; la résolution locale parcourt des lots de 100 et s'arrête dès qu'il y a assez
de résultats. Un même artiste local n'est jamais affiché deux fois si plusieurs identités publiques lui correspondent.

Seuls les artistes accessibles au compte et trouvés sans ambiguïté dans Subsonic sont affichés ou joués.
Les résolutions locales sont gardées une heure par compte. Les fiches affichent les provenances traduites au survol,
sans reconstruire la page. Les textes des artistes passent par les nœuds de texte habituels.

## Conservation du cache Subsonic

`deploy/pc/lastfm_cache` archive les deux générations `lastfmcache2` et `lastfmcache`, XML et métadonnées, même
expirés. L'archive est privée, vérifiée fichier par fichier par SHA-256 et avec le CRC gzip. Elle exclut la
configuration et les comptes Subsonic. Aucun fichier original n'est modifié ou purgé.

L'import garde une copie brute, nommée par son empreinte, dans `lastfm-archives/` à côté de `webapp.db`. Une base temporaire prépare les réponses, puis une courte
transaction les ajoute dans `lastfm-preserved:` ; répéter l'import fait une union.
Biographies, pochettes et autres réponses restent disponibles dans l'archive brute, sans être projetées par cet import.
L'absence de réponses similaires valides ou une erreur empêche la validation de la transaction.

Le marqueur final désactive les consultations Last.fm payantes du site. Il ne modifie ni les réglages ni le
scrobbling de Subsonic. Les radios utilisent alors le graphe conservé et les titres locaux, sans `getSimilarSongs2`.
Le contournement évite `getArtistInfo2`, qui peut sinon consulter le cache du vrai groupe « Null » après l'échec
de la résolution canonique d'un autre artiste. Le vrai groupe Null reste une identité conservée.

## Code et vérifications

- Bloc partagé dans `static/js/similar-artists.js`. Les fiches consultent la même route `GET /api/artist/similar`.
  `Folders.album` fournit l'identité ID3 conservée lors de la lecture de l'album.
- Le parcours `e2e_artist_similarities.js` couvre le placement, le dépliage, le changement de largeur et les états
  de recherche. `test_webapp_folders.py` et `test_artist_similarities_http.py` vérifient l'identité ID3 et les résultats communs.

- Clients uniques : `shared/providers/deezer.py`, `shared/providers/musicbrainz/`, `webapp/providers/lastfm.py`.
- Projection XML et union Last.fm : `lastfm_entities.py`, `lastfm_preserved.py` ; index d'identités commun
  dans `shared/providers/artists.py`, partagé avec l'union des suggestions de plusieurs sources.
- Tests écrits et observés en échec avant le comportement : `test_preserved_lastfm.py`,
  `test_artist_relations_cache.py`, `test_artist_similarities.py`, `test_related_providers.py`, `test_artist_similarities_http.py`,
  `test_lastfm_cache_archive.py`, `test_lastfm_cache_import.py`, `e2e_artist_similarities.js`.
- Parcours existants concernés : mix/radios, accueil personnel, radar et architecture.

La copie réelle vérifiée contient 88 838 fichiers : 6 986 réponses similaires, 5 234 noms d'artistes et
544 898 relations ajoutées dans une base de contrôle. Negazione n'y a pas de réponse propre : il doit donc
être construit depuis les compléments, sans réutiliser les proches de Null.

Revue demandée : aucun nouveau transport ni second client. Les anciennes règles de voisins dans `Library` et
`Mixes` délèguent au service commun. L’index nom/MBID est mutualisé. Le contrôle réel a ramené le verrou
d’écriture de l’import à 0,83 seconde pour 544 898 relations, avec préparation hors de la base active.

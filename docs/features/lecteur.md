# Lecteur et file d'attente (site web)

## Ce que ça fait
- Pendant le chargement d'un titre, la mise en mémoire tampon ou l'attente du prochain flux d'un fondu (1.65.2),
  un cercle animé entoure le bouton Lecture et une indication s'affiche sur la barre de progression.
  Le lecteur retire l'indication lorsque le flux est prêt, sur pause ou en cas d'erreur. Le chargement anticipé
  d'un fondu affiche l'indication quand le passage au titre suivant est demandé.
- Barre du bas : précédent/lecture/suivant, position, volume (gardé dans le navigateur), pochette et titre, boutons file
  et paroles. Raccourcis : Espace, N, P, ← →, S (mélanger), R (répétition), M (son), / (recherche), A (barre),
  C (salon), L (paroles), ? (aide), Échap.
- Moteur (`engine.js`) : audio du navigateur (flux Subsonic relayé par le site `/api/stream`, droit `stream`), son Jamendo,
  ou lecteur officiel YouTube, vidéo en haut du panneau de droite. Media Session (touches multimédia).
- **File d'attente** (`queue.js`) : s'ouvre au survol du lecteur (0,7 s) ou au bouton ☰ ; colonnes pochette (27/10/2026), titre, album, artiste,
  durée, genre, année, format ; « N titres • durée » ; « Vider la suite » ; « Annuler » (20 niveaux) ; glisser-déposer des
  lignes (poignée ⋮⋮) ou Alt+↑/↓ ; Entrée lit, Suppr retire ; fermeture au clic ailleurs, Échap.
- **Écoute signalée à Subsonic** : « en cours » au démarrage de chaque titre Subsonic, « écoutée » après la moitié du titre
  ou 4 minutes réellement écoutées (un saut en avant ne compte pas). Voir `ecoute-en-cours.md`.

## Commandes comme dans Subsonic (1.34)
- Barre (`player-bar.js`) : cœur du titre en cours, mélanger la suite, répétition à trois états (désactivée, toute la
  file, ce titre ; gardée dans le navigateur), haut-parleur qui coupe le son puis rend le volume d'avant.
  « Répéter ce titre » relance le titre en fin de lecture (une nouvelle écoute comptée) ; « Suivant » passe quand même
  au titre d'après. Mélanger ne touche ni au titre en cours ni à ceux déjà passés, et s'annule avec « Annuler ».
- Cœurs (`song-heart.js`) : un seul composant pour les titres Subsonic (`/api/favorite`) et d'ailleurs
  (`/api/ext/favorite`), utilisé par le lecteur, la file et les tableaux de titres. Tous les cœurs d'un même titre
  changent ensemble, y compris ses doublons dans la file.
- File : une case par ligne (`queue-selection.js`), Maj + clic pour une plage, case « tout » ; « Retirer (n) » (un seul
  « Annuler » remet tout ; le titre en cours n'est jamais retiré) et « Ajouter à une playlist (n) ». Les cases suivent
  le rang : un déplacement ou un retrait décoche les rangs changés, le passage au titre suivant ne touche à rien.
- « Enregistrer » crée une playlist avec toute la file, nom proposé « File du <date> ». Les titres Subsonic y entrent
  dans l'ordre, puis les titres d'ailleurs à la suite (ils sont gardés à part par le site, voir `playlists.md`).
- Test : `tests/e2e_player_controls.js` (composants réels dans jsdom, sans serveur).

## Colonnes configurables (1.12)

Réglages et Mon compte → Affichage proposent la grille de Subsonic : piste, artiste, album, style,
année, débit, durée, format et taille du fichier. La colonne Liste de lecture concerne cette file,
indépendamment de Parcourir (albums, recherche, favoris et playlists enregistrées). Le titre, la pochette,
le marqueur du morceau courant et les commandes restent accessibles lorsque les informations sont masquées.
Les cases s’appliquent immédiatement sans reconstruire la file, changer son ordre ou relancer la lecture.
Débit et format sont deux valeurs distinctes ; la taille vient du fichier indexé par Subsonic, en Mio.
Les informations absentes affichent « — ». Les colonnes choisies restent accessibles horizontalement
sur les fenêtres étroites. Voir [Bibliothèque](bibliotheque.md#colonnes-des-morceaux-comme-dans-subsonic-112).

La restauration d’une copie locale déjà synchronisée relit les métadonnées Subsonic actualisées, dont
la taille, en conservant les titres externes, l’ordre, les doublons et la position. Une modification locale
en attente conserve sa priorité. Tests : `tests/e2e_webapp.js` et `tests/e2e_webapp_queue.js`.

## File sauvegardée (1.10.1)
- Au démarrage et après reconnexion, le lecteur utilise `getPlayQueue` via `GET /api/play-queue`.
  Il affiche les titres dans leur ordre, marque le titre courant et sa position, sans charger de flux,
  ouvrir YouTube/SoundCloud ni compter une écoute. Le bouton Lecture reprend à la position gardée.
- Chaque modification de file est copiée immédiatement dans `localStorage`, sous une clé propre au compte.
  `savePlayQueue` reçoit les identifiants Subsonic répétés, le titre courant et la position en millisecondes,
  via `POST /api/play-queue/save`. Envoi différé de 600 ms, écritures sérialisées, points de sauvegarde
  toutes les 15 secondes, à la pause, au masquage et au départ de la page, et avant déconnexion explicite.
  Au départ, les requêtes de moins de 60 ko utilisent `keepalive` ; la copie locale prend le relais sinon.
  L'envoi à Subsonic utilise un POST pour les longues files ; maximum 5 000 titres, sans troncature silencieuse.
- Après déconnexion puis reconnexion, la file reste attachée au compte Subsonic ; un autre navigateur la retrouve
  également. La copie locale conserve les métadonnées, les doublons avec leur rang exact et les sources externes.
  Si Subsonic renvoie la dernière file envoyée, cette copie complète est conservée. Une file différente enregistrée
  par une autre application remplace la copie déjà synchronisée. Une modification locale encore en attente prime.
- Si Subsonic est injoignable, la copie locale reste affichée ; les changements sont réessayés au retour du réseau
  ou au point de sauvegarde suivant. Sans copie locale, le retour du réseau réessaie la restauration.
  Une réponse lente ne remplace pas une nouvelle sélection ni la file d'un autre compte.
- API officielle vérifiée le 12/11/2026 : [Subsonic, getPlayQueue et savePlayQueue](https://www.subsonic.org/pages/api.jsp#getPlayQueue),
  disponibles depuis l'API 1.12.0 ; déjà exposées par le serveur du projet, désormais branchées au lecteur web.

## Où
`web-pc/static/js/player.js`, `player-bar.js`, `song-heart.js`, `engine.js`, `queue.js`, `queue-selection.js`,
`queue-memory.js`, `app.js`, `css/player.css` ;
serveur : `controllers/library.py` (`/api/stream`), `webapp/listening.py`, `controllers/listening.py` (file).

## Tests
`tests/e2e_webapp.js` (lecteur, écoute comptée à la moitié), `tests/e2e_webapp_queue.js` (composants,
restauration serveur et locale, rafraîchissement, réseau coupé puis retrouvé, sources mixtes, doublons,
position, réponses lentes, écritures sérialisées, changements de comptes et stockage refusé).
`tests/test_webapp_music.py::ListeningHttpTest` : HTTP authentifié, reconnexion, isolation, unités,
validation/CSRF et file de 3 000 titres envoyée en POST. Validation du 12/11/2026 : 694 tests Python et
sept parcours jsdom réussis dans Docker sans réseau externe, puis les deux parcours PC rejoués sur le code final
(32 contrôles dédiés à la file). Parcours jsdom : **pas de vrai son testé**.
Publication du 12/11/2026 sur https://music2.foos.fr : version 1.10.1 et conteneur sain,
216 fichiers applicatifs identiques, scripts modifiés servis avec leur empreinte de cache, protections
session/CSRF vérifiées. La page publique a été chargée dans jsdom : connexion en français et composant
de file présent, sans erreur JavaScript. Les parcours connectés restent exécutés sur le faux Subsonic ;
aucune file ni identité de production utilisée pour ces contrôles.

## N'existe pas / pas vérifié
- Mode haute fidélité (mpv) : **seulement sur le Pi**.
- Les titres externes restent dans ce navigateur : l'API Subsonic ne stocke que ses propres morceaux.
  Une file entièrement externe ne remplace pas la file Subsonic ; sur un autre navigateur, seule cette dernière existe.
- L'API standard identifie le titre courant par son ID : si ce titre figure plusieurs fois, seul le navigateur
  ayant la copie locale peut retrouver son rang exact. Les autres clients prennent sa première occurrence.
- Le site ne possède pas de service worker : si le serveur web lui-même est inaccessible, un chargement complet
  de la page hors réseau n'est pas garanti. La copie locale reste stockée, mais il faut pouvoir charger le site
  et authentifier le compte pour l'afficher. Aucun flux audio n'est mis en cache pour écouter hors ligne.
- Stockage bloqué/plein ou effacé : seule la sauvegarde Subsonic reste disponible ; si cette API est indisponible
  également, aucune persistance durable n'est possible. L'interface et la lecture continuent à fonctionner.
- Pas de synchronisation en direct entre plusieurs appareils ouverts : la restauration lit le serveur au démarrage
  et à la reconnexion ; le dernier envoi gagne. Les changements de position non sauvegardés peuvent représenter
  jusqu'à 15 secondes si le navigateur se ferme brutalement sans événement de départ.
- Marque-pages : routes prêtes, pas branchées dans la page.
- Pas de bouton « Partager » ni de tri de la file par artiste ou album, contrairement à Subsonic.
- Une file qui mêle titres Subsonic et d'ailleurs, enregistrée en playlist, ne garde pas leur ordre mélangé : les titres
  d'ailleurs passent après ceux de Subsonic.
- Pas vérifié : lecture avec un vrai Subsonic derrière le proxy, YouTube avec de vraies clés.

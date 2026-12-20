# Déployer le projet

## Priorité des titres les plus écoutés · 1.66

Deux fichiers publiés le 20/12/2026, sans migration. Santé HTTPS et 441 fichiers vérifiés.
Sauvegarde ciblée `../pimedia-backups/pre-1.66-20261220T173512Z/` et image
`pimedia-web:pre-1.66-20261220T173512Z`.

## Attente des réponses API · 1.65.3

Sept fichiers ciblés publiés le 20/12/2026. Santé HTTPS, version et 441 fichiers de l'image vérifiés.
Sauvegarde ciblée `../pimedia-backups/pre-1.65.3-20261220T102921Z/` et image
`pimedia-web:pre-1.65.3-20261220T102921Z`.

## Indication de chargement du lecteur · 1.65.2

Six fichiers ciblés publiés le 20/12/2026. Santé HTTPS, version et 441 fichiers de l'image vérifiés.
Sauvegarde ciblée `../pimedia-backups/pre-1.65.2-20261220T102407Z/` et image
`pimedia-web:pre-1.65.2-20261220T102407Z`.

## Priorité à la lecture et aux fondus · 1.65.1

Le 20/12/2026, 14 fichiers ciblés ont été publiés. Aucun changement de schéma ni de dépendance.
Santé HTTPS, version et 441 fichiers de l'image vérifiés. Sauvegarde ciblée des sources précédentes
`../pimedia-backups/pre-1.65.1-20261220T100857Z/` et image `pimedia-web:pre-1.65.1-20261220T100857Z`.

## Analyses prioritaires et mix évolutifs · 1.65

Le 20/12/2026, 18 fichiers ciblés et le nouveau script de prolongation du mix ont été publiés.
FFmpeg reste la seule dépendance d'extraction des clips ; le navigateur réutilise le modèle existant.
Aucune migration. Santé HTTPS et 441 fichiers vérifiés. Sauvegarde ciblée de la version précédente
`../pimedia-backups/pre-1.65-20261220T092144Z/` et image `pimedia-web:pre-1.65-20261220T092144Z`.

## Préparation client des fondus · 1.64

Le 20/12/2026, 12 fichiers ciblés ont été publiés. Le navigateur calcule la pulsation et les points
d'entrée, FFmpeg fournit les extraits PCM locaux autorisés. Aucune nouvelle dépendance ni migration.
Santé HTTPS, version et 440 fichiers de l'image vérifiés. Sauvegarde ciblée de la version précédente
`../pimedia-backups/pre-1.64-20261220T090026Z/` et image `pimedia-web:pre-1.64-20261220T090026Z`.

## Dépendance des transitions locales · 1.62

L'image Web et l'image de tests incluent FFmpeg pour le décodage de deux courts extraits
de transition via les fichiers musicaux locaux autorisés. La construction habituelle
du conteneur installe cette dépendance. Le schéma SQLite et la configuration de la bibliothèque
restent identiques ; les tests du décodeur utilisent un WAV synthétique.
Publié le 20/12/2026 avec 22 fichiers ciblés et une reconstruction du seul conteneur Web.
Sauvegarde de la 1.61 : `../pimedia-backups/pre-1.62-20261220T081725Z/` (485 Mio, schéma 40,
`quick_check` OK, aucune clé étrangère orpheline) ; image `pimedia-web:pre-1.62-20261220T081725Z`.
La 1.62 répond en HTTPS, les 436 fichiers de l'image sont identiques à la livraison,
FFmpeg 5.1.9 est présent et le schéma SQLite 40 est intact.

## Commande de publication habituelle du Sub

Depuis la racine d'un instantané de livraison validé, charger la clé de déploiement dans l'agent SSH,
puis lancer le script du dépôt.

```bash
ssh-add ~/.ssh/pimedia_ed25519
bash deploy/pc/push.sh subsonic@music.foos.fr pimedia
```

Le script synchronise l'instantané complet, reconstruit le site web et redémarre le conteneur.
Pour une livraison isolée quand le dépôt comporte d'autres travaux, préparer un dossier de livraison
`release` contenant uniquement les fichiers validés et une liste de chemins relatifs `release-files.txt`.
Après la sauvegarde cohérente de la production et de son image précédente, utiliser la commande
de transfert ciblée suivante depuis le Mac.

```bash
rsync -az --files-from="$release/release-files.txt" \
  -e 'ssh -i ~/.ssh/pimedia_ed25519 -o BatchMode=yes' \
  "$release/" subsonic@music.foos.fr:pimedia/
ssh -i ~/.ssh/pimedia_ed25519 -o BatchMode=yes subsonic@music.foos.fr \
  'cd pimedia && docker compose up -d --build web && docker compose ps web'
```

Contrôles publics de la publication.

```bash
curl -fsS https://music2.foos.fr/health
curl -fsS https://music2.foos.fr/api/versions
```

## Profils acoustiques expérimentaux · 1.60 (20/12/2026)

Publication isolée de 18 fichiers applicatifs sur la 1.59.4, image `9e83a302bd31`.
Les 432 fichiers du conteneur correspondent à l'instantané, HTTPS et version 1.60 confirmés,
service sain. Nouveau script de fondu conforme et route de couverture protégée par session.
Schéma 40 conservé, 23 293 titres avec signatures utilisables dont 3 918 détaillés au contrôle.
Sauvegarde SQLite cohérente de 478 Mio et contrôle des clés étrangères sans violation :
`../pimedia-backups/pre-1.60-20261220T065523Z/`, image précédente
`pimedia-web:pre-1.60-20261220t065523z`.

La suite Python initiale a exécuté 1 427 tests ; son seul contrôle en erreur concernait la migration 35
devenue une fonction Python dans le dépôt. Le test de commentaire SQL a été adapté à ce format.
La suite des parcours jsdom a révélé une initialisation du lecteur corrigée ensuite ; ce parcours
et les autres parcours affectés sont verts sur le candidat publié, dont 31 tests Python ciblés et
les parcours de l'accueil, du lecteur, du mix, des votes et du site complet.
Les premières écoutes et le calage effectif des transitions restent à évaluer avec la collection réelle.

Version 1.61 publiée le même jour : trois fichiers de présentation et d'historique ajustés pour rétablir
l'introduction d'origine et expliquer les premiers profils dans un paragraphe distinct. Cinq tests
des versions, YAML, syntaxe JavaScript et version publique vérifiés ; conteneur sain sur
`b3673f32d12a`. Sources de présentation précédentes conservées dans
`../pimedia-backups/pre-1.61-20261220T072053Z/`, image `pimedia-web:pre-1.61-20261220t072053z`.

## Mix acoustiques et contribution automatique · 1.53.1 (19/12/2026)

Publication web vérifiée par HTTPS, conteneur sain et schéma 38. La migration a archivé 19 335
signatures terminées ; le nouveau profil comptait déjà 5 titres et 116 passages au contrôle initial.
Sauvegarde cohérente : `../pimedia-backups/pre-1.53-20261219T150434Z/`, image `pimedia-web:pre-analysis-1.53`.
Validation ciblée : 26 tests Python et parcours jsdom analyse, mix et contribution. Le modèle a également
produit une signature et trois caractéristiques temporelles sur un signal synthétique dans Chrome.
Les rapprochements musicaux réels restent expérimentaux.

## Colonne YouTube libérée · 1.48.1 publiée (15/12/2026)

Correctif CSS livré sur la 1.48 : les deux dispositions n’ouvrent plus une colonne pour YouTube masqué
quand le salon et les paroles sont fermés. Trois fichiers livrés, historique des versions inclus ; aucun
changement du JavaScript, de la lecture, des dépendances ou du schéma.

Test de régression vu en échec avant correction puis vert, avec les menus fixe, au survol et masqué,
le salon et les paroles ouverts puis fermés, et le retour SoundCloud → YouTube. Les cinq tests des versions
et les parcours jsdom ordinateur et mobile passent sur l’instantané exact.
Service sain sur l’image `3c2e8831d350`, 404 fichiers exécutés conformes, version HTTPS 1.48.1
et 110 ressources publiques vérifiées. Les logs YouTube restent accessibles ; aucun traceback au contrôle initial.

Sauvegarde cohérente SQLite au schéma 35, intégrité et clés étrangères vérifiées, et archive des sources :
`../pimedia-backups/pre-1.48.1-20261215T225217Z/`.
Image de retour `pimedia-web:pre-1.48.1-20261215T225217Z`. Seul le service web a été recréé.

## Image YouTube masquée et diagnostic · 1.48 publiée (15/12/2026)

Six fichiers applicatifs livrés sur la 1.47 : CSS du lecteur, moteur et lecteur JS, contrôleur et service
de musique externe, historique des versions. Aucune nouvelle dépendance, migration ou configuration.
Les 28 tests Python ciblés et les parcours jsdom du lecteur, de la file et du site passent sur l’instantané livré.

Le service web est sain sur l’image `059b08cbadce`, avec 404 fichiers exécutés conformes.
HTTPS confirme la version 1.48, les 110 ressources publiques et la protection par session de `/api/ext/error`.
Les deux règles CSS et le diagnostic JS sont présents dans les ressources servies. Les événements
`youtube_playback_error` sont lisibles avec `docker compose logs --since 10m --timestamps web`.
Rotation Docker `local`, trois fichiers de 10 Mo ; aucun traceback ni événement YouTube au contrôle initial.
La lecture réelle sur téléphone reste à tester par l’utilisateur.

Sauvegarde cohérente SQLite, schéma 35, intégrité et clés étrangères vérifiées, et archive des sources :
`../pimedia-backups/pre-1.48-20261215T224444Z/`.
Image de retour `pimedia-web:pre-1.48-20261215T224444Z`. Seul le service web a été recréé.

## Karaoké estimé · 1.47 publiée (14/12/2026)

Trois fichiers livrés à partir de la 1.46. Le service web est sain sur l’image `a63bbfd1ecef`, avec
404 fichiers exécutés conformes. HTTPS annonce la 1.47, affiche la mention « Synchronisation estimée »
et sert les 110 scripts et feuilles de style attendus. Le schéma SQLite reste à 35.

Les 40 tests Python ciblés et les 14 tests du panneau passent. Avec les horodatages LRCLIB de Psycho Killer
et une horloge simulée, la couleur progresse mot par mot et se recale après un retour en arrière.
L’alignement avec le chant reste à vérifier.

Sauvegarde SQLite et sources dans `../pimedia-backups/pre-1.47-20261214T212204Z/`.
Image de retour `pimedia-web:pre-1.47-20261214T212204Z`.

## Better Lyrics expérimental · 1.46 publiée (13/12/2026)

Huit fichiers modifiés sur la 1.45. Les 462 fichiers sources correspondent au manifeste de livraison.
Docker ciblé a validé 40 tests Python et 11 parcours jsdom du panneau. Image `bb2beb5959a4` saine,
404 fichiers vérifiés dans le conteneur. HTTPS confirme la version et l’empreinte de lyrics.js.
Seul le service web a été recréé. Sauvegarde SQLite vérifiée au schéma 35 dans
`../pimedia-backups/pre-1.46-20261213T151102Z/`, image de retour `pimedia-web:pre-1.46-20261213T151102Z`.

## Paroles colorées mot par mot · 1.45 publiée (13/12/2026)

Huit fichiers applicatifs livrés à partir de la 1.44 vérifiée : projection Lyricsfile et entités de paroles,
réponse HTTP typée, suivi des mots et styles. Les 34 contrôles Python ciblés et les dix tests jsdom du panneau
passent ; le panneau a aussi été vérifié sur l’instantané exact livré. Aucune migration ni dépendance nouvelle.
Le service web seul a été recréé ; aucune publication sur le Pi.

Image `d66f1864bebc`, conteneur sain, 403 fichiers exécutés conformes. HTTPS annonce la 1.45 et les 110 scripts
et feuilles de style correspondent à la livraison, avec le suivi mot par mot présent dans le fichier servi.
Sauvegarde cohérente au schéma 35, intégrité et clés étrangères vérifiées :
`../pimedia-backups/pre-1.45-20261213T143631Z/`. Sources archivées et image de retour :
`pimedia-web:pre-1.45-20261213T143631Z`. La précision sur un enregistrement réel reste à vérifier.

## Paroles agrandies pour le karaoké · 1.44 publiée (11/12/2026)

Livraison de six fichiers de présentation, isolée à partir des empreintes de la 1.43 en production.
Les sept tests jsdom du panneau passent sur les sources exactes livrées. Le site est sain sur l’image
`2aa2f6aace86`, avec 402 fichiers exécutés conformes ; HTTPS annonce la 1.44, les textes du karaoké et
110 scripts et feuilles de style conformes à l’image. Aucun changement de service, migration ou configuration.

Sauvegarde SQLite cohérente au schéma 35, intégrité et clés étrangères vérifiées :
`../pimedia-backups/pre-1.44-20261211T221818Z/`. Sources archivées et image de retour :
`pimedia-web:pre-1.44-20261211T221818Z`. Seul le service web a été recréé.
La suite complète n’a pas été relancée pour cette présentation, conformément à la demande de l’utilisateur.

## Artistes similaires sur les fiches · 1.43 publiée (11/12/2026)

Sept fichiers isolés à partir des sources en production. La suite ciblée a validé 35 tests Python et le
parcours jsdom des deux fiches avant publication. Le conteneur est sain sur l'image `d888863a1c14`,
avec 402 fichiers exécutés conformes. La version publique est 1.43 et 110 scripts et feuilles de style
HTTPS correspondent à l'image.

La fiche Depeche Mode et l'album Violator partagent la même identité ID3 et 15 suggestions lues sur
le serveur. Le contrôle DOM avec ces données et les scripts servis en HTTPS confirme le placement
sous les boutons et le dépliage des deux fiches.

Sauvegarde : `../pimedia-backups/pre-1.43-20261211T214358Z/` et image
`pimedia-web:pre-1.43-20261211T214358Z`. SQLite vérifié au schéma 35.

## Radios et mix d’artistes · 1.42.1 publiée (10/12/2026)

Publication ciblée de dix fichiers du site avec arrêt du parcours dès que la sélection est suffisante, utilisation
du cache à quatre niveaux et ouverture de la playlist enregistrée. Cache importé conservé, schéma 35 intègre.
Le retour est disponible dans `../pimedia-backups/pre-1.42.1-20261210T022814Z/` et dans l'image
`pimedia-web:pre-1.42.1-20261210T022814Z`. Le conteneur a servi les 401 fichiers attendus.
L'image finale `dbb3fef499b7` met l'abonnement payant Last.fm dans le titre de la 1.42.1.
La réponse `/api/versions` a confirmé le titre publié.
Tests ciblés du mix, des fiches, du cache et des versions, parcours jsdom de sauvegarde et mesures réelles de la
radio Depeche Mode et du mix CCCP. La suite complète n'a pas été relancée à la demande de l'utilisateur.

## Cache des artistes proches · 1.42 publiée (10/12/2026)

L'outil conserve d'abord les deux caches Last.fm de Subsonic dans une nouvelle archive privée, puis vérifie
les fichiers, leurs SHA-256 et le CRC gzip. Il ne copie pas la configuration Subsonic et ne modifie jamais la source.
L'import garde l'archive brute à côté de `webapp.db` et fait une union des relations après préparation dans une base temporaire, avec une courte transaction finale.
Aucune migration ni dépendance nouvelle. Les erreurs et l'aide de l'outil passent par `i18n/fr.yaml`.

Depuis la racine du dépôt, avec Python 3.11 (celui de l’image web) et les dépendances de l’application :

```bash
PYTHONPATH=src python3 -m deploy.pc.lastfm_cache create /chemin/subsonic /chemin/cache.tar.gz
PYTHONPATH=src python3 -m deploy.pc.lastfm_cache verify /chemin/cache.tar.gz
PYTHONPATH=src python3 -m deploy.pc.lastfm_cache import /chemin/cache.tar.gz /chemin/donnees/webapp.db
```

Pour un conteneur web, fournir l'outil sous un chemin temporaire, monter l'archive en lecture seule et utiliser
sa base `/data/webapp.db`. Ne pas monter ni copier les identifiants Subsonic pour cet import. L'outil doit tourner
avec les droits du propriétaire de la base. Il garde sa propre copie dans `/data/lastfm-archives/`.
L'import doit être terminé avant la bascule du site afin que le marqueur coupe immédiatement les appels Last.fm
payants. Le scrobbling reste géré et configuré dans Subsonic. Relancer l'import ne retire aucune relation.

L'archive réelle vérifiée contient 88 838 fichiers, 973 836 059 octets non compressés, 6 986 réponses similaires,
5 234 noms d'artistes et 544 898 relations. SHA-256 :
`6a0afa15c2051a9830cb657bfbb23a24e25823e6d2ac601741bf86c11da37e32`.
Import terminé en production : 5 234 artistes et 544 898 relations ajoutées ; l'archive brute reste dans
`/data/lastfm-archives/`, à côté de la base. Le serveur a reçu les 25 seuls fichiers applicatifs concernés,
comparés au code réel avant copie ; .env, Compose, schéma et autres fonctionnalités conservés.
Image publiée `84c14bf2eede91c34f83c4daec2e51fe16f2f7ac25a4b903ab2827cfcda93d66`, 401 fichiers exécutés conformes,
version HTTP 1.42 et conteneur sain. Retour : `../pimedia-backups/pre-1.42-20261210T020919Z/`, image
`pimedia-web:pre-1.42-20261210T020919Z`. Le retour de code conserve la base courante et les relations importées.
Aucune purge de sauvegarde manuelle pendant cette livraison.

Tests ciblés (clients, cache, concurrence, deux sens atomiques, import, fiche artiste, accueil, mix, radar,
architecture et versions) verts ; tous les parcours jsdom passent. Une suite de 1 370 tests était verte avant
les demandes supplémentaires de réciprocité et d'état des fournisseurs. Le dernier passage a exécuté 1 135 cas, avec un échec
sur `test_library_statistics.test_other_settings_changes_do_not_replace_the_scan_but_a_new_scan_does`
(signature de fichier inchangée lors d'écritures rapides). Ce code est inchangé ; l'utilisateur a demandé de
publier avec les contrôles ciblés, sans relancer la suite complète. L'attente ancienne du test des limites des
votes a été mise à jour pour le champ `playbackParallel` déjà publié ; aucune logique de vote modifiée.

## Un titre par album du vote · 1.41 publiée (04/12/2026)
Deezer choisit le titre le plus populaire de chaque album ; repli sur le compteur Subsonic puis hasard.
La file inclut chaque album disponible de la campagne. Cache technique Deezer d'une semaine, partagé et
persistant, aucun appel par titre ni au chargement de page ; préparation avec progression au clic.
Tests ciblés seulement : sélection, fournisseur Deezer et cache (sept jours, redémarrage, concurrence),
route HTTP du vote, import Deezer existant, projection des titres, routes, versions et parcours jsdom Votes.

Quatorze fichiers applicatifs copiés depuis l'instantané testé ; image construite et comparée avant bascule,
assemblage exercé sans réseau ni volumes réels. Seul le service web a été recréé. Sauvegarde cohérente :
`../pimedia-backups/pre-1.41-20261204T214632Z/`, image de retour `pimedia-web:pre-1.41-20261204T214632Z`.
Image publiée `982bbad1fcd0`, précédente `6fecb90e3286`. Aucun changement Compose, .env, dépendance ou migration.
Le retour de code peut conserver la base actuelle et son cache. Les anciennes sauvegardes sont conservées.

Production saine et HTTPS 1.41 avec deux notes ; 450 sources, 392 fichiers exécutés et 111 ressources publiques
conformes. Vérification réelle de tous les 188 albums 2026 : 188 représentés, aucune erreur, 160 choix Deezer,
18 Subsonic et 10 au hasard. 257 appels Deezer mesurés, aucun par titre ; second passage avec une nouvelle
instance sur le cache SQLite : zéro appel externe. Crystalpunk choisit Longer ; 184 candidats dans la campagne.
Aucune lecture ni création de playlist pendant ces contrôles.


## Commandes compactes des votes 1.40.2 publiées (04/12/2026)
Les deux commandes communes, lecture et ajout à la file, sont rondes (36 px), regroupées en ligne dans le
classement. Elles passent sous le libellé sur les petits écrans et restent communes au top personnel.
Tests ciblés uniquement : parcours Votes, composants classement et top, historique des versions ; rendu réel
contrôlé à 1412 et 390 px, sans débordement horizontal sur mobile.

Six fichiers applicatifs copiés depuis l’instantané vérifié ; aucune migration, dépendance ou configuration
modifiée. Sauvegarde cohérente code/configuration/SQLite : `../pimedia-backups/pre-1.40.2-20261204T195740Z/`,
image de retour `pimedia-web:pre-1.40.2-20261204T195740Z`. L’ancien code peut garder la base courante.
Production saine, HTTPS 1.40.2 et note de version publiés ; 448 sources, 390 fichiers exécutés et
110 ressources publiques conformes à la livraison. Image `6fecb90e3286`. Aucune lecture musicale lancée.
Les anciennes sauvegardes sont conservées : aucune purge n’a été exécutée.


## Lecture et accueil 1.40, puis correctif 1.40.1 publiés (04/12/2026)

Publication demandée par l’utilisateur, avec contrôles ciblés uniquement. La 1.40 regroupe les changements
préparés mais jamais publiés sous les numéros intermédiaires : cartes communes et lecture dans les votes,
lecture globale des titres populaires, accueil repliable et mixes de 30 titres issus du réservoir complet.
Sa note de version est datée du 4 décembre. Le correctif 1.40.1 alterne les artistes avec le tri commun des mixes,
conserve cet ordre dans le lecteur et remplace la croix de réduction par un trait, sans changer la flèche de réaffichage.

La production initiale 1.39.1 était conforme aux sources et à son image exécutée. Copie ciblée de 26 fichiers
pour la 1.40, puis de cinq fichiers pour la 1.40.1 ; configuration Compose et `.env` conservés, aucune migration
ni dépendance nouvelle. Les images ont été comparées à la livraison avant bascule et leur assemblage exercé
sans réseau ni volumes réels. Seul le service web a été reconstruit et recréé.

Points de retour vérifiés (archive code/configuration, backup SQLite par son API, intégrité et clés étrangères) :
- `../pimedia-backups/pre-1.40-20261204T192233Z/`, image `pimedia-web:pre-1.40-20261204T192233Z` (ancienne 1.39.1) ;
- `../pimedia-backups/pre-1.40.1-20261204T193008Z/`, image `pimedia-web:pre-1.40.1-20261204T193008Z` (1.40).

État final : conteneur sain, HTTPS 1.40.1, deux notes du correctif et six notes de la 1.40 publiées ;
448 fichiers source et 390 fichiers exécutés conformes à l’instantané, 110 ressources publiques vérifiées.
Image finale `c49954a2dd10`, précédente 1.40 `5e1904678b11`. SQLite reste au schéma 35, intègre et sans
clé étrangère orpheline. Le retour de code peut conserver la base courante et les écritures des utilisateurs.
Un calcul réel avec une session membre temporaire (supprimée ensuite) a renvoyé 30 titres uniques,
quatre artistes, zéro répétition immédiate d’artiste. Aucun lecteur lancé, favori ou playlist modifié.

La rotation destructive des sauvegardes n’a pas été exécutée : le contrôle automatique d’autorisation a refusé
la purge, malgré le contrôle de santé réussi. Les sauvegardes supplémentaires sont conservées dans l’attente
d’une autorisation explicite ; les simulations de rotation sont restées en lecture seule.


## Sélections personnelles 1.32 publiées (29/11/2026)

PR 16 fusionnée (`2f2892b`), publication demandée par l’utilisateur. Suite complète Docker verte : 1 140 tests
Python et 28 parcours jsdom ; 47 tests ciblés passent sur la livraison exacte, composée avec la 1.31.1 réelle.
Les 353 fichiers exécutés avant bascule correspondent aux sources sur disque. Seuls onze fichiers applicatifs
sont copiés ; le correctif RSS 1.31.1 et les quatre fichiers de configuration sont conservés.
Aucune dépendance, migration ou configuration nouvelle ; reconstruction du seul service web.

Sauvegarde cohérente code/configuration/SQLite vérifiée : `../pimedia-backups/pre-1.32-20261129T072438Z/`,
image de retour arrière `pimedia-web:pre-1.32-20261129T072438Z`. Le retour au code précédent peut conserver la base
courante, au schéma 33. Rotation appliquée après publication saine : quatre instantanés conservés.
Production : HTTPS 1.32, conteneur sain, image `9db7a2d97142`, 355 fichiers applicatifs et 91 scripts/styles
publics conformes à la livraison. Intégrité SQLite et clés étrangères valides.

Calculs réels en lecture seule sur le compte témoin et le compte avec historique : pagination des grands styles
au-delà de vingt albums (32/32 et 33/36), suite encore disponible, renouvellement d’une seule rangée et absence
de doublons. Aucun favori, playlist, fichier musical ou historique réel modifié par les contrôles.

## Correctif RSS 1.31.1 publié (29/11/2026)

Publication autorisée par l'utilisateur : cinq fichiers applicatifs copiés depuis l'instantané testé,
après comparaison des 353 fichiers de production avec la 1.31. Aucune configuration ni migration modifiée.
Les 1 133 tests Python ont été exécutés : un seul échec de montage (`compose.yaml` absent dans le
conteneur de test), résolu par un montage en lecture seule et un nouveau passage du test concerné.
Les 28 parcours jsdom passent. Cette publication initiale avait précédé la PR.

Sauvegarde cohérente code/configuration/SQLite, schéma 33, intégrité et clés étrangères vérifiées :
`../pimedia-backups/pre-1.31.1-20261128T233441Z/`. Image de retour arrière :
`pimedia-web:pre-1.31.1-20261128T233441Z`. Le retour au code précédent peut conserver la base courante.
Image publiée `4344ac37129a` ; HTTPS 1.31.1, service sain, 353 fichiers applicatifs et 91 scripts/styles
conformes à l'instantané testé ; `.env` et Compose inchangés. Première page : 40 articles, quatre sources.
La relecture des flux au démarrage peut corriger les dates des articles encore disponibles.
Rotation exécutée après publication : quatre instantanés conservés, la sauvegarde avant 1.29 retirée.

Synchronisation Git du 30/11/2026 : les sources et tests du correctif publié sont réintégrés au dépôt avec
leur documentation. Les 355 fichiers de la 1.32 restent conformes à l’instantané livré. Suite complète Docker
verte : 1 145 tests Python et 28 parcours jsdom. La correction de date du jeu de test des sorties est isolée
dans la PR 19. Cette synchronisation du dépôt ne demande aucune nouvelle bascule du service.

## Conservation des sauvegardes (28/11/2026)

Décision utilisateur : **quatre instantanés SQLite maximum au total**, sauvegardes manuelles comprises,
sans conservation hebdomadaire supplémentaire. Centraliser les instantanés dans `../pimedia-backups/` :
`pre-<version>-<date UTC>/webapp.db` (ou `data/webapp.db`) et
`manual-webapp-<date UTC>/webapp.db.gz`. La date utilise `YYYYMMDDTHHMMSSZ`, avec microsecondes facultatives.
Les copies ponctuelles dans le volume de données ne doivent pas devenir un second historique.

`deploy/pc/prune_backups.py` définit la limite à un seul endroit, trie par date et ne traite que ces dossiers.
Il vérifie la présence, l'en-tête SQLite et la taille en pages des quatre copies conservées, ainsi que le CRC
des archives gzip. Une copie récente incomplète ou un lien vers une autre base bloque la purge ; les dossiers
inconnus et les liens de dossiers sont ignorés. Ce contrôle ne remplace pas `integrity_check`
et `foreign_key_check` lors de la création d'une sauvegarde. Les purges simultanées utilisent le même verrou.

```bash
python3 deploy/pc/prune_backups.py ../pimedia-backups          # simulation
python3 deploy/pc/prune_backups.py ../pimedia-backups --apply  # rotation
```

Lancer la rotation après une sauvegarde achevée et validée, y compris pour une publication manuelle.
`push.sh` l'appelle après la reconstruction réussie. Une tâche cron du compte de déploiement l'exécute aussi
à la minute 17 de chaque heure en production. Elle ne crée aucune sauvegarde et peut laisser plus de
quatre dossiers pendant l'heure si une publication manuelle omet la rotation.

Premier nettoyage : la sauvegarde fraîche compressée et les points avant 1.30, 1.29 et 1.28.1 ont passé
les contrôles d'intégrité SQLite et de clés étrangères, puis les 45 dossiers plus anciens ont été supprimés.
Les anciens chemins mentionnés dans l'historique ci-dessous ne garantissent donc plus une copie disponible.
Les images de retour arrière doivent suivre les instantanés conservés ; les volumes d'un service Docker
arrêté ne sont pas des fichiers de construction jetables. Koel et Roon ont été abandonnés explicitement
par l'utilisateur : leurs sept volumes non rattachés ont été supprimés. Immich reste conservé.

Nettoyage complémentaire confirmé : 75 anciennes images sans conteneur associé supprimées ; les images
utilisées par les neuf conteneurs et les trois images de retour arrière sont conservées. Les sept anciennes
copies SQLite dispersées et le doublon compressé ont été supprimés après validation des quatre instantanés.
Le cache de construction ancien a été purgé. Gain global mesuré : environ 8,1 Go ; 16,3 Gio libres sur `/home`
(utilisation 52 %). Les autres volumes non identifiés restent conservés. Le site répond sainement après nettoyage.

Tests : `python3 -m unittest tests.test_backup_retention` (sept tests).
Fiche : [exploitation et sauvegardes](features/exploitation.md). Aucun changement du site ou de sa version.

Publication 1.31 vérifiée le 28/11/2026 : PR 14 (cache des adresses des portraits sans expiration) et
PR 15 (rotation native des journaux Docker) fusionnées. HTTPS 1.31, conteneur sain, image `5e428f2f92b1`,
353 fichiers applicatifs et 91 ressources JS/CSS conformes à l’instantané testé. Pilote de logs `local`,
trois fichiers de 10 Mo, configuration du compte de déploiement préservée et schéma 33 intègre.
Sauvegarde code/configuration/SQLite vérifiée : `../pimedia-backups/pre-1.31-20261128T222130Z/`,
image de retour arrière `pimedia-web:pre-1.31-20261128T222130Z`. Déploiement limité aux six fichiers
applicatifs et au fichier Compose ; aucun favori ni fichier musical réel modifié par les contrôles.

Publication 1.30 vérifiée le 28/11/2026 : quatre sélections de l’accueil personnel, deux albums de départ
appartenant à des familles différentes et deux grands styles. Cartes et défilement existants, replis explicites
sur favoris/envois/file, un artiste par rangée et aucun album répété entre les sélections.
Aucune migration, dépendance ou configuration nouvelle. Contrôle avant bascule : les 348 fichiers applicatifs
de production correspondent à la base de la branche. L’essai candidat en lecture seule sur un compte réel sans
historique produit quatre rangées de douze albums en 2,51 s, sans doublon.
Sauvegarde cohérente code/configuration/SQLite : `../pimedia-backups/pre-1.30-20261128T194406Z/`, schéma 33,
39 tables, intégrité et clés étrangères valides. Image de retour arrière :
`pimedia-web:pre-1.30-20261128T194406Z`. Le retour arrière peut conserver la base courante puisque son schéma
reste inchangé. La suite complète Docker passe : 1 120 tests Python et 27 parcours jsdom, après correction de
deux anciens montages de tests. PR 12 fusionnée (`f1b2d07`), commit applicatif `986a9e0`, image `ffc73b3cc99f`.
Quinze fichiers applicatifs copiés depuis l’instantané testé ; aucune suppression, configuration et volumes conservés.
Après bascule : conteneur sain, HTTPS 1.30, schéma 33 intègre et clés étrangères valides ; 352 fichiers applicatifs
et 90 scripts/styles publics conformes à l’instantané. Le service publié a été vérifié en lecture seule : quatre
rangées de 12/12/12/12 albums sans historique, et 11/12/12/12 pour le compte dont Ulcerate est la dernière écoute.
Les doublons d’albums entre rangées et d’artistes dans une rangée sont absents. Aucun état musical réel modifié.

Publication 1.29 le 28/11/2026 : presse en cartes avec images des flux, agrandissement et défilement des playlists,
couleur `#220022`, sous-marin décoratif et point d'interrogation Help. Commit applicatif `8caaa57`,
PR 11 fusionnée (`cac2ebd`), image `2097187e6f1e`. Tests ciblés et contrôle du rendu intégré ; aucune suite complète,
sur demande explicite de l'utilisateur. Aucune dépendance ni configuration nouvelle.

Migration 33 additive, répétée uniquement sur le serveur dans une copie de la sauvegarde : 39 tables et
73 976 lignes préexistantes conservées, clés étrangères valides. Publication du seul `src/`, configuration et
volumes conservés. Production : HTTPS 1.29, conteneur sain, schéma 33 intègre, 348 fichiers applicatifs et
90 scripts/styles publics conformes à l'instantané. Le service réel relaie une image JPEG ; l'accès HTTP
aux images exige une session. Aucun favori ni playlist réel modifié pendant la vérification.
Sauvegarde `../pimedia-backups/pre-1.29-20261128T143130Z/`, image de retour arrière
`pimedia-web:pre-1.29-20261128T143130Z`. L'ancien code peut conserver la nouvelle colonne ; une restauration
complète de SQLite doit préserver les écritures reçues depuis la sauvegarde.

L'accès SSH macOS existant utilise `UseKeychain=yes`, `BatchMode=yes` et `StrictHostKeyChecking=yes` avec
la clé de déploiement configurée. Il ne nécessite aucune recherche d'identité dans d'autres agents SSH.

Publication 1.28 puis 1.28.1 le 28/11/2026 : favoris triés par date d’ajout, pagination indépendante
et portraits ronds approuvés par l’utilisateur. La 1.28.1 rétablit les photos Last.fm renvoyées avec un
ancien hôte par Subsonic, dans le service commun aux favoris et à la fiche artiste. Elle borne à trois
les recherches de portraits simultanées, limite transmise par le serveur. Aucun changement de schéma.

Commits applicatifs `567f04a` puis `34fda4b`, image finale `ecfdfd122442`. Vérification en production :
Towards Rebirth de Ripper en tête des 234 albums ; photo de Red Axes renvoyée par le service réel avec
source Subsonic. HTTPS 1.28.1, conteneur sain, schéma 32 intègre et sans clé étrangère orpheline ;
340 fichiers applicatifs et 88 scripts/styles publics conformes. Contrôles ciblés uniquement, à la demande
de l’utilisateur. Configuration, volumes et favoris conservés ; aucune étoile modifiée pour les vérifications.
Sauvegardes code/configuration/SQLite : `../pimedia-backups/pre-1.28-20261128T134153Z/` puis
`../pimedia-backups/pre-1.28.1-20261128T134901Z/`, images correspondantes conservées pour retour arrière.

Correctif 1.27.1 publié le 28/11/2026 après retour immédiat : le menu principal démarre ouvert et garde
sa colonne avec toutes les anciennes préférences ; les suggestions de l’accueil dédoublonnent les albums.
Commit applicatif `3b14bf9`, image `a533827ea7d2`. Tests ciblés et contrôle visuel bureau/mobile ; aucune
nouvelle suite complète à la demande de l’utilisateur. HTTPS et version 1.27.1 vérifiés, conteneur sain,
340 fichiers applicatifs et 88 ressources publiques conformes. Schéma 32 inchangé, intégrité et clés
étrangères valides. Sauvegarde préalable `../pimedia-backups/pre-1.27.1-20261128T132112Z/` et image
`pimedia-web:pre-1.27.1-20261128T132112Z`. Configuration, volumes et fichiers musicaux conservés.

Publication 1.27 du 28/11/2026 : livraison regroupée de l’accueil, de la navigation, des favoris,
des sorties et des playlists. La 1.24.2 publiée hors branche a été préservée, migration 31 comprise ;
l’historique personnel est en migration 32. Sauvegarde cohérente code/configuration/SQLite dans
`../pimedia-backups/pre-1.27-20261128T131348Z/`, image de retour arrière
`pimedia-web:pre-1.27-20261128t131348z`. Migration répétée en conteneur isolé sur la sauvegarde réelle :
38 tables et 73 910 lignes existantes conservées. Les sources du commit `8dface8` ont été copiées
seules, sans écraser le `.env` ni les fichiers Compose du serveur. Image `68ac4ed2e675`, service web
sain, version publique 1.27, schéma 32 intègre et sans clé étrangère orpheline ; 340 fichiers applicatifs
et 88 ressources HTTPS conformes. Aucune nouvelle suite complète à la demande de l’utilisateur.

Publication 1.18 vérifiée le 27/11/2026 sur https://music2.foos.fr : conteneur sain, version publique,
253 fichiers exécutés et 62 ressources HTTPS conformes à la livraison isolée de la 1.17. Menu et pastille
confirmés dans le HTML publié. Aucune migration : schéma 22, intégrité et clés étrangères valides,
notification n° 1 à Mnu conservée. Aucun message supplémentaire envoyé. Sauvegarde code/configuration/SQLite :
`../pimedia-backups/pre-1.18-20261127T005355Z/` ; image précédente `pimedia-web:pre-1.18-20261127t005355z`.
Les dix fichiers applicatifs modifiés ou ajoutés se limitent au menu de compte et à son signal de notification.
Photo visible sur mobile ; notifications et déconnexion retirées de la navigation principale. Copie ciblée de
`src/`, reconstruction du seul service web. Code de production 1.17 comparé à l’instantané avant publication ;
configuration et volume de données conservés. Validation : cinq tests de versions, 58 contrôles du composant
mobile, parcours Notifications/PC/mobile et Chrome à 1440/390/320 px, ainsi que 667×375 en paysage,
clair/sombre ; liens et vraie déconnexion vérifiés sur des comptes de test. Aucun changement backend.
Le retour de code peut conserver la base actuelle et les messages reçus.

Publication 1.17 le 27/11/2026 : notifications administratives privées et refus des fichiers audio seuls.
Livraison isolée issue du code de production 1.16, avec les correctifs de cache d’attribution et de rangement
précédemment préparés en 1.16.1. Copie ciblée de `src/`, puis `docker compose up -d --build web` : configuration,
volumes, documentation distante et autres fichiers préservés. Les 303 fichiers source préexistants avaient
été comparés à l’instantané avant publication ; les 16 fichiers applicatifs modifiés ou ajoutés sont ceux testés.
Migration 22 additive : table notifications indépendante. Répétition sur une copie de la base de production,
contenu des 26 tables existantes conservé. Validation : 154 tests Python et parcours Notifications/PC/mobile ;
Chrome à 1440/390/320 px clair/sombre. En production : 251 fichiers exécutés et 60 ressources HTTPS conformes,
version 1.17, santé HTTP et Docker, intégrité SQLite et clés étrangères valides. Refus MP3 HTTP 400 sans
écriture vérifié. Notification n° 1 envoyée à Mnu via l’API en service, en utilisant une session administrative
temporaire supprimée après l’envoi ; clé de dédoublonnage liée à l’envoi 18. Aucun message envoyé à un autre membre.
Le MP3 de cet envoi a été retiré sur demande ; copie de récupération hors catalogue dans
`/data/removed-uploads/upload-18/`, SHA-256 `3509600ba2224c1095ff55750046911650c431b413787c1e588c72f25462043b`.
Scan Subsonic terminé et disparition de la recherche vérifiée ; ancienne fiche encore lisible par son ID.
Sauvegarde code/configuration/SQLite : `../pimedia-backups/pre-1.17-20261127T002811Z/` ; image précédente :
`pimedia-web:pre-1.17-20261127t002811z`. La migration ajoute une table sans modifier les tables existantes :
l’ancien code peut conserver la base courante ; les notifications y restent stockées sans interface dans
l’ancienne version. Toute restauration complète de SQLite doit préserver les écritures reçues depuis la sauvegarde.

Publication 1.16 le 26/11/2026 : Help est organisé en sept thèmes et 39 guides pas à pas,
avec mises en avant du salon, des paroles synchronisées et des journaux.
Publication le 26/11/2026 depuis une livraison isolée de la production 1.15.2, par
`deploy/pc/push.sh` (empreinte `e01ea663204e`). Seuls les 12 fichiers applicatifs Help
diffèrent de la production précédente. Les 245 fichiers exécutés et 64 ressources HTTPS, dont les
six captures, correspondent à cette livraison. Menu et titre Help, sept thèmes, 39 guides et
117 étapes confirmés par HTTPS. Conteneur sain, configuration et volume de données conservés ;
SQLite intègre au schéma 21, clés étrangères valides. Les recherches et autres écritures reçues
pendant la publication sont conservées. Sauvegarde code/configuration/SQLite :
`../pimedia-backups/pre-1.16-20261126T221729Z/` ; image précédente `pimedia-web:pre-1.16-20261126t221729z`.
Aucune migration. Le retour de code peut conserver la base courante.
Validation de la livraison exacte : 12 groupes Help, parcours PC général, parcours mobile complet
et cinq tests de versions réussis.

Publication 1.15.2 le 26/11/2026 : le menu et le titre de la page d’aide deviennent « Help »,
plus court sur mobile, à la demande de l’utilisateur. Correction de texte sur la 1.15.1, sans tests relancés.
Mise à jour ciblée et reconstruction Docker ; HTTPS confirme le nouveau libellé, la version et la santé du site.
Aucune migration ni modification de configuration. Sauvegarde code/configuration/SQLite :
`../pimedia-backups/pre-1.15.2-20261126T213916Z/` ; image précédente : `pimedia-web:pre-1.15.2-20261126t213916z`.

Publication 1.15.1 le 26/11/2026 : le menu « Nouveautés » et le titre de sa page deviennent
« Découvrir l’application ». Correction de libellé au troisième numéro, publiée sur la version mobile 1.15.
Mise à jour ciblée des textes, de l’historique et du commentaire du composant, puis reconstruction Docker.
Les 235 autres fichiers applicatifs restent identiques à la 1.15 ; aucune migration ni modification de
configuration. HTTPS confirme la version, le menu et le titre ; conteneur sain. Aucune suite de tests
relancée, conformément à la consigne sur les modifications de texte du 26/11/2026.
Sauvegarde cohérente code/configuration/SQLite : `../pimedia-backups/pre-1.15.1-20261126T212908Z/` ;
image précédente : `pimedia-web:pre-1.15.1-20261126t212908z`. Le retour de code peut conserver la base courante.

Publication 1.15 le 26/11/2026 : responsive isolé pour les petits écrans, menu artistes/playlists
et salon en volets ; CSS et JS mobiles dédiés. Navigation PC et moteur YouTube conservés. L’instantané
reprend la production 1.14.2 et ajoute seulement cette évolution ; les travaux de tags et de textes encore
préparés séparément ne sont pas inclus.
Publication le 26/11/2026 depuis l’instantané testé du commit `376064d`, par
`deploy/pc/push.sh`. Version publique 1.15, conteneur sain, 238 fichiers applicatifs et
57 ressources HTTPS conformes. Validation de cet instantané : 58 contrôles mobiles,
parcours complet mobile, parcours PC général et cinq tests de versions. Configuration et volume de données
conservés ; SQLite intègre au schéma 21, clés étrangères valides. Les messages et sessions reçus pendant
la publication sont conservés. Sauvegarde code/configuration/SQLite : `../pimedia-backups/pre-1.15-20261126T212335Z/` ;
image précédente `pimedia-web:pre-1.15-20261126t212335z`. Aucune migration ; le retour de code peut conserver la base courante.

Publication 1.14.2 le 26/11/2026 : correctif de priorité des biographies, Last.fm via l'API Subsonic avant
Wikipédia français puis anglais, depuis l'instantané du commit dédié `81f5d3f`, par `deploy/pc/push.sh`.
Le code et la note de version de ce correctif sont les seules différences applicatives avec la production
précédente. Validation initiale : 30 tests Python ciblés et parcours jsdom PC général ; 12 tests biographies/versions
passent aussi sur l'instantané isolé. En production : version publique 1.14.2, 234 fichiers applicatifs conformes,
conteneur sain, aucune erreur de démarrage ; biographie du groupe Jungle et lien Last.fm vérifiés sur la route réelle.
SQLite reste au schéma 21, intègre, avec clés étrangères valides et comptages métier conservés. Configuration
inchangée, aucune nouvelle dépendance déclarée. Sauvegarde code/configuration/SQLite :
`../pimedia-backups/pre-1.14.2-20261126T211022Z/` ; image précédente
`pimedia-web:pre-1.14.2-20261126t211022z`. Le retour arrière peut conserver la base actuelle.

Publication 1.14 le 22/11/2026 : commentaires privés des recommandations, depuis l'instantané testé du
commit `68ba21a`, par `deploy/pc/push.sh`. Version mineure pour cette nouvelle possibilité, conformément
à la nomenclature confirmée par l'utilisateur ; troisième numéro réservé aux corrections de bugs. Une simple
renumérotation ne justifie pas de relancer la suite complète : contrôle ciblé de l'historique des versions.
Le correctif de tags préparé séparément n'est pas inclus.
Migration web 21 : fils de commentaires, archivage et curseurs de lecture des deux participants. Répétition
sur une copie de sauvegarde : valeurs des 25 tables existantes, identifiants et marqueurs de lecture conservés.
Sauvegarde cohérente code/configuration/SQLite : `../pimedia-backups/pre-1.14-20261122T210559Z/` ;
image précédente `pimedia-web:pre-1.14-20261122t210559z`. Configuration et dépendances conservées.
Validation de l'instantané : 869 tests Python et quatre parcours jsdom PC. En production : version publique
1.14, 234 fichiers applicatifs et 53 ressources HTTPS conformes, conteneur sain, SQLite intègre au schéma 21,
clés étrangères et données métier conservées. Les contrôles de session/CSRF ne créent aucun commentaire réel.
Attention au retour vers une ancienne image : l'unicité des conseils est maintenant partielle (conseils actifs).
Le code 1.13 ne peut pas être remis seul sur ce schéma. Préparer un retour code/base cohérent en tenant compte
des écritures reçues depuis la sauvegarde ; ne pas restaurer aveuglément l'ancienne base.

Publication 1.13 le 21/11/2026 : recommandations de morceaux avec lecture groupée et retrait individuel,
depuis l'instantané testé du commit `da9edc6`, par `deploy/pc/push.sh`. Migration web 20 : les tables
`listen_later` et `recommendations` acceptent les morceaux Subsonic. Reconstruction transactionnelle,
identifiants et marqueurs de lecture conservés ; répétée sur une copie de la sauvegarde avant publication.
Sauvegarde cohérente code/configuration/SQLite : `../pimedia-backups/pre-1.13-20261121T174551Z/` ; image
précédente `pimedia-web:pre-1.13-20261121t174551z`. Aucun nouveau réglage ni dépendance ; `.env` inchangé.
Validation : 853 tests Python et trois parcours jsdom PC, Chrome à deux comptes avec SSE et six rendus.
En production : version publique 1.13, 231 fichiers applicatifs et 52 ressources HTTPS conformes,
conteneur sain sans erreur de démarrage. SQLite intègre au schéma 20, clés étrangères valides et données
métier conservées ; contrôles de session et CSRF réussis sans écriture de données utilisateur.
Le retour de code utilise l'image conservée ; toute restauration SQLite doit tenir compte des écritures
reçues depuis la sauvegarde. Les commits restent locaux, séparés par évolution ; aucun push Git.

Publication 1.12 le 20/11/2026 : instantané de la 1.11.1 avec les colonnes configurables, sans les changements
de progression des tags 1.11.3 préparés séparément. 148 tests Python et les deux parcours PC principaux
rejoués sur cet instantané, publication par `deploy/pc/push.sh`. Les 231 fichiers applicatifs et 52 ressources
HTTPS sont conformes ; version publique 1.12, conteneur sain et aucun marqueur d’erreur de démarrage.
Sauvegarde code/configuration/données avec copie SQLite cohérente :
`../pimedia-backups/pre-1.12-20261119T230713Z/`, image précédente `pimedia-web:pre-1.12-20261119t230713z`.
SQLite reste intègre au schéma 19, données conservées. Aucun changement d’infrastructure ni tag réel écrit.

L'éditeur de tags 1.11, publié le 18/11/2026, ajoute Mutagen 1.47.0
aux dépendances PC ; reconstruire l'image lors d'une mise à jour. Il réutilise `MUSIC_DIR` monté en
écriture et le volume de données existants, sous le même UID/GID que la musique. Les sauvegardes techniques
restent hors de la musique dans `<data_dir>/audio-tag-backups` (24 h, huit lots, 4 Gio pour les lots terminés).
Prévoir l'espace pour les originaux et les copies temporaires. Aucun nouveau volume, réglage obligatoire ni
migration SQL. Discogs réutilise son jeton configuré ; MusicBrainz n'exige pas de clé pour la consultation.
Le comportement du vrai Subsonic après regroupement des tags d'album/artiste, notamment les liens,
commentaires et favoris, reste à vérifier sur une copie. Voir [Tags d'albums](features/tags-albums.md).

Publication 1.11 : instantané figé du code testé, 230 fichiers applicatifs conformes dans le conteneur,
HTTPS et note de version vérifiés. Le droit d'édition est `coverArt`, sans exiger `admin` ; le scan réutilise
un administrateur connu valide. Sauvegarde préalable code/configuration/données avec copie SQLite cohérente :
`../pimedia-backups/pre-1.11-20261117T234433Z/`. Image précédente conservée :
`pimedia-web:pre-1.11-20261117t234433z`. SQLite reste au schéma 19, intègre, et les données sont conservées.
Aucun enregistrement de tags ni test d'écriture sur la musique de production pendant les contrôles.

Publication 1.11.1 le 18/11/2026 : style en premier et résultats d'éditions en cartes. L'image est reconstruite
depuis l'instantané testé ; les 230 fichiers applicatifs et les JS/CSS publics sont conformes, la santé HTTPS,
le conteneur et la note publique vérifiés. Sauvegarde préalable code/configuration/données avec copie SQLite
cohérente : `../pimedia-backups/pre-1.11.1-20261118T000805Z/`. Image 1.11 conservée sous
`pimedia-web:pre-1.11.1-20261118t000805z`. Schéma 19, intégrité et données métier inchangés ; aucun tag réel écrit.

Publication 1.12.1 le 20/11/2026 : progression de la préparation et de l’enregistrement des tags, puis
suivi distinct de l’actualisation. Numérotation corrigée après publication de la 1.12 ; instantané basé
sur cette version, colonnes des morceaux conservées. Déploiement par `deploy/pc/push.sh` après 116 tests
Python et deux parcours PC sur l’instantané exact. Les 231 fichiers applicatifs et 52 ressources publiques
sont conformes ; santé HTTPS, version publique et conteneur sain vérifiés, aucune erreur de démarrage.
SQLite intègre au schéma 19, données métier conservées. Sauvegarde préalable :
`../pimedia-backups/pre-1.12.1-20261120T190256Z/`, image `pimedia-web:pre-1.12.1-20261120t190256z`.
Aucun tag réel modifié. Accès SSH de déploiement : compte `subsonic` sur l’hôte du projet, avec la clé
existante et vérification stricte de l’identité d’hôte ; ne pas utiliser les comptes music ou thomas.

Deux éditions, deux déploiements indépendants : le **site web** (édition PC, sur le serveur) et le **Pi** (station
musicale). Une mise à jour de l'un ne touche jamais l'autre.

| | Site web (PC) | Pi |
|---|---|---|
| Où | le serveur (Docker) | le Raspberry Pi |
| Mise à jour | `bash deploy/pc/push.sh utilisateur@serveur` | `bash deploy/pi/push.sh pi@adresse-du-pi` |
| Premier déploiement | voir « Site web » ci-dessous | `install.sh` (Pi neuf) |
| Retour arrière | remettre l'ancien code, relancer `push.sh` | `ssh pi@… 'bash deploy.sh --rollback'` |
| Données | volume Docker `web-data` (base du site) | `~/.local/share/pi-media/` |

**Avant chaque mise à jour du site avec du nouveau** : ajouter la version en tête de `src/i18n/versions.yaml`
(page « Versions ») ; `push.sh` affiche la version envoyée et le rappelle si elle n'est pas datée du jour.

Les commandes se lancent depuis le dossier `sources/` du projet, sur ton poste.

## Site web (édition PC)

### Compteurs de la bibliothèque (facultatif, 1.7.12)

Le site peut lire les statistiques que Subsonic a déjà enregistrées après son scan. Monter son fichier
`subsonic.properties` en lecture seule avec `compose.statistics.yaml`, en plus des fichiers Compose habituels :

```dotenv
COMPOSE_FILE=compose.yaml:compose.subsonic.yaml:compose.statistics.yaml
SUBSONIC_PROPERTIES_FILE=/chemin/des/donnees/subsonic.properties
```

Le chemin désigne **le fichier existant sur l’hôte Docker**, lisible par l’utilisateur du conteneur web.
Le montage refuse de créer un dossier si ce fichier manque. Ne pas changer les permissions de la configuration
Subsonic pour l’exposer publiquement. Le navigateur ne reçoit que les compteurs et la date du scan.
Le fichier n’est ni copié dans l’image ni servi par HTTP, et le site ne le modifie jamais.
Subsonic conserve déjà ces chiffres entre les redémarrages : aucune nouvelle base, tâche planifiée ou clé API.
L’accueil prend les nouveaux chiffres lors de sa prochaine ouverture après un scan terminé.

Hors Docker, régler `PI_MEDIA_WEB_SUBSONIC_STATISTICS_FILE` sur le fichier lisible en lecture seule.
Sans cette option, le reste du site fonctionne et le bloc des compteurs reste masqué. Si le fichier monté est
remplacé manuellement par renommage (restauration de sauvegarde), recréer le conteneur web pour renouveler ce
montage de fichier. Les sauvegardes ordinaires de Subsonic mettent à jour le fichier en place.

### Premier déploiement
Le site s'installe sous **le même utilisateur que Subsonic** (`music`), dans son dossier personnel : `~music/pimedia`.
Ainsi les fichiers envoyés appartiennent à `music`, comme le reste de la musique. Le site a sa propre base (volume
`pimedia_web-data`) ; il lit la bibliothèque dans Subsonic.

1. Sur le serveur : Docker installé, `music` dans le groupe `docker` (`sudo usermod -aG docker music`, puis se reconnecter).
2. **Joindre Subsonic.** Dans le conteneur du site, `127.0.0.1` est le conteneur lui-même, jamais le serveur :
   - Subsonic dans un conteneur (cas du serveur) : le site rejoint le réseau Docker de Subsonic et l'appelle par son nom.
     Une fois : `docker network create subsonic && docker network connect subsonic <conteneur Subsonic>` (sans
     redémarrage ; si Subsonic est lancé par un `compose.yaml`, y déclarer ce réseau externe pour qu'il le garde quand
     le conteneur est recréé). Dans le `.env` : `COMPOSE_FILE=compose.yaml:compose.subsonic.yaml`,
     `SUBSONIC_NETWORK=subsonic`, `SUBSONIC_URL=http://<conteneur Subsonic>:4040` (port interne du conteneur) ;
   - Subsonic hors Docker, ou port publié sur toutes les interfaces : `SUBSONIC_URL=http://host.docker.internal:4040`.
3. Créer `~music/pimedia/.env` à partir de `.env.example` (l'exemple explique chaque réglage). En plus de l'étape 2 :
   - `WEB_SECURE_COOKIE=true` (site en HTTPS, sinon la connexion échoue) et `WEB_TRUST_PROXY=true` (derrière Apache) ;
   - `APP_UID` / `APP_GID` : ceux de `music` (`id music`) ;
   - `MUSIC_DIR` : la racine de la musique (celle que Subsonic voit), pour la page « Envoyer » et le rangement ;
   - `SUBSONIC_PUBLIC_URL` : l'adresse de Subsonic pour les personnes (ex. `https://music.foos.fr`) quand
     `SUBSONIC_URL` est interne : bouton « Ouvrir mes réglages Subsonic » (Last.fm) de la page « Mon compte ».
4. Lancer `bash deploy/pc/push.sh music@serveur` depuis ton poste. Vérifier, sur le serveur, dans `~/pimedia` :
   ```bash
   curl -s 127.0.0.1:8200/health
   docker compose exec web python3 -c "import urllib.request as u, os; print(u.urlopen(os.environ['PI_MEDIA_WEB_SUBSONIC_URL'] + '/rest/ping.view').status)"
   ```
   La seconde vérifie que le conteneur joint Subsonic (200 attendu ; sinon revoir l'étape 2).
5. Apache en HTTPS devant (le site écoute sur `127.0.0.1:8200`) : `deploy/pc/apache-exemple.conf` (redirection HTTP,
   certificat Let's Encrypt, salon sans tampon, envois de 2 Go ; les commandes sont en tête du fichier). nginx :
   `deploy/pc/nginx-exemple.conf`.
6. Se connecter une fois avec un compte **administrateur** de Subsonic (nécessaire au scan après un envoi de musique).

Déjà installé sous un autre utilisateur ? Le volume des données (`pimedia_web-data`) appartient à l'ancien uid ; après le
premier `push.sh` sous `music`, le lui donner une fois :
```bash
ssh music@serveur 'cd pimedia && docker compose down && docker run --rm -v pimedia_web-data:/data alpine chown -R "$(id -u):$(id -g)" /data && docker compose up -d web'
```

### Mise à jour
La version 1.7.10 ajoute `DISCOGS_API_KEY` au `.env` et son passage à `PI_MEDIA_WEB_DISCOGS_API_KEY` dans le conteneur
web. Jeton personnel Discogs, facultatif et strictement côté serveur ; ne pas le copier dans une commande ou un journal.
`LASTFM_API_KEY` active les critères auditeurs/écoutes des albums en plus des pochettes. Après réglage,
reconstruire/recréer le conteneur web pour charger la configuration. Aucun changement de schéma.

```bash
bash deploy/pc/push.sh utilisateur@serveur
```
Le script copie le code (sans toucher au `.env` du serveur ni aux données), puis relance
`docker compose up -d --build web`. Les migrations de la base s'appliquent toutes seules au démarrage.
Les dossiers `.git`, `.idea` et `.vscode` sont exclus : les métadonnées du dépôt et de l'éditeur ne sont pas déployées
et les éventuelles configurations déjà présentes sur le serveur sont préservées.
La reconstruction installe aussi les nouvelles dépendances de `requirements.txt` (ex. `ytmusicapi`, 27/10/2026).

### Vérifier, lire le journal
```bash
ssh utilisateur@serveur 'cd pimedia && docker compose ps web && docker compose logs --tail 50 web'
```
Le site répond sur `/health` (`curl -s https://domaine/health` → `{"ok": true}` ; pas `curl -I` : le site ne gère pas
`HEAD`). Après une mise à jour, recharger la page en forçant (Cmd+Maj+R).

Le service `web` utilise le pilote Docker `local` avec rotation : au plus trois fichiers de 10 Mo avant
compression, les plus anciens étant supprimés automatiquement. La lecture reste `docker compose logs web`.
La rotation est gérée par Docker ; aucun programme `logrotate` ne doit modifier ses fichiers internes.
Référence : [pilote local Docker](https://docs.docker.com/engine/logging/drivers/local/).
Cette configuration s’applique lors de la recréation du conteneur (`docker compose up -d web` lors du
prochain déploiement). Elle ne borne pas les journaux Apache/nginx de l’hôte ni ceux du Pi.
Vérification après déploiement :
```bash
docker inspect --format '{{json .HostConfig.LogConfig}}' "$(docker compose ps -q web)"
```
Le résultat doit annoncer `local`, `max-size=10m` et `max-file=3`.

### Pièges rencontrés au premier déploiement
- **503 d'Apache alors que `127.0.0.1:8200/health` répond** : un autre vhost porte le même nom (ex. un ancien
  `<domaine>-le-ssl.conf` créé par `certbot --apache`) et passe avant. `sudo apache2ctl -S | grep <domaine>` ne doit
  montrer qu'une ligne par port ; le journal (`/var/log/apache2/error.log`) dit vers quel port Apache essaie d'aller.
  Retirer le lien en trop dans `sites-enabled/`, puis `configtest` et `reload`.
- **« Incoming : rangement impossible (Permission denied) » dans le journal** : des dossiers de `Incoming` appartiennent
  à un autre compte (root après un `sudo cp` ou un `scp root@…`). Déplacer un dossier demande d'avoir le droit d'écrire
  dessus : `sudo chown -R <utilisateur de Subsonic>:<groupe> <MUSIC_DIR>/Incoming`.
- **Ce qui est déjà dans `Incoming` est rangé aussi** (album bien nommé, inchangé depuis `INCOMING_WAIT_HOURS`) : mettre
  `INCOMING_WAIT_HOURS=0` pour ne ranger que les envois du site.

### Mémoire
Le site est limité à `WEB_MEM_LIMIT` (512m par défaut) : s'il dépasse, seul son conteneur est relancé. Le plus gros
consommateur reste Subsonic (Java), surtout pendant un scan : le limiter aussi dans **son** `compose.yaml` (sur le
serveur, pas dans ce dépôt), avec une limite du conteneur un peu au-dessus de la mémoire donnée à Java :
```yaml
    mem_limit: 1g
    environment:
      SUBSONIC_MAX_MEMORY: 512   # Mo pour Java ; vérifier que l'image le prend en compte (docker exec subsonic ps aux)
```
Contrôle : `docker stats --no-stream`.

### Sans Docker
Service systemd utilisateur : `deploy/pc/pimedia-web.service` (le fichier explique l'installation).

### Envoi de musique et rangement (facultatif)
Le site range les envois dans la bibliothèque : un zip est décompressé, chaque album bien nommé (`Artiste/Album/titre`)
part aussitôt chez son artiste, le reste attend dans `<MUSIC_DIR>/Incoming/`. Fonctionnement détaillé, exemples et
règles : `docs/features/envoi-fichiers.md`. Ce qui a été rangé automatiquement est noté dans `docker compose logs web`.

- `MUSIC_DIR` = la racine de la musique sur l'hôte, celle que Subsonic monte en lecture seule sur `/var/music` (image
  `gzurowski/subsonic`), ex. `/media/090c1ace-…/Music`. Le site la monte en écriture sur `/music` : il y crée des dossiers
  d'artistes et d'albums, et `Incoming` s'il manque ; il n'écrase et n'efface jamais rien dans la bibliothèque.
  Vide : `datas/Music` à côté de `compose.yaml` (test en local : `mkdir -p datas/Music`).
- `INCOMING_WAIT_HOURS` (1) : un album corrigé à la main dans `Incoming/Artiste/Album` est rangé après ce délai sans
  changement (0 = jamais).
- Le conteneur tourne sous l'uid/gid de `music` (`APP_UID`, `APP_GID`, appliqués à la construction de l'image) : il a
  les mêmes droits que `music` sur la musique, sans groupe à créer. Fichiers `664`, dossiers `775`.
- Taille : 300 Mo par fichier audio, 2 Go par zip (4 Go une fois décompressé). Le proxy doit laisser passer ces envois :
  `deploy/pc/nginx-exemple.conf` et `apache-exemple.conf` ont un bloc `/api/upload` pour cela (sinon refus « 413 »).
- Le scan (`startScan`) est réservé aux administrateurs de Subsonic : le site le lance avec le compte de la personne si elle
  est administratrice, sinon avec un administrateur qui s'est déjà connecté au site. **Un administrateur doit donc s'être
  connecté une fois au site** ; sans cela, les fichiers sont bien rangés mais n'apparaissent qu'au prochain scan de Subsonic.
- Si le site ne peut pas écrire, la page « Envoyer » le dit.

## Pi

### Mise à jour d'un Pi déjà installé
```bash
bash deploy/pi/push.sh pi@adresse-du-pi
```
Le script fabrique l'archive (`dist/pi-media-<date>.tar.gz`), l'envoie avec `deploy.sh` et l'installe. Les trois dernières
versions sont gardées sur le Pi ; les données (`.env`, base) ne sont jamais touchées.

### Retour arrière, état
```bash
ssh pi@adresse-du-pi 'bash deploy.sh --rollback'
ssh pi@adresse-du-pi 'bash deploy.sh --status'
```

### Pi neuf
Prérequis : Raspberry Pi OS 64 bits avec bureau, connexion automatique, accès Internet.
1. `python3 deploy/pi/build_archive.py` : crée `dist/` (archive, `install.sh`, `deploy.sh`, `migration.sh`).
2. Copier ces fichiers sur le Pi, dans un même dossier.
3. Sur le Pi : `bash install.sh` (paquets, AirPlay, Bluetooth, démarrage automatique, puis l'application ; les réglages
   manquants — adresse Subsonic, compte — sont demandés).
4. Une étape seule peut être refaite : `bash install.sh --etape airplay` (autres : paquets, applis, reglages, bureau, son,
   bluetooth, autorisations).

Ensuite, seules les mises à jour (`push.sh` ou `deploy.sh`) sont nécessaires.

### Essayer l'édition Pi sur le poste (Docker, sans le Pi)
Pour voir la page web du Pi et répéter une mise à jour sur le Mac avant de l'envoyer sur le vrai Pi.

| Subsonic | Commande | Adresse |
|---|---|---|
| le vrai (`.env`) | `docker compose --profile pi up -d --build pi` | `http://127.0.0.1:8399` (Traefik : `https://pi.pimedia.localhost`) |
| faux, de démonstration | `docker compose --profile pi-demo up -d --build pi-demo` | `http://127.0.0.1:8499` (Traefik : `https://pi-demo.pimedia.localhost`) |

- **Comme sur le Pi** : l'image `docker/pi/` est une Debian bookworm (comme Raspberry Pi OS 64 bits) avec l'utilisateur
  `pi` et les paquets que demande `deploy.sh` (python3, python3-yaml, mpv, curl). L'archive y est fabriquée par
  `deploy/pi/build_archive.py` (version = date et heure **UTC** de la construction) et installée au démarrage du conteneur
  par `deploy.sh` : `releases/`, lien `current`, `.env` et base dans le volume (`pi-data`, ou `pi-demo-data`).
  Au redémarrage, une version déjà installée n'est pas réinstallée : `deploy.sh --start` relance la version active.
- **Sans systemd** dans le conteneur : `deploy.sh` lance le serveur lui-même (`PI_MEDIA_SERVICE=direct`, réglé dans
  l'image ; journal dans `~/.local/share/pi-media/server.log`, affiché par `docker compose logs pi`). Sur le vrai Pi,
  cette variable n'existe pas : rien ne change (service `subsonic-web` de systemd).
- **Vrai Subsonic** : adresse `SUBSONIC_URL` du `.env` (ou `PI_SUBSONIC_URL` si elle diffère), compte du Pi
  `PI_SUBSONIC_USER` / `PI_SUBSONIC_PASS` (modèle : `.env.example`). Vides : la page affiche « Serveur non configuré » ;
  les saisir une fois dans le conteneur, gardés dans le volume :
  `docker compose exec -it pi bash /opt/pi-media/deploy.sh --configure`.
- **Faux Subsonic** : service `pi-subsonic` (image des tests, `tests/demo_subsonic.py`, bibliothèque inventée de la
  démonstration PC, compte `alice`), lancé tout seul avec `pi-demo`.
- **Son** : le vrai mpv, avec une sortie audio nulle (`ao=null` dans `~/.config/mpv/mpv.conf` de l'image) : la lecture
  haute fidélité avance comme sur le Pi, sans rien jouer. Dans le navigateur, le son est celui du Mac.
- **Pas dans le conteneur** : menu tactile Tk, écran (veille, luminosité), sortie audio et volume du système, Bluetooth,
  AirPlay, bouton Éteindre. La saisie depuis le téléphone démarre mais son port (8100) n'est pas ouvert hors du conteneur.

Répéter une mise à jour, comme `push.sh` mais vers le conteneur (qui doit tourner) :
```bash
bash docker/pi/push.sh                                # ou : bash docker/pi/push.sh pi-demo
docker compose exec pi bash /opt/pi-media/deploy.sh --status
docker compose exec pi bash /opt/pi-media/deploy.sh --rollback
```
`docker/pi/push.sh` fabrique l'archive sur le Mac, la copie avec `deploy.sh` dans le dossier de `pi`, puis lance
`deploy.sh` (vérification `/health`, retour automatique en cas d'échec). Reconstruire l'image (`up -d --build pi`) installe
aussi la nouvelle version par-dessus l'ancienne au démarrage.

Repartir de zéro (versions et données du Pi de test seulement ; **pas** `docker compose down -v`, qui effacerait aussi
le volume du site) :
```bash
docker compose --profile pi rm -sf pi && docker volume rm pimedia_pi-data
```

## Avant de déployer

La 1.10.3 regroupe les accès du site dans `pimedia/webapp/library/` et ajoute `anyascii==0.3.3` aux dépendances PC.
Publiée le 18/11/2026 sur https://music2.foos.fr depuis l’archive du commit `c52cf40`, par `deploy/pc/push.sh`.
Sauvegarde cohérente code/configuration/SQLite : `../pimedia-backups/pre-1.10.3-20261117T231434Z` ;
image précédente : `pimedia-web:pre-1.10.3-20261117t231434z`. Aucun changement de schéma (19), de configuration ni des dépendances Pi.
Les 219 fichiers applicatifs, AnyASCII et la santé HTTPS sont vérifiés ; SQLite est intègre et ses comptages conservés.
Le rangement automatique d’Incoming a placé l’album Trentemøller ; dix fichiers identiques avant/après et indexation
Subsonic confirmés après scan. La note 1.10.3 est datée du 18/11/2026. PR différée ; recharger avec Cmd+Maj+R.
Pour une mise à jour ultérieure, envoyer l’arbre complet : le déplacement des modules nécessite la suppression
des anciens chemins, assurée par le script habituel. Le code partagé et le Pi restent sans dépendance à AnyASCII.


La 1.10.2 remplace les écoutes par le style sur les cartes d’albums, sauf dans « Plus écoutés » ; la fiche
album garde les écoutes. Aucun changement de schéma, de configuration ou de dépendance.
Publiée le 17/11/2026 sur https://music2.foos.fr par `deploy/pc/push.sh`, après 71 tests Python ciblés,
344 contrôles du parcours PC jsdom et rendu Chrome (grilles normale/compacte, 1440/390/320 px).
Sauvegarde cohérente code/configuration/SQLite : `../pimedia-backups/pre-1.10.2-20261117T202115Z` ;
image précédente : `pimedia-web:pre-1.10.2-20261117t202115z`.
SSH utilise la clé déjà prévue par le projet avec `UseKeychain=yes`, sans modifier la configuration SSH.
Le conteneur et HTTPS sont sains ; version 1.10.2, 216 fichiers applicatifs et ressources publiques vérifiés.
JavaScript/CSS servis avec l’empreinte `a94804d512`. SQLite reste au schéma 19, intègre ; comptes et
données existantes conservés. Aucun compte ou jeton utilisateur utilisé pour ces vérifications.
La suite complète, les autres parcours et la navigation connectée en production n’ont pas été rejoués.
Recharger avec Cmd+Maj+R.

La 1.10.1 ne change ni le schéma ni la configuration. Elle relie le lecteur aux routes existantes de file
Subsonic et ajoute une copie locale par compte. Publiée le 12/11/2026 sur https://music2.foos.fr après
694 tests Python et les sept parcours jsdom ; les deux parcours PC ont été rejoués sur le code final.
Sauvegarde cohérente du code, de la configuration et de SQLite : `../pimedia-backups/pre-1.10.1-20261112T200913Z`.
Image précédente conservée : `pimedia-web:pre-1.10.1-20261112t200913z`. Publication par `deploy/pc/push.sh`,
sans modifier le `.env` ni les volumes. Le conteneur est sain ; les 216 fichiers applicatifs correspondent
aux sources testées. HTTPS, version, scripts versionnés et connexion publique dans jsdom vérifiés ;
les routes de file exigent session et CSRF. SQLite reste au schéma 19, intègre, avec les compteurs inchangés.
Aucun compte ni file de production utilisé pour les tests connectés. Recharger la page avec Cmd+Maj+R.

La 1.10 ajoute la migration web 19 : `upload_history` et `upload_albums`, pour attribuer les nouveaux envois
au compte connecté et afficher l’auteur sur les albums. Aucun nouveau réglage d’environnement.
L’historique est initialement vide : les anciens envois ne peuvent pas être attribués rétroactivement.
Sauvegarder SQLite via son API de backup, archiver code/configuration et conserver l’image précédente.
Publication du 12/11/2026 : sauvegarde ../pimedia-backups/pre-1.10-20261112T180315Z/ et image
`pimedia-web:pre-1.10-20261112t180315z`. Migration répétée sur copie sans réseau, puis schéma 19 et intégrité
vérifiés en production ; 12 comptes et les données existantes conservés. Les tables sont additives :
un retour à l’image précédente peut garder la base actuelle et ses tables inutilisées.
Les sites local et production servent la 1.10, avec 215 fichiers applicatifs identiques à l’instantané testé.
Local : service en HTTP sur 127.0.0.1:8200, démarré avec `docker compose -f compose.yaml up -d --no-build web`
pour conserver le réseau existant ; le réseau externe Traefik `proxy` est absent de cet environnement.
Validation finale : 691 tests Python et six parcours jsdom ; points de départ historiques des tests de migration
figés, attente du DOM À écouter corrigée puis parcours rejoué.

La 1.9.2 ajoute la migration web 18 : marqueurs de conseils non lus et index par destinataire.
Les conseils existants sont initialisés comme non lus ; aucune nouvelle variable ni tâche périodique.
Sauvegarder SQLite et conserver l’image précédente avant publication.
Publication du 10/11/2026 : sauvegarde cohérente dans ../pimedia-backups/pre-1.9.2-20261110T221310Z/, image pimedia-web:pre-1.9.2-20261110t221310z. Schéma 18 et intégrité vérifiés après publication.

La 1.9 ajoute la migration web 17 (listen_later et recommendations), appliquée au démarrage.
Sauvegarde cohérente avant publication : code/configuration archivés, SQLite copié par l'API backup,
image précédente conservée sous une étiquette dédiée. Aucun nouveau réglage d'environnement.
Le 10/11/2026, sauvegarde dans ../pimedia-backups/pre-1.9-20261110T202923Z/ depuis le projet distant,
image pimedia-web:pre-1.9-20261110t202923z ; schéma 17 et intégrité vérifiés après publication.
Les deux tables sont additives ; un retour à l'image précédente peut conserver la base actuelle et ses nouvelles
tables inutilisées. Une restauration de la sauvegarde SQLite doit tenir compte des écritures intervenues depuis.

La 1.8 ajoute la migration web 16 (`artist_discogs_links`), appliquée au démarrage. Sauvegarder la base de façon
cohérente et conserver l’image précédente avant mise à jour. Le `.env` et le montage facultatif des statistiques
restent ceux du serveur ; aucune nouvelle variable et aucun changement de l’édition Pi pour les fiches Discogs.

Lancer tous les tests (unitaires et parcours navigateur simulé) :
```bash
docker compose build tests && docker compose run --rm tests
```
`docker compose run --rm tests` ne reconstruit pas l'image tout seul : sans le `build`, on teste l'ancien code.

## Ce qui n'a pas été vérifié sur le vrai matériel
Voir `docs/ETAT.md` (section « Non vérifié ») : le site contre le vrai Subsonic, `install.sh` sur un Pi neuf, le bouton
Éteindre, AirPlay, mpv sur le Pi.

### Contribution acoustique permanente sur le serveur Subsonic

Le service facultatif `acoustic-contributor` peut tourner à côté de Subsonic et de PiMedia.
Dans le `.env` de cette machine, configurer `ACOUSTIC_USER` avec un compte PiMedia déjà connecté
ayant le droit de lecture de toute la collection, puis `ACOUSTIC_KEY` avec une clé aléatoire
(`openssl rand -hex 32`). Cette clé n'autorise que les trois opérations de contribution acoustique.
`ACOUSTIC_URL` désigne
PiMedia (`http://web:8200` sur le réseau Docker commun, URL HTTPS si PiMedia est distant).
PiMedia doit avoir accès à la musique locale (`MUSIC_DIR`) pour produire les extraits PCM.

```sh
docker compose --profile acoustic up -d --build web acoustic-contributor
docker compose logs --tail 50 acoustic-contributor
```

Le processus traite un titre à la fois et le conteneur est limité à `ACOUSTIC_CPU_LIMIT=0.50`
(un demi-cœur logique) et `ACOUSTIC_MEM_LIMIT=512m` par défaut. La priorité CPU relative est
également réduite. Le décodage court des extraits est réalisé par PiMedia ; le modèle et les
mesures acoustiques tournent dans le contributeur. Modifier les limites dans `.env`, puis
relancer la commande `up` pour les appliquer. Le service reste actif après redémarrage de Docker.
Pour le mettre à jour, reconstruire le conteneur avec cette même commande. Pour le suspendre :

```sh
docker compose --profile acoustic stop acoustic-contributor
```

Surveiller la progression et le débit dans **Mon compte → Analyse acoustique**. Les titres sont attribués au compte configuré et la ligne « Serveur Subsonic » affiche son débit propre. Les navigateurs continuent de participer à la même file.

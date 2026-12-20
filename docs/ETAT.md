# État du projet (à lire en premier dans une nouvelle discussion)

## Priorité des titres les plus écoutés · 1.66 (publiée le 20/12/2026)

La file des analyses approfondies et son affichage classent désormais les titres d'abord par nombre
d'écoutes, y compris lorsqu'une ancienne signature est déjà disponible. Les réservations et points
de reprise sont conservés. Les 60 tests acoustiques et les cinq tests des versions passent.
Deux fichiers publiés, santé HTTPS et 441 fichiers contrôlés. Sauvegarde ciblée
`../pimedia-backups/pre-1.66-20261220T173512Z/` et image `pimedia-web:pre-1.66-20261220T173512Z`.

## Attente des réponses API · 1.65.3 (publiée le 20/12/2026)

Le message de création des mix reste visible avec un indicateur animé jusqu'à la réponse de l'API.
Le chargement des options, les analyses complémentaires et l'ouverture d'une playlist sont aussi signalés.
Parcours des mix acoustique et classique, de la playlist et du lecteur réussis, cinq tests des versions verts.
Sept fichiers publiés, santé HTTPS et 441 fichiers contrôlés. Le rendu réel dans Firefox reste à vérifier.
Sauvegarde ciblée `../pimedia-backups/pre-1.65.3-20261220T102921Z/` et image `pimedia-web:pre-1.65.3-20261220T102921Z`.

## Indication de chargement du lecteur · 1.65.2 (publiée le 20/12/2026)

Le lecteur signale le chargement du titre et l'attente du prochain flux d'un fondu par un cercle animé
et une indication de statut, retirés lorsque le flux est prêt ou en cas d'erreur. Le parcours du lecteur
et les cinq tests des versions passent. Six fichiers publiés, santé HTTPS et 441 fichiers contrôlés.
Le rendu et l'écoute dans Firefox restent à vérifier. Sauvegarde ciblée :
`../pimedia-backups/pre-1.65.2-20261220T102407Z/` et image `pimedia-web:pre-1.65.2-20261220T102407Z`.

## Priorité à la lecture et aux fondus · 1.65.1 (publiée le 20/12/2026)

Signalement dans Firefox sur un mix progressif : coupures, absence de fondu et passage manuel
au suivant qui ne démarre pas. La lecture a désormais priorité sur les analyses. Le fondu conserve
le flux sortant au volume normal jusqu'à ce que le suivant soit prêt. Un fondu court est proposé
en cas d'incompatibilité rythmique et le passage manuel peut revenir au chargement direct après
1,5 seconde. Aucune migration. 39 tests Python ciblés et parcours du lecteur, du mix, de l'analyse
et de l'accueil réussis. Publication de 14 fichiers, 441 fichiers contrôlés dans l'image, santé
et version HTTPS confirmées. L'écoute effective dans Firefox reste à valider.
Sauvegarde ciblée : `../pimedia-backups/pre-1.65.1-20261220T100857Z/`
et image `pimedia-web:pre-1.65.1-20261220T100857Z`.

## Mix évolutifs et analyse prioritaire · 1.65 (publiée le 20/12/2026)

Marsch de Spitzer possède une signature et aucune mesure V4 lors du diagnostic. La demande d'un
mix progressif déclenche désormais une analyse prioritaire de trois passages si nécessaire, avec
extraits PCM courts et calcul MusiCNN dans le navigateur. Les profils incomplets sont repris dans
la file commune sans perdre les passages validés. Au cours d'un mix trop court, les signatures en
réserve sont enrichies puis insérées à une position compatible avec la progression et les voisins,
sans déplacer le titre en cours ni le suivant. Aucun changement de schéma.
58 tests ciblés et les parcours du mix, de l'analyse et du lecteur réussissent. Publication de
18 fichiers, 441 fichiers de l'image contrôlés, santé et version HTTPS vérifiées. Sur Marsch, les
trois extraits réels de cinq secondes (0, 15 et 30 secondes) ont été extraits en 2,25 s ; leur calcul
MusiCNN reste déclenché par le prochain lancement du mix dans le navigateur.
Sauvegarde ciblée de retour à la 1.64 : `../pimedia-backups/pre-1.65-20261220T092144Z/`
et image `pimedia-web:pre-1.65-20261220T092144Z`.

## Préparation client des transitions · 1.64 (publiée le 20/12/2026)

Le lecteur prépare deux paires successivement via un worker Web. Le serveur fournit les extraits
PCM autorisés (12 secondes, puis 30 ou 60 si nécessaire) et les positions de passages déjà analysés.
Le navigateur estime pulsation, phase, points d'entrée et durée de fondu. Un titre incompatible
peut être écarté si le suivant fournit une transition mesurée et une signature compatible ; le
retrait est annulable. Aucun changement de schéma ni recalcul MusiCNN requis.
Validation ciblée : 44 tests Python et parcours du lecteur, du mix et de l'analyse réussis.
Publication de 12 fichiers, 440 fichiers de l'image contrôlés, santé HTTPS et worker accessibles.
Le diagnostic sur deux titres détaillés réels a obtenu deux extraits de 12 secondes et huit repères
en 1,63 s. La qualité musicale du calage dans le navigateur reste à vérifier par écoute.
Sauvegarde ciblée de retour à la 1.63 : `../pimedia-backups/pre-1.64-20261220T090026Z/`
et image `pimedia-web:pre-1.64-20261220T090026Z`.

## Priorité acoustique et contribution · 1.63 (publiée le 20/12/2026)

Les profils progressifs ne filtrent plus par genre ID3 et utilisent les familles estimées par MusiCNN,
avec des seuils de continuité plus exigeants. Même ambiance utilise les signatures existantes, même
sans genre. La durée réelle est bornée et un échec de génération reste visible dans la fenêtre de choix.
L'accueil affiche en tête la consigne de contribution en silence, la couverture et les cinq comptes
ayant terminé le plus d'analyses approfondies attribuées. Aucun changement de schéma.
Validation ciblée : 60 tests unitaires et les parcours du mix, du lecteur et de l'accueil réussis.
Livraison de 13 fichiers, image de 437 fichiers vérifiée, santé et version HTTPS confirmées.
Sauvegarde ciblée de la version précédente : `../pimedia-backups/pre-1.63-20261220T084033Z/`
et image `pimedia-web:pre-1.63-20261220T084033Z`.

## Amélioration des mix · 1.62 (publiée le 20/12/2026)

Diversité des artistes, présélection détaillée, recherche de plusieurs chemins et maintien
de l'ambiance pendant la progression. Indice composite d'intensité et objectif de durée de 75 à
120 minutes. Fondus dans les trois
profils, entrée différée possible et affinage rythmique à partir de deux courts extraits locaux.
Le contrôle de production précédent a montré 23 293 signatures, avec 3 918 profils détaillés ;
le parcours SQLite optimisé a lu 23 322 profils en 826 ms lors du diagnostic. L'écoute réelle
reste le critère de calibration des nouveaux coefficients.
Le paquet destiné au serveur conserve le schéma 40 et les scripts de migration présents en
production. Les tests cibles des mix et du lecteur réussissent ; les deux écarts constatés lors
du test unitaire global de ce paquet concernent la compatibilité des deux variantes de l'ancienne
migration 34 des votes et son empreinte de schéma. Les scripts concernés correspondent aux fichiers
de la 1.61 déjà en production.
Le dépôt local passe les 1 446 tests unitaires avec sa migration de compatibilité et le paquet
de livraison passe tous les parcours navigateur. La 1.62 a été publiée avec 22 fichiers ciblés.
La version HTTPS, les 436 fichiers de l'image, FFmpeg et la santé du conteneur sont vérifiés.
Schéma 40 et clés étrangères intègres. Sauvegarde SQLite et image précédente conservées dans
`../pimedia-backups/pre-1.62-20261220T081725Z/` et `pimedia-web:pre-1.62-20261220T081725Z`.
Diagnostic en lecture seule après publication : 23 384 signatures utilisables, 4 009 analyses
détaillées. Depuis un titre détaillé de HVOB, la sélection progressive d'intensité a produit
106 minutes (22 titres supplémentaires par des artistes distincts, gain d'indice 0,224) et
celle de tempo 76 minutes. Depuis l'exemple techno, la montée d'intensité atteint 86 minutes.
L'estimation de pulsation du titre techno de référence est insuffisante pour le mode de tempo.
Les plans initiaux sur ces exemples proposent surtout des fondus simples ; le calage à partir de
la lecture reste à éprouver sur les morceaux réels. Le diagnostic mesure le sélecteur acoustique
avant la résolution des titres auprès de Subsonic et avant la lecture.

## Premiers profils de mix mathématiques · 1.60 (publiée le 20/12/2026)

Découverte transgenre progressive, montée en puissance et tempo/énergie progressifs à partir
des signatures et passages V4 existants. Fonctions mathématiques et surcharges de paramètres
par famille côté serveur, accès depuis Mix et depuis la fenêtre ouverte sur un titre. Le lecteur
prépare un second flux pour les fondus du profil de tempo. Le calage rythmique est une estimation
locale, avec fondu simple en cas de mesures insuffisantes. Schéma 40 conservé.
Les coefficients initiaux restent à calibrer par écoute sur la collection réelle.
L'accueil affiche la couverture réelle, avec 19 375 premières signatures seules et 3 918 analyses
détaillées au contrôle après publication. Livraison ciblée vérifiée en HTTPS et schéma 40 conservé.
La 1.61 rétablit l'introduction d'origine du message d'accueil, tout en présentant séparément les profils.
Version publique et conteneur sain vérifiés.
Voir [Mix et radios](features/mix-et-radios.md) et [Analyse acoustique](features/analyse-acoustique.md).

## Compatibilité des votes · schéma 35

La migration 34 du dépôt est conservée. La migration 35 accepte aussi la variante du schéma
déployée avant la recherche paginée, en complétant les colonnes manquantes. Les tests conservent
les albums, les bulletins et leurs classements dans les deux cas.

## Diagnostic YouTube sur iPhone (16/12/2026)

Un premier titre fonctionne selon l’utilisateur après la 1.48.1, puis 20 vidéos distinctes renvoient `150`
sur Firefox iPhone (iOS 18.7). Les 20 fiches relues par le fournisseur existant sont publiques, intégrables
et acceptées par le filtre régional FR. Le site avait compté deux démarrages pour `yAPizvVugU0`.
Ces données ne suffisent pas à identifier la cause du refus dans le lecteur.

Comparaison locale avec les quatre fichiers du lecteur de la 1.47, extraits de la sauvegarde de production
et vérifiés par SHA-256 : `yAPizvVugU0` et `LOZuxwVk7TU` échouent avec `150`, image visible comme masquée.
La vidéo témoin officielle `M7lc1UVf-VE` démarre dans les deux variantes et dépasse trois secondes.
Test Chrome Mac sans interface, profils isolés et sortie sonore coupée : ce résultat ne reproduit pas
exactement Firefox iPhone. Aucun nouveau code applicatif ni retour arrière en production pour ce diagnostic.

## Colonne YouTube libérée · 1.48.1 publiée (15/12/2026)

La 1.48 masquait la fenêtre YouTube, mais les règles de grille ouvraient encore la colonne de droite
sur `data-video="on"`, même salon et paroles fermés. Les deux dispositions CSS excluent désormais
YouTube masqué de ce déclenchement. Salon ou paroles ouverts et lecteur SoundCloud visible gardent
leur place. Aucun changement de JS ni de lecture. Test de régression vu en échec puis vert sur le calcul
des styles, avec les menus fixe, au survol et masqué. Les cinq tests des versions et les parcours ordinateur
et mobile passent sur l’instantané livré. Image `3c2e8831d350` saine, 404 fichiers exécutés et 110 ressources
HTTPS conformes ; version publique 1.48.1. Aucun traceback au contrôle initial. Voir [Déploiement](DEPLOIEMENT.md).

## Image YouTube masquée · 1.48 publiée (15/12/2026)

Deux déclarations CSS dans `web-pc/static/css/player.css` masquent la fenêtre YouTube et ramènent à zéro
sa hauteur réservée au-dessus des paroles et du salon, sur ordinateur et mobile. La priorité couvre aussi
le mode paroles agrandi et les éléments créés après le chargement. Le masquage ne nécessite aucun JS.
Un diagnostic séparé transmet les erreurs du lecteur YouTube, les échecs de chargement de son API et les
blocages de lecture automatique à `POST /api/ext/error` : une ligne `youtube_playback_error` dans les logs
du serveur, avec vidéo, code, compte et User-Agent borné. Le contrôleur transporte la demande ; le service
valide et journalise, sans écriture en base. Une seule remontée par code et tentative, sans attendre la réponse
ni modifier le traitement de la lecture. Lecture réelle sur téléphone à confirmer avec l’utilisateur.
Validation : 22 tests Python ciblés, parcours de file d’attente (dont cinq contrôles du diagnostic) et parcours
général jsdom verts. Un contrôle de cache des vidéos déjà connues a échoué au premier passage du parcours
général ; non reproduit lors des comparaisons suivantes, avec le diagnostic désactivé puis actif.
Livraison de six fichiers sur la 1.47 : image `059b08cbadce` saine, 404 fichiers exécutés conformes,
version HTTPS 1.48 et 110 ressources publiques vérifiées. Les 28 tests Python de livraison et les parcours
lecteur, file et site passent sur l’instantané exact. Aucun traceback ni événement YouTube au contrôle initial.
Logs Docker accessibles avec rotation active ; sauvegarde et retour dans [Déploiement](DEPLOIEMENT.md).

## Karaoké estimé · 1.47 publiée (14/12/2026)

Pour Psycho Killer (Talking Heads: 77, 259 s), LRCLIB fournit des temps par ligne.
Avec cette réponse et une horloge simulée, la 1.46 ne colore aucun mot. La 1.47, option activée, estime
230 temps de début de mot. Deux mots se colorent successivement et un retour en arrière rétablit la couleur
du premier seul. Les 40 tests Python ciblés et les 14 tests jsdom passent sur la livraison préparée.
L’alignement avec le chant reste à vérifier. HTTPS confirme la 1.47 et les ressources de l’image `a63bbfd1ecef`.
Voir [Paroles](features/paroles.md) et [Déploiement](DEPLOIEMENT.md).

## Better Lyrics expérimental · 1.46 publiée (13/12/2026)

Option locale désactivée par défaut, réservée au site. LRCLIB reste prioritaire pour les mots horodatés.
Conversion TTML vérifiée sur Bohemian Rhapsody, We Will Rock You et Road to Nowhere. Psycho Killer reste
à la ligne pour l’édition testée. Voir [Paroles](features/paroles.md).

## Paroles colorées mot par mot · 1.45 publiée (13/12/2026)

Le site exploite les temps de début de chaque mot fournis par Lyricsfile sur LRCLIB. Le lecteur colore les mots
à leur passage dans le panneau latéral ou agrandi, en suivant aussi la pause et les sauts de lecture. Les débuts
et fins de ligne fournis permettent de suivre les voix simultanées et de respecter les silences indiqués.
Le LRC conserve le surlignage à la ligne à partir de son horodatage. Les tests ciblés Python, le panneau jsdom
et le parcours général du site passent avec les sources simulées. Voir [Paroles et anecdotes](features/paroles.md).
Publication vérifiée : image `d66f1864bebc`, conteneur sain, 403 fichiers exécutés et 110 ressources HTTPS
conformes à la 1.45. Les 34 contrôles Python ciblés et les dix tests du panneau passent ; la coloration réelle
d’un enregistrement n’a pas été vérifiée. Sauvegarde et retour dans [Déploiement](DEPLOIEMENT.md).

## Paroles agrandies pour le karaoké · 1.44 publiée (11/12/2026)
Maquette validée puis intégrée au panneau existant : expansion vers la gauche sur la fenêtre, paroles agrandies,
anecdotes et navigation masquées, lecteur accessible. « Réduire » ou Échap restaure le panneau sans rechargement
des paroles ni de la page. La vidéo officielle conserve son iframe. Aucun changement de service, de base ou d’édition Pi.
Tests jsdom dédiés écrits et vus en échec avant le code : sept cas verts, avec le parcours général du site,
les parcours mobile et bureau, le lecteur et 19 tests Python ciblés. Contrôle visuel sur le faux Subsonic à
1 280 et 390 px ; pas d’audio réel ni de contrôle tactile physique.
Publication ciblée demandée par l’utilisateur : six fichiers, image `2aa2f6aace86`, conteneur sain,
402 fichiers exécutés et 110 ressources HTTPS conformes. Sauvegarde et retour dans [Déploiement](DEPLOIEMENT.md).
Suite complète non relancée pour cette présentation ; aucune PR créée.
Voir [Paroles et anecdotes](features/paroles.md).

## Artistes similaires sur les fiches · 1.43 publiée (11/12/2026)
Bloc partagé sous les boutons des fiches artiste et album, avec deux lignes de pastilles et « Afficher plus ».
L'album utilise l'identité ID3 de l'artiste crédité pour interroger la même route et le même cache que la fiche
artiste. Voir [Artistes proches](features/artistes-similaires.md).
Version HTTPS et contrôles sur Depeche Mode et Violator consignés dans [Déploiement](DEPLOIEMENT.md).

## Radios et mix d’artistes · 1.42.1 (10/12/2026)
Les quatre niveaux suivent les relations conservées. Les correspondances de l'index local sont recherchées en
premier et la résolution s'arrête dès que la sélection est suffisante. La playlist créée apparaît immédiatement.
Sur la bibliothèque réelle, l'image candidate a préparé 100 titres pour la radio Depeche Mode en 4,08 s. Le mix
CCCP est passé de 17,9 à 3,2 s, avec cinq titres du groupe après application du filtre de genre. AMXXR & Pete Rock
a reçu deux réponses vides, gardées en cache. Tests ciblés Python et jsdom passés.

## Artistes proches · 1.42 publiée (10/12/2026)
Conservation de l'archive brute Subsonic et import relançable des artistes similaires, sans expiration.
Deezer et MusicBrainz complètent une union durable partagée par fiche artiste, accueil, mix et radar.
`ArtistRelationsCache` porte les clés, l'union et la réciprocité. Les états des fournisseurs restent propres à
chaque artiste : une relation inverse ne marque pas le voisin comme complété. Les anciens caches sont enrichis
à leur prochaine utilisation, même lorsqu'ils contiennent déjà une longue liste Last.fm.
La copie réelle contient 5 234 noms d'artistes et 544 898 relations ; l'import de contrôle a réussi.
Negazione absent de ce cache : ses proches doivent être construits, sans lire les suggestions de Null.
Scrobbling Subsonic conservé ; le marqueur d'import désactive les consultations Last.fm payantes du site.
Voir [Artistes proches](features/artistes-similaires.md) et les commandes dans `docs/DEPLOIEMENT.md`.
Production saine, image `84c14bf2eede`, 401 fichiers exécutés conformes ; archive brute de 97 Mo gardée dans
le volume de l’application. Import de 5 234 artistes et 544 898 relations terminé. Contrôles ciblés et parcours
jsdom complets verts. À la demande de l’utilisateur, aucune nouvelle suite complète après l’échec indépendant
du test de rafraîchissement des statistiques (signature de fichier), hors du périmètre de cette livraison.

## Lecture de tous les albums du vote · 1.41 publiée (04/12/2026)
Un titre par album disponible, sans plafond ; ordre des sources choisi par l'utilisateur : Deezer, compteurs
Subsonic, hasard. La classe Deezer partagée est réutilisée et passe par le socle cache/cadence/reprise existant.
Cache persistant d'une semaine, partagé entre comptes, recherche négative comprise ; aucune requête Deezer
par morceau ni au chargement de page. Recherche puis album, pagination pour les longs albums.
La même instance sert aux imports de playlists (qui continuent à relire leur contenu actuel).
Sélection côté service, route par album protégée, progression côté page. Tests ciblés seulement, dont 75 albums,
replis, cache sept jours, redémarrage et demandes simultanées. Plus aucune modification Last.fm nécessaire.
Pas de migration, de nouvelle table ni de nouvelle configuration externe. Voir [Votes annuels](features/votes-annuels.md).
Production saine et HTTPS vérifié : 450 sources, 392 fichiers exécutés, 111 ressources publiques conformes.
Vérification réelle des 188 albums 2026 : 188 représentés, 160 sélections Deezer, 18 Subsonic, 10 au hasard,
aucune erreur. 257 appels Deezer mesurés, aucun par titre ; second passage avec une nouvelle instance : zéro appel.
Crystalpunk choisit Longer. Les métadonnées sont désormais en cache ; le vote contient 184 candidats.
Point de retour et contrôles dans `docs/DEPLOIEMENT.md`.

## Commandes du classement 1.40.2 publiées (04/12/2026)
Lecture et ajout à la file compacts, ronds et alignés, sans grandes barres dans le classement.
Rendu bureau/mobile et tests ciblés vérifiés ; conteneur sain, code et ressources HTTPS conformes.
Détails et point de retour dans `docs/DEPLOIEMENT.md`.


## Ajustements 1.40.1 publiés (04/12/2026)
Alternance des artistes dans les mixes de l’accueil via le tri commun des mixes ; l’ordre du serveur est conservé
par le lecteur. Trait pour réduire les sections, flèche actuelle pour les réafficher. Tests ciblés uniquement.
HTTPS, image, ressources publiques et calcul réel de 30 titres alternés vérifiés ; schéma 35 intègre.
Voir `docs/DEPLOIEMENT.md` pour les sauvegardes, les images de retour et les preuves de publication.


## Mixes de l’accueil · 1.40 publiée (04/12/2026)
Les boutons aléatoires utilisent le réservoir complet de chaque rangée, sans modifier les albums affichés.
Collecte paginée dans `home-album-source.js`, puis mix de 30 titres uniques préparé par `HomeAlbumMix`
(`POST /api/home/mix`). Les petits réservoirs proposent tous leurs titres disponibles. Tests ciblés uniquement.
Voir [Accueil personnel](features/accueil-personnel.md).


## Lecture des votes et accueil repliable · 1.40 publiée (04/12/2026)
Boutons de lecture des albums dans toutes les campagnes, tirage aléatoire dans tout le réservoir paginé,
et « Tout lire » pour les titres populaires d’un artiste (1.40). Sections d’accueil repliables avec mémorisation
locale par compte (1.40), sans base de données. Le correctif 1.40 conserve le repli lors du regroupement
des pistes d’un album, sépare les commandes du top de son libellé et donne priorité à la dernière demande de lecture. Voir les fiches votes-annuels et accueil-personnel.

## Vote annuel des meilleurs albums · 1.38 (30/11/2026, branche feat/votes-annuels, non déployé)

Un administrateur crée la campagne de l'année depuis le site (titre, taille du top 3/5/10, dates, visibilité des
résultats, albums en lice). Chaque compte classe son top, le modifie jusqu'à la clôture ; classement par points avec
détail des votes, éditions passées lisibles (titre, artiste, pochette copiés) ; rangée d'invitation sur l'accueil
ordinateur. Migration web 34 (quatre tables). Voir [Vote annuel](features/votes-annuels.md).
La migration 34 prépare le vote 2026 : un brouillon « Meilleurs albums 2026 » (top 5, résultats à la clôture, du 1er au
31 décembre 2026, dates modifiables), sans album, invisible hors administrateurs. Pour le lancer : Votes > Administrer
> « Meilleurs albums 2026 », ajouter au moins 5 albums, puis Ouvrir.
Tests : tests Python dédiés (stockage, règles, service, HTTP) et parcours jsdom `e2e_votes.js` et accueil.
Pas vérifié : aucun essai avec un vrai compte Subsonic ; rangée d'accueil et écrans d'administration vus seulement
avec le faux Subsonic et jsdom (pas de contrôle visuel) ; non déployé, ni PR. Limites connues listées dans la fiche
(pas de dates par défaut du formulaire, boutons d'état sans enregistrer les modifications, compteur de votants,
30 jours comptés depuis la date de clôture prévue).

## Publication 1.35 vérifiée (30/11/2026)

Production https://music2.foos.fr passée de 1.34 (déployée plus tôt par la session lecteur, sans sauvegarde
préalable) à 1.35 depuis une copie propre de main `f1f3324` (PR 21, 22, 24), par `deploy/pc/push.sh`.
Sauvegarde avant publication : `../pimedia-backups/pre-1.35-20261130T163334Z/` (webapp.db par l'API de sauvegarde
SQLite, intégrité ok, clés étrangères valides, schéma 33 ; code-config.tgz), image `pimedia-web:pre-1.35-20261130T163334Z`.
Rotation : quatre instantanés gardés, `manual-webapp-20261128T214645475668Z` retiré. Après publication : conteneur
sain, aucune erreur au démarrage, `/api/versions` en 1.35, `/api/home/compilations` servie (401 sans session),
`desktop-home.js` servi avec la rangée, schéma 33 intègre, dossier « Compilations » présent dans la liste des
artistes. Aucune migration. Pas vérifié avec un compte connecté (rangée et tri affichés).
Suites : 1 159 tests Python verts ; parcours jsdom verts sur un passage complet, échecs intermittents ailleurs
(YouTube connu, Bibliothèque, haute fidélité) qui passent seuls, sans lien avec ces changements.

## Redécouvrir dans les grands styles · 1.35 (30/11/2026, publiée)

Les rangées « Du … pour vous » placent d’abord les albums jamais écoutés dans le sub (compteur Subsonic du serveur),
puis les moins écoutés. Rangées autour d’un album inchangées. Aucune migration ni requête en plus. Voir
[Accueil personnel](features/accueil-personnel.md).

## Compilations au hasard sur l’accueil · 1.33, vingt albums en 1.35 (30/11/2026, publiée)

Rangée « Compilations au hasard » en fin d’accueil ordinateur, avec ↻ qui ne remplace que ses cartes. Deux tiers du
tirage dans les grandes familles du compte (mêmes signaux que les sélections), le reste au hasard. Réglage
`COMPILATIONS_FOLDER`. Aucune migration. Voir [Accueil personnel](features/accueil-personnel.md).

## Sources RSS publiées réintégrées au dépôt (30/11/2026)

Le correctif RSS 1.31.1, déjà conservé dans la production 1.32, rejoint le dépôt avec ses tests et ses notes.
Les 355 fichiers applicatifs correspondent à l’instantané livré ; aucune nouvelle publication ou migration.
L’entrée 1.31.1 déjà présente dans le journal est conservée. Les régressions sont reproduites sur main avant
intégration : priorité de publication, réparation des dates et ajout d’un flux dans « Tout ».
Validation : 45 tests Python ciblés et le parcours RSS passent, puis la suite complète Docker est verte :
1 145 tests Python et 28 parcours jsdom. Le jeu de données HTTP des sorties, devenu invalide au changement
de semaine, a été corrigé séparément par la PR 19 (1 140 tests Python et 28 parcours jsdom verts).
La PR 18 conserve les 17 aperçus locaux de `work/` en les excluant du versionnement.

## Sélections renouvelables et paginées · 1.32 publiée et vérifiée (29/11/2026)

Les quatre rangées personnelles poursuivent leurs candidats au défilement, avec une pagination commune aux
proches Last.fm, au genre exact et aux familles de styles. Une génération quotidienne renouvelle les albums ;
« Autre sélection » renouvelle la seule rangée de style choisie. Les exclusions calculées côté serveur et les
requêtes sérialisées conservent un artiste par rangée et aucun album répété entre les sélections. Cartes et
défilements restent en place. Aucun catalogue ni session de navigation en base ; aucune migration.

Tests unitaires et parcours jsdom écrits et vus en échec avant le code. Suite complète Docker verte :
1 140 tests Python et 28 parcours jsdom. PR 16 fusionnée (`2f2892b`). Publication autorisée le 29/11/2026 ;
47 tests ciblés passent aussi sur la livraison exacte composée avec le correctif RSS 1.31.1 déjà publié.
Les 353 fichiers de la production précédente ont été vérifiés avant bascule. Livraison ciblée de onze fichiers
applicatifs, avec conservation des corrections RSS et des quatre fichiers de configuration.

Production vérifiée : HTTPS 1.32, conteneur sain, image `9db7a2d97142`, 355 fichiers exécutés et 91 scripts/styles
publics conformes à l’instantané livré. Schéma 33 intègre, clés étrangères valides. Sauvegarde cohérente du code,
de la configuration et de SQLite : `../pimedia-backups/pre-1.32-20261129T072438Z/`, image de retour arrière
`pimedia-web:pre-1.32-20261129T072438Z`. Rotation appliquée : quatre sauvegardes conservées.

Contrôles réels en lecture seule : après trois lots, les grands styles du compte témoin atteignent 32/32 albums,
ceux du compte avec historique 33/36, avec une suite disponible dans chaque cas. « Autre sélection » donne
respectivement sept et onze nouveaux albums, sans doublons. La sélection autour d’Ulcerate conserve onze artistes
puis s’épuise ; les autres rangées poursuivent leurs candidats. Aucun état musical réel modifié par les contrôles.
Détails : `docs/features/accueil-personnel.md`.


## Tri chronologique des webzines 1.31.1 publié et vérifié (29/11/2026)

Retour utilisateur : les articles des nouveaux flux apparaissent en bloc au-dessus des anciens.
Le SQL trie déjà toutes les sources ensemble ; la lecture XML choisissait cependant la première balise
de date rencontrée, même une modification placée avant la publication. La priorité de publication est
désormais explicite et les relectures corrigent les dates des articles connus sans recréer les lignes.
Les nouveaux articles sans date sont placés en dernier au lieu de recevoir la date d'import.
L'ajout garde le fil « Tout », actualise les sources et les pages chargées sur place et conserve le formulaire.
Tests Python et jsdom écrits et vus en échec avant le code. Aucune migration ni nouveau fournisseur.
Validation : 34 tests ciblés RSS/images/versions et neuf contrôles d'architecture passent ; parcours
jsdom des cartes presse et parcours complet de la page web verts. Avant publication : 1 133 tests Python
exécutés dans Docker, dont 1 132 passent au premier lancement ; le seul échec concerne `compose.yaml`
absent du conteneur de test. Le montage du fichier en lecture seule corrige cet environnement et le test
concerné repasse isolément. Les 28 parcours jsdom passent. Cette publication initiale avait précédé la PR.
Publication limitée aux cinq fichiers applicatifs RSS depuis un instantané isolé ; les 353 fichiers de la 1.31
ont été contrôlés avant bascule. HTTPS 1.31.1, 91 scripts/styles et les 353 fichiers du conteneur conformes ;
conteneur sain, configuration inchangée, schéma 33 intègre et clés étrangères valides. La première page contient
40 articles issus de quatre sources. Image `4344ac37129a`, sauvegarde et image de retour arrière
`pre-1.31.1-20261128T233441Z` ; rotation appliquée, quatre sauvegardes conservées.
Les articles sortis de leur flux ne peuvent pas être redatés automatiquement.
Voir `docs/features/actualite.md`.

## Portraits persistants 1.31 publiés et vérifiés (28/11/2026)

Retour utilisateur : retrouver les portraits à chaque visite des favoris est trop lent ; aucune expiration
programmée souhaitée. Le navigateur conserve les adresses par compte et identifiant d’artiste, sans limite
de temps, avec réutilisation sur les favoris et les fiches. Stockage local existant réutilisé, recherches
simultanées réunies, invalidation après changement Discogs ou erreur d’image. Les réponses anciennes ne
remplacent pas les actualisations et ne sont pas mémorisées après changement de compte. Les fichiers images
restent gérés par le cache HTTP du navigateur, sans copie binaire permanente.
Tests du cache et parcours Favoris écrits et vus en échec avant le code. Aucun fournisseur ni schéma ajouté.
Validation ciblée : 51 tests Python et trois parcours jsdom passent. Suite complète Docker verte avant PR :
1 120 tests Python et 28 parcours jsdom, dont le remplacement du portrait après changement Discogs.
Création de PR autorisée le 28/11/2026. Aucun favori, fichier musical ni historique réel modifié.
PR 14 fusionnée (`3ac291a`) et PR 15 pour les logs (`35e066a`). Publication limitée aux six fichiers
applicatifs et au fichier Compose : image `5e428f2f92b1`, conteneur sain, version HTTPS 1.31,
353 fichiers exécutés et 91 scripts/styles publics conformes à l’instantané testé. Configuration préservée,
schéma 33 intègre et clés étrangères valides. Sauvegarde vérifiée du code/configuration et de SQLite :
`../pimedia-backups/pre-1.31-20261128T222130Z/`, image de retour arrière
`pimedia-web:pre-1.31-20261128T222130Z`. Aucun favori ni fichier musical réel modifié par les contrôles.

## Sauvegardes limitées à quatre et nettoyage Docker (28/11/2026)

Décision utilisateur : quatre sauvegardes maximum, sans historique hebdomadaire supplémentaire.
Le dossier central conserve la copie fraîche compressée et les sauvegardes avant 1.30, 1.29, 1.28.1.
Ces quatre copies ont passé les contrôles d'intégrité et de clés étrangères ; 45 dossiers anciens supprimés.
Rotation dans `deploy/pc/prune_backups.py`, appelée par `push.sh` après reconstruction réussie et par une
tâche horaire installée en production à la minute 17. Lancer aussi la rotation après toute sauvegarde manuelle.
Sept tests ciblés écrits et vus en échec avant le code, puis verts ; syntaxe du script de déploiement vérifiée.
Aucun changement applicatif. Les anciens chemins cités plus bas sont historiques et peuvent avoir été purgés.

Les sept volumes Koel et Roon non rattachés ont été supprimés sur demande explicite. Immich est conservé,
y compris ses conteneurs serveur et apprentissage déjà arrêtés depuis quatre semaines.
Après confirmation ciblée de l'utilisateur, les 75 images sans conteneur associé ont été supprimées,
en conservant les neuf images des conteneurs existants et les trois images de retour arrière.
Les sept anciennes copies SQLite dispersées et le doublon de la copie compressée centralisée ont été retirés ;
le cache de construction ancien a été purgé. Les autres volumes non rattachés, non identifiés, sont conservés.
Bilan depuis l'inventaire initial : environ 8,1 Go récupérés ; 16,3 Gio libres sur /home, utilisé à 52 %.
Le dossier central contient quatre sauvegardes (160 Mio), le volume du site 53 Mio ; santé du site vérifiée.
Le premier nettoyage groupé avait été refusé par le contrôle automatique ; le périmètre a ensuite été confirmé.
Ne pas utiliser de purge globale des volumes, qui contiennent aussi les données d'autres services.
Détails : `docs/DEPLOIEMENT.md` et `docs/features/exploitation.md`.

## Suggestions 1.30 publiée et vérifiée (28/11/2026)

Quatre rangées, avec les cartes et le défilement existants : deux points de départ issus de familles musicales
différentes, puis deux grands styles personnels. Les artistes proches passent par la lecture Last.fm/Subsonic
déjà utilisée par la bibliothèque ; les albums du genre exact complètent les résultats. Les familles réunissent
les sous-genres et alternent leurs albums, sans nouveau catalogue local ni nouveau fournisseur.
Les écoutes confirmées des 90 derniers jours priment, puis les favoris réunis par le service existant et les envois
attribués au compte. La file en cours reste un point de départ de repli, avec un titre qui ne prétend pas à une
écoute confirmée. Échantillons bornés et lectures paginées ; les parcours d’historique ne recalculent pas les rangées.
Un artiste par rangée, aucun album répété entre les quatre sélections, aucun remplissage hors des goûts connus.

Diagnostic autorisé en lecture seule : le compte témoin n’a aucune écoute du site, mais dispose de 66 titres favoris
et de quatre albums attribués à ses envois, principalement hip-hop avec d’autres familles dans les favoris.
Après autorisation explicite du transfert et de l’exécution temporaires, le calcul candidat a été vérifié sur
ce compte dans un processus isolé : SQLite ouvert avec `mode=ro` et `query_only`, appels Subsonic limités à une
liste de lectures. Quatre rangées de douze albums sont produites en 2,51 s : écoute en cours hip-hop, favori soul,
grand style hip-hop et grand style soul/funk/R&B. Les identifiants et les clés normalisées des albums sont uniques
entre les rangées, les artistes sont uniques dans chaque rangée. Aucun favori, écoute, envoi ou fichier applicatif
de production modifié ; code temporaire supprimé à la fin du processus. La demande initialement refusée par le
contrôle automatique a été réautorisée après cette confirmation utilisateur.
Le cas Ulcerate a aussi été vérifié sur les données réelles, sans écriture : onze artistes proposés par le
nouveau calcul (dont Portal, Blood Incantation, Replicant et Gorod), contre deux albums dans la version 1.29.
Tests de la fonctionnalité et parcours jsdom écrits et vus en échec avant le code. **86 tests Python ciblés et quatre
parcours jsdom passent**, dont la vraie page avec quatre rangées de douze artistes, sans album répété, l’isolation
des comptes, les envois seuls et les réponses tardives. Aucune migration modifiée. L’attente du test de migration
de l’historique vise la dernière version disponible au lieu de rester fixée à 32.
La PR et la publication sont autorisées le 28/11/2026, relecture détaillée différée par l’utilisateur.
**Suite complète Docker verte avant la PR : 1 120 tests Python et 27 parcours jsdom.** Le premier passage avait
révélé deux montages de tests à corriger : chargement du composant Playlists et attente de la sauvegarde du thème.
Ces corrections sont limitées aux tests ; le second passage complet réussit. Sauvegarde code/configuration/SQLite
intègre et image de retour arrière conservées. PR 12 fusionnée (`f1b2d07`), commit applicatif `986a9e0`,
image publiée `ffc73b3cc99f`. Publication limitée aux quinze fichiers applicatifs modifiés ou ajoutés.
Production vérifiée : HTTPS 1.30, conteneur sain, schéma 33 intègre, clés étrangères valides, 352 fichiers
applicatifs et 90 scripts/styles publics conformes à l’instantané testé ; configuration inchangée.
Le service réellement publié produit quatre rangées pour les deux comptes contrôlés : 12/12/12/12 sans historique
(file/favoris/hip-hop/soul), et 11/12/12/12 avec Ulcerate, Rakel Traxx, metal et punk. Aucun album répété entre les
rangées, aucun artiste répété dans une rangée ; contrôles de données effectués en lecture seule.
Sauvegarde `../pimedia-backups/pre-1.30-20261128T194406Z/`, image de retour arrière
`pimedia-web:pre-1.30-20261128T194406Z`. Aucun favori, envoi ou historique réel modifié par les vérifications.
Détails : `docs/features/accueil-personnel.md`.

## Rotation des journaux du site activée et vérifiée (28/11/2026)

Demande utilisateur : éviter la croissance sans limite des logs. Le service Docker `web` utilise le pilote
`local`, avec trois fichiers de 10 Mo et compression native. Rotation gérée par Docker, lecture conservée
avec `docker compose logs web`. Les journaux Apache/nginx de l’hôte et ceux du Pi ne sont pas concernés.
Le test de configuration a été écrit et vu en échec avant le code. L’image de tests embarque le fichier
Compose pour vérifier la configuration réellement livrée. Suite Docker complète verte avant PR :
1 121 tests Python et 27 parcours jsdom. Un premier passage avait échoué sur l’attente fixe du préchargement
audio ; le parcours isolé puis le second passage complet passent, sans changement du lecteur.
Après intégration de main, 23 tests sauvegardes/logs/versions/architecture passent aussi dans Docker.
Activation lors de la recréation du conteneur au déploiement. Aucun changement applicatif ou de schéma.
Fiche : `docs/features/journaux.md`. Création de PR autorisée le 28/11/2026.
PR 15 fusionnée et configuration activée à la publication 1.31 : inspection du conteneur en production
conforme au Compose testé (`local`, `max-size=10m`, `max-file=3`). La rotation physique des fichiers
n’a pas été forcée par un remplissage artificiel des journaux.

## Interface 1.29 publiée et vérifiée (28/11/2026)

Rendus validés avec de vrais flux RSS puis une liste de playlists fictive : cartes avec image, source et date,
repli par journal ; marque `#220022` à la place du vert ; petite icône pour agrandir les playlists, défilement
aux bords pendant un dépôt, restauration après dépôt/annulation. Icônes du menu conservées. Sous-marin
décoratif entre ☰ et Musique, Help avec point d'interrogation, conformément au dernier retour utilisateur.
Migration 33 additive pour l'adresse d'image ; client de flux déplacé dans le socle commun, sans second transport,
images relayées par le serveur sans élargir la CSP. Conservation depuis une base 32 remplie couverte.
Les nouveaux tests Python et jsdom ont été écrits et vus en échec avant l'implémentation. Vérifications ciblées
uniquement : l'utilisateur a explicitement demandé de ne pas relancer la suite complète avant cette livraison.
Publication autorisée, commit applicatif `8caaa57`, PR 11 fusionnée (`cac2ebd`), image `2097187e6f1e`.
48 tests Python ciblés et les parcours jsdom presse, playlists, navigation, ordinateur/mobile et général passent ;
la borne du cache a aussi son test ciblé. Rendu intégré vérifié avec huit icônes de menu, sous-marin décoratif,
point d'interrogation Help, six images réelles chargées et trente playlists fictives sans erreur JavaScript.
Répétition distante avant publication sur la sauvegarde : 39 tables et 73 976 lignes conservées, clés étrangères valides.
Production : conteneur sain, schéma 33 intègre, 348 fichiers applicatifs et 90 scripts/styles HTTPS conformes à
l'instantané. 38 des 40 articles de la première page ont une image ; une image JPEG de 41 396 octets est relayée
par le vrai service. Aucun favori ni playlist du compte réel modifié. Sauvegarde code/configuration/SQLite
`../pimedia-backups/pre-1.29-20261128T143130Z/`, image de retour arrière `pimedia-web:pre-1.29-20261128T143130Z`.

## Favoris 1.28.1 publiée et vérifiée (28/11/2026)

Retour utilisateur après la 1.27.1 : albums difficiles à retrouver et souhait de portraits ronds pour les
artistes. Diagnostic en lecture seule du compte concerné : Subsonic renvoie 225 albums favoris par dossiers,
11 par tags et 794 titres ; la pagination commune était placée après les titres. Chaque catégorie reçoit
sa pagination indépendante, son compteur et son bouton local ; les portraits utilisent le service existant
avec chargement à l’approche de l’écran et initiales de repli. Aucun favori du compte réel modifié.
L’exemple a été identifié après précision : `Towards Rebirth` de Ripper, favori ID3 récent que la fusion
repoussait après les anciens favoris par dossiers. Les albums sont désormais triés par date d’ajout,
la plus récente en premier, avec date maximale et métadonnées des tags en cas de doublon.
Vérification en lecture seule sur les réponses réelles du compte avec le code candidat chargé en mémoire :
`Towards Rebirth` (Ripper) est le premier album de la première page ; 234 albums réunis, 70 artistes et
794 titres disponibles. Aucun favori réel modifié. 26 tests Python ciblés et le parcours jsdom Favoris
passent ; portraits, pagination indépendante et réponses tardives couverts. Aperçu de la vraie page avec
données et images d’illustration ; composant des portraits vérifié à 390 px sans débordement.
Validation visuelle et publication autorisées par l’utilisateur le 28/11/2026. La 1.28 est publiée :
commit applicatif `567f04a`, image `be152dc7a1dc`, HTTPS 1.28 et conteneur sain, schéma 32 intègre,
340 fichiers applicatifs et 88 ressources publiques conformes. Le code publié place Ripper en premier.
Sauvegarde `../pimedia-backups/pre-1.28-20261128T134153Z/`.

Retour utilisateur sur les photos : reprise du service commun déjà utilisé sur la fiche artiste, sans
second mécanisme. Exemple confirmé : Red Axes, URL Last.fm HTTPS `lastfm-img2.akamaized.net` rejetée
et inaccessible, même image disponible sur le CDN Fastly existant. Normalisation étroite des anciens
liens dans LastFm, réutilisée par ArtistPortraits, sans élargissement des origines CSP ni acceptation d’URL arbitraires.
La liste de favoris reçoit du serveur la limite de recherches parallèles pour qu’un portrait lent ne
bloque plus les autres. Aucun nouveau fournisseur, aucune migration, aucun favori réel modifié.
Publication vérifiée du correctif : commit applicatif `34fda4b`, image `ecfdfd122442`, HTTPS 1.28.1 et
conteneur sain, schéma 32 intègre, 340 fichiers applicatifs et 88 ressources publiques conformes.
Le service réel `ArtistPortraits.get` renvoie bien la photo Subsonic de Red Axes sur le CDN actuel.
36 tests fournisseurs/portraits et le parcours jsdom de parallélisme passent, avec contrôles de sécurité.
Sauvegarde `../pimedia-backups/pre-1.28.1-20261128T134901Z/`, image de retour arrière
`pimedia-web:pre-1.28.1-20261128T134901Z`. Aucun nouvel appel de recherche spécifique aux favoris.

## Publication 1.27.1 vérifiée (28/11/2026)

La livraison regroupée est publiée : accueil personnel, navigation, favoris, sorties et playlists.
Commit applicatif `8dface8`, PR 9. Nouvelle image `68ac4ed2e675`, conteneur sain, HTTPS 1.27,
340 fichiers applicatifs et 88 ressources publiques conformes à l’instantané. Migration 32 appliquée,
intégrité et clés étrangères valides. Répétition sur la sauvegarde réelle : 38 tables et 73 910 lignes
préexistantes conservées. Sauvegarde `../pimedia-backups/pre-1.27-20261128T131348Z/` ; image de retour
arrière `pimedia-web:pre-1.27-20261128t131348z`.

Les retours utilisateur immédiats sont corrigés en 1.27.1 : menu ouvert à l’arrivée et sans chevauchement
avec les anciens réglages ; suggestions sans doublons d’identifiant ni d’artiste/titre normalisés.
21 tests Python ciblés et parcours de navigation/accueil verts ; contrôle Chrome des 48 combinaisons
bureau et des trois préférences mobiles. Commit applicatif `3b14bf9`, image `a533827ea7d2`, HTTPS 1.27.1
et conteneur sain ; 340 fichiers applicatifs et 88 ressources publiques conformes, schéma 32 intègre.
Sauvegarde avant correctif : `../pimedia-backups/pre-1.27.1-20261128T132112Z/`, image précédente
`pimedia-web:pre-1.27.1-20261128T132112Z`. Aucune nouvelle migration ni nouvelle suite complète.

Les sections suivantes conservent les notes de préparation antérieures à cette publication.

## Livraison regroupée 1.27 · autorisée le 28/11/2026

L’utilisateur demande un commit, une PR et la publication de tous les travaux finalisés : accueil personnel
et navigation, favoris Subsonic, sorties simplifiées, galerie des playlists. La validation préalable du rendu
des sorties est accordée par cette demande. La revue a corrigé la perte de styles des titres favoris et
le retrait d’un favori dont le dossier ne se résout plus, avec tests de régression.

Le contrôle de production a retrouvé la 1.24.2, publiée mais absente de la branche : pochettes du radar,
fenêtre de trois mois et anciennes semaines à la demande réintégrées. Sa migration 31 est conservée à
l’identique ; l’historique personnel passe en migration 32. Test de conservation depuis une base 31 remplie,
pochettes et lignes enfants comprises. Sauvegarde cohérente code/configuration/SQLite et image de retour
arrière conservées dans `../pimedia-backups/pre-1.27-20261128T131348Z/`.

À la demande explicite de l’utilisateur, aucune nouvelle suite complète : vérifications ciblées des
correctifs et des intégrations, avec les résultats précédents des parcours et contrôles visuels. La suite
complète précédente avait identifié la perte de style des favoris, maintenant corrigée et revue.

## Galerie des playlists · 1.27 en préparation (28/11/2026)

Page dédiée `#/playlists`, mosaïques de quatre pochettes réutilisées dans le détail, lecture directe,
recherche normalisée, tri et pagination de douze cartes. Contrôleur HTTP et paquet de service/entités dédiés,
client Subsonic et playlists existants réutilisés. Compteurs/durées calculés sur le contenu mixte, aucune migration.
« Tout voir › » est placé sous le titre à gauche ; les petits raccourcis de création/import sont conservés
à côté du titre selon le retour utilisateur. Les ajouts actualisent seulement leur carte.
Tests Python et jsdom écrits et vus en échec avant implémentation ; 45 tests Python ciblés et cinq parcours
jsdom passent (galerie, navigation, pages complètes ordinateur/mobile et parcours général). Contrôle visuel
du menu étroit et des quatre pochettes dans le navigateur local. Pas de suite Compose complète ni de PR.
L’aperçu local utilise six playlists fictives ; aucun déploiement. Les travaux déjà présents
sur l’accueil, les favoris et les sorties sont conservés. Détails : [Playlists](features/playlists.md).

## Sorties simplifiées · 1.26 en préparation (28/11/2026)

Disposition issue de la maquette revue avec l’utilisateur : petites flèches pour la semaine, choix de date
et retour à aujourd’hui dans son menu ; filtres fermés à l’arrivée, une seule pastille après sélection.
Origine, style et « Autour d’un artiste » restent des choix exclusifs. Styles et artistes suivis sont cherchés
et paginés par le serveur (cinq suggestions, normalisation commune, noms originaux conservés), plutôt que
déroulés en centaines de boutons. Menu des options pour les suivis et l’actualisation ; volet en bas sur
téléphone tactile. Navigation et sélecteurs séparés du rendu des albums ; aucun changement de fournisseur,
de schéma ou des suivis enregistrés. Voir [Actualités](features/actualite.md).

Validation : 60 tests Python ciblés et les trois parcours jsdom des sorties passent, dont 500 artistes,
les recherches/paginations et les réponses tardives. Chrome contrôlé en clair et sombre à 1440, 800, 390
et 320 px, sans débordement horizontal ni erreur JavaScript. Captures de la page réelle avec bibliothèque
fictive, filtres ouverts/fermés et choix actif. Docker arrêté : suite locale Python de 1068 tests exécutée,
avec un échec hors de cette fonctionnalité (`test_song_styles`, genre perdu sur `/api/starred`, confirmé
isolément). La suite jsdom a signalé un échec initial de la galerie Playlists ; son parcours ciblé repasse
après les modifications concurrentes de cette fonctionnalité. Aucun changement apporté ici aux favoris.

Validation visuelle préalable accordée par la demande de livraison regroupée du 28/11/2026.

## Favoris Subsonic · correctif 1.25.1 en préparation (28/11/2026)

Les artistes étaient omis et seuls les favoris par tags étaient lus. `library/favorites.py` réunit désormais
`getStarred` et `getStarred2` avec résolution des identifiants et dédoublonnage, y compris les albums sur plusieurs
disques. Pagination des trois catégories, ajout local des pages suivantes, état et retrait des cœurs cohérents
entre dossiers et tags. Aucun changement de base. Les modifications déjà présentes de l'accueil 1.25 sont conservées.
Tests de régression Python et jsdom vus en échec avant correction ; 94 tests Python ciblés et quatre parcours
jsdom (Favoris, bibliothèque/raccourcis, actions des pistes et parcours général du site) passent. L'assertion des
neuf onglets Albums exclut maintenant le raccourci Compilations ajouté par le travail 1.25 déjà présent.
Le moteur Docker est arrêté : pas de suite Compose complète ; aucune PR créée. Aucun déploiement ni contrôle
du nombre de favoris du compte réel. Détail : [Bibliothèque](features/bibliotheque.md).

## Accueil personnel · 1.25 en préparation (28/11/2026)

Historique des écoutes du site par compte, conservé sans purge sur demande utilisateur. Migration 32 avec références
aux cibles existantes, requêtes idempotentes et lecture paginée. L’accueil ordinateur utilise cet historique, puis le
morceau courant de la file Subsonic, puis les favoris ; les derniers ajouts restent le repli commun. Suggestions par genre
du catalogue Subsonic, sans nouvelle intégration Last.fm. Les règles de seuil d’écoute sont fournies par le serveur.
Cadre ordinateur et rangées défilantes réalisés : menu gauche repliable, playlists sous les liens, Compilations dans
les filtres de Bibliothèque après Nouveaux, Webzines et Sorties séparés sans onglets dupliqués sur ordinateur.
Salon fermé à l’arrivée, Help accessible par le sous-marin jaune,
réglages/raccourcis/versions dans le compte. Les sorties de l’accueil réutilisent le radar existant.
Recommandations en première rangée si présentes, avec le nom des conseillers ; pochettes sans cadre, défilement
fluide au doigt/pavé tactile et titres des rangées cliquables. Lecture des pistes toujours visible avant leur numéro.
IBM Plex Mono sur tout le site, boutons pleins `#220022`, thème initial sombre pour tous et clair disponible dans
les préférences. La disposition mobile reste réservée aux écrans tactiles sans survol jusqu’à 1100 px ; une fenêtre
étroite à la souris conserve le bureau. Aucun déploiement effectué.
Détail et limites dans [Accueil personnel](features/accueil-personnel.md).

Validation locale sous Python 3.11 : 1046 tests Python et 19 parcours jsdom complets réussis avant les derniers
ajustements de présentation. Les ajustements suivants sont couverts par les vérifications ciblées et le navigateur
local ; pas de nouvelle suite complète à la demande utilisateur. Le moteur Docker est arrêté sur le poste ; la
commande Compose n’a pas pu démarrer les tests.

## Sorties de la semaine · 1.19.1

La page Actualités propose les annonces MusicBrainz du lundi au dimanche, les styles suivis par compte et le guide Help associé. La 1.19.1 remplace la pagination JSON du catalogue des styles par une requête texte et conserve les abonnements existants par nom, sans migration. Voir [Actualités](features/actualite.md).

**Menu du compte, 1.18 (27/11/2026, déployée et vérifiée)** : Mon compte, Notifications et Se déconnecter
regroupés dans un menu sous la photo. Pastille rouge sur la photo visible menu fermé, également sur
téléphone. Liens, notifications et action de déconnexion existants réutilisés ; fermeture extérieure,
Échap, navigation et coordination avec les volets mobiles. Aucun changement de schéma ou de données.
Validation : 58 contrôles mobiles, parcours Notifications/PC/mobile, cinq tests de versions et Chrome
à 1440/390/320 px et en paysage 667×375, clair/sombre. Détails : [Notifications](features/notifications.md).

Publication 1.18 vérifiée le 27/11/2026 sur https://music2.foos.fr : conteneur sain, version publique,
253 fichiers exécutés et 62 ressources HTTPS conformes à la livraison isolée de la 1.17. Menu et pastille
confirmés dans le HTML publié. Aucune migration : schéma 22, intégrité et clés étrangères valides,
notification n° 1 à Mnu conservée. Aucun message supplémentaire envoyé. Sauvegarde code/configuration/SQLite :
`../pimedia-backups/pre-1.18-20261127T005355Z/` ; image précédente `pimedia-web:pre-1.18-20261127t005355z`.

**Notifications privées et albums ZIP, 1.17 (27/11/2026, déployée et vérifiée)** : les administrateurs peuvent
envoyer un message à un membre depuis Notifications. Messages persistants, lecture explicite, pagination,
pastille privée et rattrapage SSE ; les réponses tardives sont écartées lors des changements de compte.
Migration 22 : table notifications indépendante de l’attribution des envois. Fichiers audio seuls et ZIP
sans artiste/album refusés avant toute publication. Le MP3 Baston 3000 de Mnu a été retiré sur demande ;
son historique reste intact. Correctifs précédemment préparés en 1.16.1 inclus dans cette 1.17 :
invalidation du cache d’attribution et poursuite du rangement après erreur. Aucun auteur de modification
d’album n’est enregistré. Validation : 154 tests Python, parcours Notifications/PC/mobile et Chrome
à 1440/390/320 px en clair/sombre. Migration répétée sur la sauvegarde de production : valeurs des
26 tables existantes conservées, intégrité et clés étrangères valides. Détails :
[Notifications](features/notifications.md), [Envois](features/envoi-fichiers.md).

Publication vérifiée sur https://music2.foos.fr : version 1.17, conteneur sain, 251 fichiers exécutés et
60 ressources HTTPS conformes à la livraison isolée de la production 1.16. Le refus HTTP d’un MP3 seul
renvoie `upload.album_required` sans créer de fichier ni d’historique. SQLite intègre au schéma 22,
clés étrangères valides. Notification privée n° 1 envoyée via l’API réelle à Mnu, non lue au contrôle ;
l’historique de l’envoi 18 conserve Mnu. Scan Subsonic terminé, un titre en moins et MP3 absent de la recherche.
`getSong` par son ancien identifiant conserve une ancienne fiche, sans fichier sur le disque.
Sauvegarde code/configuration/SQLite : `../pimedia-backups/pre-1.17-20261127T002811Z/` ; image précédente
`pimedia-web:pre-1.17-20261127t002811z`. La source publiée n’inclut pas les autres travaux locaux de tags.

**Diagnostic initial des envois (27/11/2026 ; correctifs intégrés à la 1.17)** : le cache des chemins
utilisé pour afficher l’auteur d’un envoi est invalidé avec les autres caches avant/après un scan de tags.
Les tests HTTP couvrent un style modifié par un autre compte et la réutilisation d’un identifiant ID3.
Le rattrapage Incoming poursuit les autres albums après une erreur et scanne les déplacements réussis,
y compris en cas d’échec de nettoyage ; trois régressions dédiées. Aucun changement de schéma ni écriture
dans l’historique par l’éditeur de tags. En production, l’attribution de Coilguns reste Mnu après la correction
du style ; l’écrasement persistant signalé n’a pas été reproduit. Le MP3 seul de Baston 3000 restait alors dans
Incoming faute d’album et d’arborescence Artiste/Album, avec des droits corrects. Téléchargement individuel
200 vérifié via Subsonic ; sa fiche générique Incoming ne renvoie aucune piste. Aucun fichier musical,
droit ni donnée de production modifié. Détails : [Envois](features/envoi-fichiers.md), [Tags](features/tags-albums.md).

Validation locale du correctif : 139 tests Python ciblés (envois, tags, rangement, dossiers et droits) et
5 tests de versions réussis. Les deux régressions principales échouent sur les méthodes originales,
puis passent avec le correctif. `git diff --check` est valide. Aucun changement de navigateur.

**Help structuré par thèmes, 1.16 (26/11/2026, déployée et vérifiée)** : nom **Help** conservé dans
le menu et le titre à la demande de l’utilisateur. Trois mises en avant (salon, paroles synchronisées,
presse) puis sept thèmes et 39 guides de trois étapes. Captures des composants réels avec des données
d’exemple ; liens et actions vers les fonctions existantes. Explications détaillées pour les labels liés
aux éditions d’albums, les imports, les flux RSS et les recommandations privées. Navigation accessible,
styles dédiés adaptés à la largeur disponible ; aucun effet sur la lecture ou les préférences en consultant
les guides. Textes séparés du rendu, aucun service ni stockage ajouté. Validation : 12 groupes Help, parcours PC
(367 contrôles), parcours mobile et cinq tests de versions réussis ; navigateur de 320 à 1440 px,
clair/sombre, sans débordement de Help ni erreur JavaScript. Détails : [Help](features/nouveautes.md).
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

**Menu Help, 1.15.2 (26/11/2026, déployée et vérifiée)** : à la demande de l’utilisateur, « Help »
remplace « Découvrir l’application » dans le menu et le titre de la page pour raccourcir le libellé sur mobile.
Route, cartes et liens conservés ; seules les traductions, la note de version et le commentaire du composant
ont changé en production. HTTPS confirme Help et la version 1.15.2 ; conteneur sain, configuration conservée.
Sauvegarde code/configuration/SQLite : `../pimedia-backups/pre-1.15.2-20261126T213916Z/` ; image précédente :
`pimedia-web:pre-1.15.2-20261126t213916z`. Attentes textuelles existantes adaptées ; aucun test relancé.

**Présentation de l’application, 1.15.1 (26/11/2026, déployée et vérifiée)** : le menu « Nouveautés »
et le titre de sa page deviennent « Découvrir l’application ». Correction de libellé publiée après la 1.15
mobile, avec un troisième numéro. Route, cartes et liens conservés. HTTPS confirme le nouveau menu,
le titre et la version 1.15.1 ; conteneur sain. Les 238 fichiers applicatifs sont conservés, avec seulement
les textes, la note de version et le commentaire du composant modifiés. Configuration inchangée,
aucune migration. Sauvegarde code/configuration et SQLite :
`../pimedia-backups/pre-1.15.1-20261126T212908Z/` ; image précédente
`pimedia-web:pre-1.15.1-20261126t212908z`. Aucune suite de tests relancée pour ce changement de texte,
conformément à la consigne utilisateur du 26/11/2026. Détail : [Découvrir l’application](features/nouveautes.md).

**Affichage mobile isolé, 1.15 (26/11/2026, déployée et vérifiée)** : menu ☰ cliquable pour les artistes,
playlists et liens existants, salon en volet, accueil et lecteur contenus sur petit écran. CSS et JS dédiés
activés sur petit écran, y compris en paysage tactile ; ouverture locale sans changement des préférences PC.
Les nœuds et gestionnaires d’origine reviennent sur grand écran. Les styles mobiles ont une source unique,
Échap laisse les contrôles du salon agir avant de fermer le volet ; les barres sont compactées en paysage court.
Revue indépendante puis recontrôle : responsabilités et couches existantes conservées, aucune duplication
métier. Chargement YouTube et édition Pi inchangés. Détails : [Affichage mobile](features/mobile.md).
Publication le 26/11/2026 depuis l’instantané testé du commit `376064d`, par
`deploy/pc/push.sh`. Version publique 1.15, conteneur sain, 238 fichiers applicatifs et
57 ressources HTTPS conformes. Validation de cet instantané : 58 contrôles mobiles,
parcours complet mobile, parcours PC général et cinq tests de versions. Configuration et volume de données
conservés ; SQLite intègre au schéma 21, clés étrangères valides. Les messages et sessions reçus pendant
la publication sont conservés. Sauvegarde code/configuration/SQLite : `../pimedia-backups/pre-1.15-20261126T212335Z/` ;
image précédente `pimedia-web:pre-1.15-20261126t212335z`. Aucune migration ; le retour de code peut conserver la base courante.
La validation visuelle finale à 320 px et en paysage reste à confirmer : le navigateur de test est indisponible.
La lecture YouTube réelle sur téléphone reste à vérifier avec les retours utilisateur.

**Biographies Last.fm prioritaires, 1.14.2 (26/11/2026, déployée et vérifiée)** : la fiche artiste
consulte d'abord la biographie de `getArtistInfo2` par l'API Subsonic existante, puis Wikipédia en français,
puis en anglais si elle est absente ou si Subsonic est indisponible. Le portrait garde son chargement
indépendant ; une biographie Last.fm ne demande plus de photo à Wikipédia. Cas signalé : Jungle renvoyait
le style musical car la page Wikipédia française empêchait tout appel Last.fm. Fiche publique Last.fm du
groupe et biographie fournie par le serveur Subsonic réel confirmées. Tests et détails :
[Bibliothèque](features/bibliotheque.md).
Validation locale : 30 tests Python ciblés (biographies, anecdotes, portraits et versions) passent,
ainsi que le parcours jsdom PC général, avec la biographie Last.fm et son lien affichés et le repli
Wikipédia conservé. Le test HTTP Jungle confirme que la biographie du groupe fournie par Subsonic
passe avant une page Wikipédia décrivant le style musical. Vérification réelle limitée à la lecture des
métadonnées, sans modification de la bibliothèque.
Publication depuis l'instantané du commit dédié `81f5d3f`, par `deploy/pc/push.sh`. Les 12 tests ciblés
biographies/versions de cet instantané passent. Version publique 1.14.2, 234 fichiers applicatifs conformes
au commit et conteneur sain, sans erreur de démarrage. La route réelle `/api/artist/bio` renvoie pour
Jungle une biographie du groupe, sourcée Last.fm et liée à sa fiche. SQLite reste intègre au schéma 21,
clés étrangères et comptages métier conservés ; configuration inchangée. Sauvegarde code/configuration/SQLite :
`../pimedia-backups/pre-1.14.2-20261126T211022Z/` ; image précédente
`pimedia-web:pre-1.14.2-20261126t211022z`. La note publiée ne contient que ce correctif.

**Commentaires des recommandations, 1.14 (22/11/2026, déployée et vérifiée)** : commentaire
initial facultatif et échanges privés successifs entre émetteur et destinataire, pour artiste/album/morceau.
Entité RecommendationComment commune au commentaire initial et aux réponses ; un dépôt SQL et un composant
de fil réutilisé dans les conseils reçus, envoyés et archivés. Pas de champ feedback parallèle. Migration 21 :
commentaires, curseurs de lecture par participant et archivage des conseils ; ancien contenu et marqueurs de
livraison conservés, unicité des conseils actifs et des essais réseau. Pastille et bouton d'accès direct aux
commentaires non lus via les événements existants. Envois/archives et commentaires paginés ; brouillon conservé
lors des mises à jour et des échecs, changement de compte protégé. Détails : [À écouter](features/listen-later.md).
Validation de l'instantané publié : 869 tests Python et les quatre parcours jsdom PC passent. Navigateur
réel avec comptes fictifs : envoi et réponse, réception SSE, actualisation des envois depuis un marque-page et
dialogue contenu à 390/320 px. Publication sur https://music2.foos.fr depuis le commit `68ba21a` par
`deploy/pc/push.sh` ; 234 fichiers applicatifs et 53 ressources HTTPS conformes. Conteneur sain, SQLite intègre
au schéma 21, clés étrangères et données conservées ; session/CSRF vérifiés sans créer de commentaires réels.
Sauvegarde préalable : `../pimedia-backups/pre-1.14-20261122T210559Z/` ; image `pimedia-web:pre-1.14-20261122t210559z`.
La correction des tags 1.13.1 reste séparée. Nomenclature confirmée : fonctionnalité nouvelle ou enrichie =
mineure ; correctif de bug = troisième numéro. Une renumérotation seule appelle uniquement le contrôle ciblé
de l'historique des versions.

**Morceaux recommandés, 1.13 (21/11/2026, déployée et vérifiée)** : « Conseiller à quelqu’un »
sur les lignes de morceaux Subsonic. Dans À écouter, les morceaux reçus forment une liste : titre, artiste,
conseillers, lecture depuis une ligne, « Tout écouter » et retrait individuel. Une croix retire le conseil
reçu sans toucher aux autres titres, aux marque-pages ou à la lecture en cours. Métadonnées relues avec le
compte courant avant de remplacer la file ; droit d'écoute respecté, pistes introuvables ignorées et panne
sans interruption de la lecture existante. Migration 20 pour accepter les morceaux dans les deux tables,
en conservant les entrées et marqueurs de lecture. Les références artistes/albums existantes gardent leur
parcours. Détails, tests et limites : [À écouter](features/listen-later.md).
Validation locale : 853 tests Python passent, ainsi que les trois parcours jsdom PC (général, file et
À écouter). Chrome vérifie l'envoi entre deux comptes avec le vrai flux SSE, « Tout écouter », le retrait
individuel et les rendus clair/sombre à 1440, 390 et 320 px. Sources musicales simulées pour ces essais.
Publication depuis l'instantané testé, commit `da9edc6` : 231 fichiers applicatifs et 52 ressources HTTPS
conformes, version publique 1.13, conteneur sain sans erreur de démarrage. SQLite intègre au schéma 20,
clés étrangères valides ; 14 comptes, 173 messages, quatre marque-pages, neuf recommandations et les
historiques d'envois conservés. Configuration inchangée ; routes protégées par session et CSRF vérifiées.
Sauvegarde code/configuration/SQLite : `../pimedia-backups/pre-1.13-20261121T174551Z/`, image précédente
`pimedia-web:pre-1.13-20261121t174551z`. Migration répétée sur copie avant publication. Les évolutions
tags, colonnes, progression et recommandations ont chacune leur commit local ; aucun push Git.

**Colonnes des morceaux, 1.12 (20/11/2026, déployé et vérifié)** : même grille que la capture des
paramètres personnels Subsonic, neuf informations pour Parcourir et Liste de lecture, choix indépendants
et persistants par compte. Style individuel visible, valeurs absentes indiquées par « — », débit/format/taille
distincts, numéro de piste issu du tag. Les choix initiaux reprennent la capture. Titre et commandes restent
accessibles, réglages immédiats sans modifier la lecture ; séparateurs de disques ajustés. Schéma unique
fourni par `/api/me.songColumns`, préférences `browse_*`/`queue_*`, aucune migration ni copie des tags.
Sauvegardes des cases sérialisées ; anciennes files synchronisées enrichies avec les métadonnées actuelles,
sans interrompre une lecture démarrée pendant la restauration. Validation : 148 tests Python ciblés,
quatre parcours jsdom PC (424 contrôles), Chrome clair/sombre et petits écrans, diff/syntaxe propres.
Tests et validation : voir [Bibliothèque](features/bibliotheque.md#colonnes-des-morceaux-comme-dans-subsonic-112).
Publication depuis un instantané de la 1.11.1 avec uniquement cette évolution, sans la progression des tags
1.12.1 préparée dans l’autre travail. Instantané exact revalidé : 148 tests Python et deux parcours PC.
HTTPS et version publique 1.12 vérifiés ; 231 fichiers applicatifs et 52 ressources publiques conformes,
conteneur sain sans erreur de démarrage. SQLite intègre au schéma 19 ; données métier conservées.
Sauvegarde code/configuration/données : `../pimedia-backups/pre-1.12-20261119T230713Z/`, image précédente
`pimedia-web:pre-1.12-20261119t230713z`. Aucun tag réel modifié pendant les contrôles.

**Progression des tags, 1.12.1 (20/11/2026, déployée et vérifiée)** : l'éditeur explique le brouillon et
l'enregistrement dans les fichiers audio. Barre visible dès le clic, compteurs réels par fichier durant
la préparation et la publication, puis attente distincte de l'actualisation Subsonic. Le suivi des opérations
longues continue sans pause automatique après une minute ; une coupure propose de reprendre le suivi sans
réécrire. Erreur d'écriture : brouillon conservé ; scan non confirmé : fichiers enregistrés signalés séparément.
Aucun nouveau stockage ni changement du mécanisme de sauvegarde/restauration. Tests et détails :
[Tags d'albums](features/tags-albums.md). Publication depuis la 1.12, avec ses colonnes conservées.
116 tests Python et deux parcours PC passent ; santé HTTPS, version publique 1.12.1, 231 fichiers
applicatifs et 52 ressources publiques conformes. Conteneur sain, aucune erreur de démarrage ; SQLite
intègre au schéma 19 et données métier conservées. Sauvegarde préalable :
`../pimedia-backups/pre-1.12.1-20261120T190256Z/`, image `pimedia-web:pre-1.12.1-20261120t190256z`.
Aucun tag réel modifié pendant les contrôles.

**Style d'album simplifié, 1.11.1 (18/11/2026, déployé et vérifié)** : style en premier, autres tags/pistes repliés.
Les éditions sont des cartes visibles avec styles/pochette disponibles, ordonnées par titre/artiste exacts
et année locale. Le style s'importe indépendamment des correspondances de pistes ; import manuel et aperçu
conservés. Discogs par défaut s'il est configuré. Repli MusicBrainz sur les genres du groupe d'éditions,
sans attribuer ceux de l'artiste. Cas réel Trentemøller 2026 : genre absent dans Subsonic, choix Discogs
Shoegaze/Indie Rock/Post-Punk récupérés en lecture seule. 221 tests Python ciblés et quatre parcours PC
passent ; rendu Chrome contrôlé à 768/390/320 px. Voir [Tags d'albums](features/tags-albums.md).
Publication par `deploy/pc/push.sh` depuis un instantané figé : santé HTTPS et note 1.11.1 vérifiées,
JS/CSS publics et 230 fichiers applicatifs conformes, conteneur sain. SQLite intègre au schéma 19 ;
13 comptes, 167 messages, quatre marque-pages, six recommandations, sept envois et sept albums attribués
conservés. Sauvegarde code/configuration/données avec copie SQLite cohérente :
`../pimedia-backups/pre-1.11.1-20261118T000805Z/` ; image 1.11 conservée sous
`pimedia-web:pre-1.11.1-20261118t000805z`. Aucun enregistrement de tags sur la musique réelle.

**Éditeur de tags d'album, 1.11 (18/11/2026, déployé et vérifié)** : édition avec le droit
Subsonic `coverArt` (« Modifier pochettes et tags »), sans exiger `admin` ; valeurs communes ou par piste,
artiste d'album distinct des artistes des pistes, aperçu avant
écriture. MusicBrainz ou Discogs est choisi explicitement ; les clients sont séparés et leurs propositions
rejoignent le brouillon manuel. Navigation et en-têtes restent par dossiers, aucun renommage ni déplacement.
Subsonic fournit l'inventaire ; lecture ciblée pour les champs manquants et la fraîcheur avant écriture Mutagen.
Aucun catalogue de tags ni historique de valeurs en SQLite. Sauvegardes techniques bornées hors musique,
reprise conservatrice et suivi en mémoire ; scan partagé avec les envois. Enregistrement et réindexation
distingués. Tests sur fichiers temporaires, faux serveurs et parcours navigateur ; validation finale dans la
fiche [Tags d'albums](features/tags-albums.md). Aucune musique de production modifiée.
Validation : 787 tests Python complets, puis 82 tests ciblés après les derniers ajouts ; huit parcours jsdom
verts, rendu Chrome clair/sombre et 768/390/320 px, `git diff --check` propre. Docker local indisponible ;
tests sous Python 3.12.14 et dépendances isolées. Le harness Pi autorise maintenant le chargement simultané
des ressources comme celui du PC, sans changement du produit Pi.
Correction du droit avant publication : `coverArt` suffit, y compris sans `admin` ; un administrateur dépourvu
de `coverArt` ne peut pas éditer. 114 tests ciblés scanner/routes/envois et parcours jsdom sous compte non
administrateur passent ; le scan observe et utilise un administrateur connu valide quand nécessaire.
Publication par `deploy/pc/push.sh` depuis un instantané figé : https://music2.foos.fr sert la 1.11 et sa note,
les 230 fichiers applicatifs sont conformes, Mutagen 1.47.0 installé, conteneur sain et aucune erreur de démarrage.
SQLite intègre au schéma 19 inchangé : 13 comptes, 167 messages, quatre marque-pages, six recommandations,
sept envois et sept albums attribués conservés. Sauvegarde code/configuration/données et copie SQLite cohérente :
`../pimedia-backups/pre-1.11-20261117T234433Z/` ; image précédente `pimedia-web:pre-1.11-20261117t234433z`.
Aucune modification de tags sur la musique réelle pendant les vérifications. L'effet des regroupements/IDs
sur les références existantes reste à essayer sur une copie. Les champs absents de l'API, dont l'artiste
d'album standard, sont vérifiés dans les fichiers. Recharger avec Cmd+Maj+R.

**Décision sur les rapprochements entre alphabets (18/11/2026)** : une même translittération pour un nom arabe
et un nom latin doit produire une proposition à vérifier, jamais une fusion ni un rangement automatique sur cette
seule base. Les noms et dossiers d’origine restent conservés. Le rangement actuel respecte déjà cette limite ;
la génération et l’interface de ces propositions restent à implémenter.

**Nomenclature et organisation de la bibliothèque, 1.10.3 (18/11/2026, déployée et vérifiée)** : les accès à la
bibliothèque du site sont regroupés dans le package `webapp/library/` : catalogue Subsonic, navigation par dossiers,
index des artistes, statistiques, fichiers, rangement d’Incoming et nomenclature. `Library` reste le catalogue
consulté via l’API ; `LibraryFiles` porte les opérations sur les fichiers ; `LibraryNaming` sépare normalisation
artistique, normalisation des albums et clé de comparaison commune (`shared.text.normalize`). Les services
consommateurs et les tests importent les sous-modules explicitement ; aucun ancien module ni façade de compatibilité.
Le rangement retrouve l’artiste quelle que soit la casse reçue et conserve exactement son dossier existant.
Les nouveaux dossiers d’artistes et d’albums reçoivent une initiale majuscule à chaque mot séparé par un espace
ou un tiret ; accents, ponctuation et autres majuscules sont conservés. Décision utilisateur : cette règle
s’applique aussi aux albums. Les métadonnées musicales restent dans les fichiers audio et sont lues via Subsonic ;
aucune copie de tags ni second catalogue en base, aucun accès direct supplémentaire aux fichiers.
Cause réelle de l’incident Trentemøller : `Incoming/Trentemøller/trentemøller/` contient dix MP3 ; le nom d’album
était refusé parce qu’il commence par une minuscule. Les deux noms portent le même ø U+00F8, sans espace caché.
AnyASCII 0.3.3 complète maintenant les lettres latines des clés du rangement (`ø/o`, `ł/l`, `đ/d`), après la
normalisation partagée et sans toucher au Pi. Les noms exacts puis les clés natives restent prioritaires ; une
ambiguïté laisse l’album dans Incoming. Les alphabets non latins restent natifs, sans fusion arabe/latin automatique.
Aucune bibliothèque de correspondance approximative ajoutée : les suggestions RapidFuzz ne sont pas implémentées.
Validation finale : 725 tests Python complets passent sous Python 3.12.14, ainsi que les trois parcours PC jsdom
(389 contrôles). Tests multilingues, priorité des correspondances, ambiguïtés et collisions avec des fichiers à
destination couverts. La garde de destination conserve l’envoi dans Incoming au lieu de perdre son staging.
Docker local indisponible ; dépendance AnyASCII 0.3.3 isolée pour les tests, déclarée dans requirements.txt.
`git diff --check` passe. Publication du commit `c52cf40` sur https://music2.foos.fr par le script habituel,
depuis une archive Git figée pour exclure les autres travaux en cours. HTTPS, version publique 1.10.3, ressources
publiques et les 219 fichiers applicatifs correspondent au commit ; anciens modules absents, neuf modules du
package importables et AnyASCII 0.3.3 vérifié dans le conteneur. SQLite reste au schéma 19, intègre, avec les
comptages de la sauvegarde conservés. Sauvegarde code/configuration/SQLite : `../pimedia-backups/pre-1.10.3-20261117T231434Z` ;
image précédente : `pimedia-web:pre-1.10.3-20261117t231434z`.
Le rattrapage d’Incoming a rangé automatiquement `Le$/Lost In Japan` et `Trentemøller/Trentemøller` dès le redémarrage.
Les dix MP3 de Trentemøller (104194801 octets) gardent leurs empreintes SHA-256 ; source Incoming disparue.
Scan terminé et dix titres au nouveau chemin confirmés par l’API Subsonic avec un jeton administrateur existant
utilisé uniquement pour ces lectures, sans exposition ni modification de compte. L’album apparaît aussi dans
les nouveautés (`getAlbumList2`). Limite constatée : `search3` ne retourne pas encore le nouvel album après le
scan ; ce point de recherche reste à examiner séparément. PR différée à la demande utilisateur.
Fiches : [Envoi de fichiers](features/envoi-fichiers.md), [Bibliothèque](features/bibliotheque.md),
[Architecture](architecture/README.md). Les anciens chemins cités plus bas dans l’historique reflètent les versions de l’époque.

**Style sur les cartes d’albums, 1.10.2 (17/11/2026, déployée et vérifiée)** : les grilles
de l’accueil, d’Albums, des artistes, de la recherche et des favoris affichent le style musical à la place
des écoutes. Compteurs conservés uniquement dans les deux vues « Plus écoutés » et dans la fiche album.
Champ `genre` transmis par les listes ID3, les dossiers et les mieux notés, sans requête supplémentaire ;
style absent laissé vide et styles longs tronqués avec texte complet au survol. Le style dispose d’une ligne entière,
y compris en grille compacte ; étoiles et commentaires conservés.
Validation : 71 tests Python ciblés passent, ainsi que les 344 contrôles du parcours PC jsdom. Rendu Chrome
vérifié en grilles normale et compacte à 1440, 390 et 320 px, avec styles longs, étoiles et commentaires.
`git diff --check` passe. Version et fiche [Bibliothèque](features/bibliotheque.md) mises à jour.
La suite complète et les autres parcours n’ont pas été rejoués.
Publication sur https://music2.foos.fr : conteneur sain, HTTPS et version publique 1.10.2 vérifiés ;
216 fichiers applicatifs identiques aux sources testées, seuls les six fichiers attendus changent.
JavaScript et CSS publics conformes, servis avec l’empreinte `a94804d512`. Listes protégées par session,
aucune erreur de démarrage. SQLite intègre au schéma 19 inchangé ; 13 comptes, 167 messages, quatre
marque-pages, cinq recommandations et les six envois/six albums attribués conservés.
Sauvegarde cohérente code/configuration/SQLite : `../pimedia-backups/pre-1.10.2-20261117T202115Z` ;
image précédente : `pimedia-web:pre-1.10.2-20261117t202115z`. Déploiement par `deploy/pc/push.sh`,
avec la clé prévue via le trousseau macOS ; aucune configuration SSH persistante ajoutée.
Parcours connecté à la production non rejoué ; aucun jeton de compte utilisé. Recharger avec Cmd+Maj+R.

**Persistance de la file d'écoute, 1.10.1 (12/11/2026, déployée et vérifiée)** : vérification de l'API officielle
Subsonic (`getPlayQueue` / `savePlayQueue`, depuis 1.12.0) et branchement des routes existantes au lecteur web.
Liste, ordre, titre courant et position restaurés en pause après rafraîchissement ou reconnexion, y compris depuis
un autre navigateur. Copie locale par compte pour les sources externes et les modifications non envoyées ;
reprise des envois après coupure, réponses lentes protégées et écritures sérialisées. Les longues files passent
en POST vers Subsonic (5 000 titres maximum), sans tronquer à 500. Aucun cache audio ni démarrage complet garanti
sans accès au serveur web ; la copie locale nécessite une page chargée et un compte authentifié.
Validation : 694 tests Python et les sept parcours jsdom passent dans Docker sans réseau externe ; les deux
parcours PC ont été rejoués après la gestion du quota local (32 contrôles dédiés à la file).
Publication vérifiée sur https://music2.foos.fr : conteneur sain, HTTPS et version publique 1.10.1,
216 fichiers applicatifs identiques aux sources testées et cinq scripts modifiés servis avec leur nouvelle
empreinte de cache. Page publique chargée dans jsdom : connexion en français, nouveau composant présent,
aucune erreur JavaScript. Routes de file protégées par session et CSRF ; aucune file utilisateur modifiée
pour les contrôles. SQLite intègre au schéma 19, 12 comptes et données existantes conservés.
Sauvegarde cohérente : `../pimedia-backups/pre-1.10.1-20261112T200913Z` ; image précédente : `pimedia-web:pre-1.10.1-20261112t200913z`.
Recharger la page (Cmd+Maj+R). Détails et limites dans [Lecteur](features/lecteur.md).

**Historique des envois, 1.10 (12/11/2026, déployé et vérifié)** : migration web 19, historique SQLite des envois
réussis associé au compte authentifié. Tableau partagé entre tous les comptes connectés dans Envoyer : auteur, date, fichier/ZIP,
nombre de fichiers et résultat du rangement ; pagination de 50 envois. Mention discrète sur les nouveaux albums
de l'accueil et sur la fiche, après confirmation du dossier dans Subsonic. Aucun droit d'envoi/téléchargement requis
pour consulter l'attribution ; seul l'envoi conserve son droit Subsonic. Pas de statistiques pour le moment. Pas de reconstitution des anciens envois,
ni de suivi des déplacements ultérieurs. Validation finale : 691 tests Python et les six parcours jsdom passent (le parcours À écouter a été rejoué après
correction de son attente du DOM). Les tests des migrations 15, 17 et 18 partent désormais de schémas historiques
explicites, indépendants de la dernière migration. Envois simultanés de même nom isolés et publication protégée.
Publié sur le site local (HTTP 127.0.0.1:8200) et sur https://music2.foos.fr : conteneurs sains, version 1.10,
215 fichiers applicatifs conformes à l’instantané testé dans chaque image. HTTPS, textes et JavaScript/CSS publics
versionnés vérifiés ; l’historique reste réservé aux comptes connectés. SQLite intègre au schéma 19,
12 comptes, 160 messages et les deux marque-pages / deux recommandations de production conservés.
Migration répétée avant publication sur une copie privée de la sauvegarde, sans réseau ni services applicatifs.
Sauvegarde de production : ../pimedia-backups/pre-1.10-20261112T180315Z/ (code, configuration et SQLite cohérent).
Image précédente : pimedia-web:pre-1.10-20261112t180315z. Base locale également sauvegardée avant migration 15 vers 19.
Le site local conserve sa topologie existante en HTTP : le proxy Traefik facultatif n’est pas lancé.
Recharger la page (Cmd+Maj+R) ; les envois antérieurs à la 1.10 restent sans attribution.
Voir [Envoi de fichiers](features/envoi-fichiers.md).

**Retouche des pochettes, 1.9.3 (12/11/2026, publiée avec la 1.10)** : le bouton de lecture au survol
passe en bas à gauche de la pochette, dans les grilles normale et compacte.
Position calculée sur la largeur de la pochette carrée, indépendamment des textes sous l’album.
Validation Chrome sans interface : marges gauche et basse de 6 px pour les pochettes de 170 et 120 px ;
`git diff --check` passe.
Publié sur les sites local et de production avec la 1.10 le 12/11/2026. Voir [Bibliothèque](features/bibliotheque.md).

**Recherche des paroles, 1.9.3 (11/11/2026, publiée sur le site avec la 1.10)** :
« Destinée ; Guy Marchand — AnyMusics » échouait parce que le nom de chaîne était utilisé comme artiste ;
« Delirium (Ma chérie je t'écris...) — Guy Marchand » différait du titre court présent dans LRCLIB.
Les deux recherches ont été reproduites vides sur l'API publique, puis retrouvées sous Guy Marchand / Destinée
et Guy Marchand / Delirium avec paroles synchronisées. Deux régressions HTTP échouent avant la correction.
Fonction pure `lyrics_search_pairs` pour préparer les variantes et `filter_lyrics_candidates` pour vérifier
les noms renvoyés, avec la normalisation commune. La fonction d'envoi HTTP reste inchangée ; mêmes sources,
choix par durée et caches, métadonnées originales prioritaires et affichage conservé. Aucun artiste ni titre
codé en dur dans le code applicatif. Code partagé aux deux éditions ; aucune dépendance déplacée.
Tests unitaires dédiés, régressions HTTP et parcours PC complétés pour les deux cas.
Validation : suite complète de 664 tests Python dans Docker, puis 29 contrôles ciblés du code final,
parcours PC complet avec les deux titres YouTube et leur affichage, recherches réelles via le finder corrigé.
Publié sur les sites web local et de production avec la 1.10 le 12/11/2026 ; aucun déploiement Pi dans cette opération. Voir [Paroles](features/paroles.md).

**Notifications des recommandations, 1.9.2 (10/11/2026, déployées et vérifiées)** :
pastille rouge sur « À écouter » tant que des conseils restent non lus. État persistant par recommandation,
flux SSE existant ciblé sur le destinataire, mise à jour des onglets et rattrapage à la reconnexion ou au retour
sur la page. Les conseils réellement affichés sont acquittés par leur marqueur de livraison : une arrivée
simultanée ou une recommandation supprimée puis recréée ne peut pas être lue par un ancien accusé.
Les conseils existants deviennent non lus lors de la migration 18 ; un envoi identique déjà lu reste lu.
Validation : 650 tests Python, parcours PC et parcours À écouter passent ; Chrome vérifie le vrai SSE entre
deux onglets, les lectures synchronisées et un nouveau conseiller. Noms anglais et textes i18n.
Publication vérifiée sur https://music2.foos.fr : HTTPS et conteneur sains, version publique 1.9.2,
212 fichiers identiques aux sources testées, ressources versionnées et libellé accessible conformes.
SQLite intègre au schéma 18, dix comptes et les marque-pages/conseils existants conservés.
Statut protégé par session et accusé protégé par CSRF ; aucun conseil de production envoyé pour les contrôles.
Sauvegarde cohérente : ../pimedia-backups/pre-1.9.2-20261110T221310Z/ ; image précédente : pimedia-web:pre-1.9.2-20261110t221310z.
Recharger la page (Cmd+Maj+R). Voir [À écouter](features/listen-later.md).


**Recherche d'artistes, 1.9.1 (10/11/2026, déployée et vérifiée)** :
la recherche ne dépend plus uniquement des tags ID3 pour les artistes. Elle complète `search3` avec la liste de
dossiers déjà utilisée par la barre, pour le compte connecté. « gurr » retrouve Gurriers même si les tags sont
absents des résultats ; comparaison commune des noms, exact puis début de nom avant les occurrences internes,
huit résultats et dédoublonnage des tags au profit du dossier. Les albums/titres restent ceux de `search3`.
Le choix manuel d'un départ de mix résout aussi la fiche vers son identifiant musical avant d'activer les actions.
Pas de collecte supplémentaire, scan ni migration. Le contrôle utilisant les jetons de comptes de production
a été refusé par la vérification automatique ; aucune recherche avec ces jetons n'a été exécutée.
Validation : régression reproduite avant correction sur le faux Subsonic ; **642 tests Python et parcours jsdom PC
passent dans Docker sans réseau externe**, dont recherche par saisie, lien vers la fiche et départ de mix résolu
avant toute construction. Neuf tests HTTP dédiés couvrent les variantes, le cache et les périmètres des comptes.
Déployée le 10/11/2026 sur `https://music2.foos.fr` à la demande utilisateur : conteneur sain, HTTPS 200,
version publique 1.9.1, JavaScript servi conforme et ressources munies de leur nouvelle empreinte de cache.
**212 fichiers applicatifs identiques aux sources testées** ; seuls quatre changent depuis la production 1.9.
SQLite intègre au schéma 17 inchangé, dix comptes conservés. Sauvegarde cohérente du code, de la configuration
et de SQLite : `../pimedia-backups/pre-1.9.1-20261110T212712Z/` ; image précédente : `pimedia-web:pre-1.9.1-20261110t212712z`.
Le test connecté de « gurr » est laissé à l’utilisateur, selon sa demande ; aucun jeton de compte utilisé
par les contrôles de déploiement. Recharger la page (Cmd+Maj+R) avant cet essai.
Détails et limites : [Bibliothèque](features/bibliotheque.md).

**Complément de la page Nouveautés (10/11/2026, déployé avec la 1.9)** : menu et page « Actualités » au pluriel.
La présentation du site décrit désormais les discographies et choix Discogs, les crédits et groupes liés, les
sélections et classements des labels avec versions YouTube, les marque-pages et recommandations de « À écouter ».
Les textes du créateur de mix, de l'accueil, de l'import Apple Music, de la file, des pochettes et des données
gardées sur le site sont complétés. Six parties, 34 cartes ; liens vers « À écouter ».
Décision utilisateur : complément éditorial sans nouvelle version, historique `versions.yaml` conservé tel quel.
Publié avec la version 1.9 ; textes publics et JavaScript servis vérifiés après le parcours PC de régression.

**À écouter et recommandations, 1.9 (déployée et vérifiée — 10/11/2026)** :
marque-pages personnels d'artistes et d'albums Subsonic/Discogs, recommandations séparées avec plusieurs
conseillers et destinataire explicite, deux sections sur une même page. Recherche, lecteur, favoris et
playlists existants réutilisés. Migration 17 : listen_later et recommendations.
Aucune synchronisation du catalogue ou rapprochement automatique. Nomenclature en anglais.
Validation locale : 633 tests Python, contrôles ciblés, parcours PC existant et nouveau parcours jsdom,
syntaxe JavaScript et contenu dans Chrome. Le complément Nouveautés a aussi passé 21 tests Python et le parcours PC.
Publication sur https://music2.foos.fr : conteneur sain, HTTPS 200, version publique 1.9,
212 fichiers de l'image identiques aux instantanés testés, nouveaux JavaScript/CSS versionnés et textes conformes.
Base intègre au schéma 17, deux nouvelles tables présentes et dix comptes conservés.
Sauvegarde cohérente du code, de la configuration et de SQLite :
../pimedia-backups/pre-1.9-20261110T202923Z/ depuis le projet distant ; image précédente conservée sous
pimedia-web:pre-1.9-20261110t202923z.
Le parcours interactif avec un compte réel reste à essayer ; aucun favori, marque-page ou conseil réel créé pour les contrôles.
Recharger la page (Cmd+Maj+R), puis ouvrir « À écouter ».
Détails, API, limites : [À écouter](features/listen-later.md).


Mis à jour le 10/11/2026. Lire aussi `docs/CONVENTIONS.md` (règles de code) et `README.md` (organisation).

**Cohérence des mix, 1.8.3 (déployée et vérifiée le 09/11/2026)** : le créateur depuis un artiste abandonne
le remplissage global et les titres proches dont la profondeur interne échappe au choix de la page. Titres
vérifiés par artiste ; albums locaux utilisés sans Last.fm, artistes absents ignorés. Le style renseigné du
départ sert de filtre par défaut ; les genres explicites le remplacent et les décennies filtrent toutes les
sources. Les favoris restent dans les artistes retenus, une sélection peut rester courte. Depuis une fiche,
le chargement de l’artiste précède écoute et sauvegarde ; son identifiant musical est conservé, au lieu de
celui du dossier. Une erreur ne produit plus un mix global silencieux.
Documentation et limites : `docs/features/mix-et-radios.md`. La bibliothèque réelle de Raz Fresco X n’a pas été
interrogée ; les régressions recréent les contaminations rock/métal avec un faux Subsonic.
Validation Docker sans réseau externe : **617 tests Python passent**, syntaxe JavaScript valide et cinq parcours
jsdom vérifiés. Lors du lancement global, le parcours PC a dépassé son attente initiale sur la connexion ; tous
ses cas de mix passaient déjà. Rejoué isolément, il passe entièrement, connexion comprise. Les quatre parcours
Pi passent lors du lancement global.
Publication vérifiée sur `music2.foos.fr` : **202 fichiers applicatifs identiques** aux sources testées,
conteneur sain, HTTPS 200, version publique 1.8.3, JavaScript/CSS et textes du mix conformes. Page sans cache et
JavaScript versionné, création de mix protégée. Base intègre, schéma 16 inchangé. Sauvegarde cohérente du code,
de la configuration et de SQLite ; image précédente conservée : `../pimedia-backups/pre-1.8.3-20261109T115922Z/`.
Recharger la page (Cmd+Maj+R) pour utiliser le nouveau créateur. Le cas réel de Raz Fresco X reste à vérifier.

**Arrêt du classement et précision YouTube, 1.8.2 (déployée et vérifiée)** : arrêt sur le dernier lot terminé sans attendre
le lot réseau suivant ; si aucun lot n’est encore disponible, le premier lot se termine avec un message explicite.
Sélection alimentée disque par disque, écoute et sauvegarde disponibles dès les premiers titres choisis ; choix
conservés pendant les ajouts. Sauvegarde limitée aux titres choisis lors de l’envoi, sans double enregistrement.
Réponses tardives ignorées, reprise au dernier offset confirmé, absence de disque classable expliquée. Bouton
d’arrêt présenté pendant le classement, après le chargement du catalogue. Cache public lu sans attendre un appel
réseau sans rapport en cours. Cas Zmatsutsi : orthographe Discogs « Endless Pavments », vidéo « Endless Pavements »
avec suffixe label/code catalogue ; parseur générique affiné à partir de ces métadonnées, sans artiste ou ID dans
le code applicatif. Cinq pistes réelles de Hooked Up retrouvées via Discogs, un choix chacune, cache confirmé.
La vidéo fournie par l’utilisateur est intitulée Hooked Up ; elle n’est pas attribuée arbitrairement à Endless Pavments.
Validation : **613 tests Python et cinq parcours jsdom passent** dans l’image reconstruite, parcours PC aussi validé
isolément. Attente du rechargement des artistes stabilisée dans le test ; playlist temporaire du nouveau parcours
supprimée après ses assertions. Chrome clair/sombre à 1 440, 390 et 320 px : aperçu focalisé, progression, écoute et
enregistrement disponibles avec le lot réseau et le disque suivants encore bloqués. Cache et cinq correspondances
réelles de Hooked Up vérifiés depuis Docker ; audio réel non vérifié. Sauvegarde cohérente et image de retour arrière :
`../pimedia-backups/pre-1.8.2-20261108T190313Z/`, schéma 16 inchangé. Documentation : `docs/features/decouverte-labels.md`.
Publication vérifiée : 202 fichiers applicatifs identiques aux sources testées, HTTPS sain, version publique 1.8.2,
JavaScript/CSS/textes conformes, routes protégées et base intègre au schéma 16. Cinq correspondances et cache de
Hooked Up confirmés aussi depuis le conteneur déployé, en base temporaire, sans compte réel ou playlist modifiés.
Recharger la page pour charger le nouveau comportement d’arrêt et les règles de recherche.

**Versions YouTube des labels, 1.8.1 (déployée et vérifiée)** : recherche automatique après la priorité bibliothèque,
liens des éditions Discogs vérifiés d’abord, trois correspondances au maximum. Service `YouTubeVersions`, règles
pures dans `youtube_matching.py`, transport `YouTubeSource` et cache/budgets existants réutilisés. Artiste, titre,
version et durée contrôlés ; une réponse vide est préférée aux vidéos sans rapport. Progression visible, cartes
de versions et choix explicite, file de deux recherches abandonnée lors d’un changement de sélection. Aucun
service payant ou classement par IA ajouté. Validation Docker : **608 tests Python et cinq parcours jsdom passent** ;
parcours PC repassé dans l’image finale après les finitions. Chrome clair/sombre à 1 440, 390 et 320 px : chargement
compact visible, choix explicite et cartes sans débordement. API réelle de l’édition Muslim Disco Club fournie :
une correspondance liée pour Djetelina, Sladjana et Kurosava ; aucune attribution arbitraire pour Osjecam. Deuxième
demande servie par le cache, sans nouvel appel YouTube. Sauvegarde cohérente code/configuration/SQLite et image de
retour arrière : `../pimedia-backups/pre-1.8.1-20261108T183148Z/`, base intègre au schéma 16, sans migration nouvelle.
Publication vérifiée sur le site : **202 fichiers applicatifs identiques**, HTTPS sain, version publique 1.8.1,
JavaScript/CSS/textes conformes et nouvelle route POST protégée. Historique 1.8.1 → 1.8 → 1.7.13 ; base intègre,
schéma 16 conservé. Sonde des quatre pistes relancée depuis le conteneur déployé : mêmes trois correspondances et
cache confirmé, aucun compte réel ni playlist modifiés. Écoute audio réelle non vérifiée. Recharger la page.

**Fiches artiste/album Discogs, 1.8 (08/11/2026, déployées et vérifiées)** : variante Raccourcis
validée puis intégrée. Bio sous le nom, visuel indépendant, boutons compacts avec symbole Discogs, accès visibles
en haut ; discographie et membres sous les albums, crédits et labels sous les pistes. Choix de fiche durable
par compte/bibliothèque/artiste canonique, migration 16. « Changer » et « Actualiser » distincts ; actualisation
ciblée et échecs conservant le choix. Providers séparés, nouveaux dépôts/services/entités et petits contrôleurs.
Validation finale Docker : **593 tests Python et les cinq parcours jsdom passent** sur l’image reconstruite.
Chrome clair/sombre à 1 440, 390 et 320 px, persistance après rechargement et actualisation vérifiées. API réelles :
Vitalic identifié, image et premier catalogue de 95 disques regroupés, choix conservé après expiration/réouverture
dans une base temporaire au schéma 16. Attente initiale du test PC stabilisée sans retirer ses assertions.
Décision utilisateur : lot Discogs en **1.8**, retouche des compteurs en **1.7.13** après la 1.7.12.
Le lot a d’abord été mis en ligne et vérifié sous le numéro provisoire 1.7.15 : 198 fichiers applicatifs identiques
aux sources testées, base intègre au schéma 16, ressources et routes protégées vérifiées. L’historique public est
réorganisé selon la décision finale ; les noms des sauvegardes réelles sont conservés. Sauvegarde préalable au schéma 15 :
`../pimedia-backups/pre-1.7.15-20261108T165103Z/`. Fiche et schémas :
`docs/features/decouverte-labels.md`. Navigation globale par labels toujours en brouillon pour plus tard.
Publication finale 1.8 vérifiée : **198 fichiers applicatifs identiques**, HTTPS sain, JavaScript/CSS/textes servis
conformes, nouvelles routes protégées, base intègre au schéma 16. Historique public complet identique au fichier
réorganisé, début **1.8 → 1.7.13 → 1.7.12**. Cinq tests de versions et parcours PC complet repassés sous 1.8,
dont un clic sur le raccourci avant la fin du chargement de l’association, sans redemander l’identité enregistrée.
Sonde API réelle relancée depuis le conteneur déployé, dans une base temporaire, sans compte réel utilisé.
Sauvegarde cohérente complémentaire avant renumérotation : `../pimedia-backups/pre-1.8-20261108T170300Z/`.
Recharger la page ; choisir la fiche une première fois permet sa reprise automatique aux prochaines visites.

**Stockage sans décimales, 1.7.13 (08/11/2026, déployée et vérifiée)** : à la demande utilisateur, le volume de la collection
est arrondi à l’entier pour tenir dans sa carte (« 1 479,69 Gio » devient « 1 480 Gio »). Le test existant est adapté.
Livraison isolée à partir des sources de la 1.7.12 déployée ; le lot Discogs préparé en parallèle et livré ensuite
en 1.8 n’était pas inclus dans cette retouche. Publiée initialement sous le numéro 1.7.14, cette entrée est
renumérotée 1.7.13 à la demande utilisateur ; les références d’exploitation et de sauvegarde ci-dessous sont historiques.
Vérification dans Chrome à 1440, 390 et 320 px : arrondi, zéro, absence de décimales et de débordement corrects.
Le parcours jsdom existant est adapté ; il n’a pas été rejoué pour cette retouche, Docker local étant arrêté.
Déploiement isolé : seuls le composant et la version changent parmi les 190 fichiers applicatifs. Version publique
1.7.14 et JavaScript servis vérifiés, santé interne et HTTPS saines. Sauvegarde de la 1.7.12 avant modification :
`../pimedia-backups/pre-1.7.14-20261108T162954Z/` ; image précédente conservée pour retour arrière.

**Collection en chiffres, 1.7.12 (08/11/2026, déployée et vérifiée)** : l’accueil affiche artistes, albums, chansons,
stockage et heures à partir de `MediaLibraryStatistics` / `LastScanned` dans le fichier de propriétés de Subsonic.
Décision utilisateur : réutiliser les compteurs existants, ne pas parcourir le catalogue par API et ne pas recalculer
à chaque visite ou sur expiration d’un cache. Lecture du fichier en lecture seule, dernier résultat valide conservé,
remplacement uniquement lorsque la date du scan change. Le bloc indique son périmètre global et la date ; masqué
sans source. Montage facultatif `compose.statistics.yaml` et `SUBSONIC_PROPERTIES_FILE`, aucune migration ni écriture
dans Subsonic. Les nouveaux chiffres sont visibles à la prochaine visite de l’accueil.
Source confirmée en lecture seule sur la production : 5 440 artistes, 11 843 albums, 137 315 chansons,
1 587 931 675 620 octets et 33 224 428 secondes ; même source dans la page d’aide de la distribution officielle 6.1.6.
Validation : 577 tests Python passent dans Docker ; quatre parcours Pi passent. Le parcours PC passe isolément
après trois échecs initiaux sur les attentes de connexion dans le lancement complet (instabilité déjà signalée en
1.7.11) ; les quatre contrôles du nouveau bloc passent dans les deux passages. Après la dernière protection contre
une ligne numérique tronquée, les dix tests ciblés passent sur une image reconstruite. Configuration Compose
validée ; rendu Chrome contrôlé à 1440, 390 et 320 px, sans débordement des chiffres, thèmes sombre et clair.
Tests et intégration : `docs/features/bibliotheque.md`.
Déployée sur `https://music2.foos.fr` le 08/11/2026 : sauvegarde cohérente code/configuration/SQLite et image de
retour arrière dans `../pimedia-backups/pre-1.7.12-20261108T161734Z/` depuis le projet distant. Les 190 fichiers
applicatifs correspondent exactement à l’image testée puis au conteneur déployé. Santé interne et HTTPS, version
publique 1.7.12, ressources et textes servis, routes protégées vérifiés ; dix comptes conservés, SQLite intègre,
schéma 15 inchangé. Montage `subsonic.properties` activé en lecture seule dans le `.env` du serveur, configuration
existante conservée ; Subsonic n’a pas été redémarré. Les valeurs du dernier scan sont bien lues : 5 441 artistes,
11 844 albums, 137 323 chansons, 1 588 511 745 837 octets et 33 227 128 secondes. Aucun scan déclenché pour ce déploiement.
Un rechargement forcé du navigateur charge les nouveaux fichiers. Le parcours connecté en production reste à regarder.

**Navigation par labels : brouillon pour plus tard (08/11/2026)**. À la demande utilisateur, conserver la conception
d’un index persistant des labels et des relations albums/labels, avec pages de label (logo, histoire sourcée),
albums locaux, catalogue complémentaire et choix YouTube mémorisés. Fiche : `docs/features/navigation-labels.md`.
Non implémenté ; aucun scan, migration ou déploiement demandé pour ce brouillon.

**Fiches artiste/album Discogs : conception historique du 08/11/2026, réalisée en 1.8 ci-dessus**. Mémoriser durablement
le choix d’identité Discogs de l’artiste local ; proposer « Changer » séparément d’« Actualiser ». Accès compacts
visibles dès le haut des fiches, contenu Discogs sous les albums de l’artiste ou les pistes de l’album, chargé
automatiquement une fois l’identité connue. Comparer ancres et onglets dans une maquette avant réalisation.
État actuel et conception : `docs/features/decouverte-labels.md`. La maquette seule ne modifiait pas le site.
Affinements de la maquette : bio sous le nom, photo à côté, boutons compacts et symbole Discogs. Modèle proposé
documenté : `artist_discogs_links` (compte, bibliothèque, artiste local, identité Discogs, date du choix), séparé
du cache public existant ; schémas de données et d’application dans la fiche. Photos et bio à charger séparément :
le code antérieur ne reprenait que les visuels Wikipédia et conditionnait leur affichage à un texte de biographie.

**Correctif Sub Pop, 1.7.11 (08/11/2026, déployé et vérifié)** : la fiche sélectionnée était Sub Pop Records, société
de droits/licences, distincte du label Sub Pop selon les indications et liens Discogs. Le filtre d’édition rejetait
alors les disques et présentait une sélection « 0 sur 0 ». La page explique désormais cette distinction et propose
le label explicitement lié ; le serveur arrête l’analyse d’une fiche réservée à une société avant de parcourir
son catalogue. Aucun nom/identifiant Sub Pop dans le code applicatif, pas de fusion automatique des identités.
Projection d’identité versionnée pour les caches déjà présents ; profil brut et contacts non conservés.
Sélection vide expliquée sans compteur ni boutons inutilisables ; ancien aperçu retiré au lancement d’une analyse.
Validation Docker : 567 tests Python passent et les cinq parcours jsdom sont validés ; le PC a été rejoué isolément
après trois échecs sur les contrôles initiaux de connexion. Contrôle Chrome du passage société → label et des pistes.
API réelles : marqueur de société et lien Sub Pop vérifiés, catalogue du label préchargé (111 pages, 11 098 entrées).
Un tirage réel de quinze disques propose 28 pistes.
Déployé en production le 08/11/2026 : HTTPS sain, version publique 1.7.11, 187 fichiers applicatifs identiques aux
sources testées, ressources servies et routes protégées vérifiées, base intègre au schéma 15. Distinction société/label
et sélection Sub Pop de 28 pistes confirmées depuis le conteneur déployé, sans compte de bibliothèque utilisé.
Sauvegarde préalable code/configuration/base/image : `../pimedia-backups/pre-1.7.11-20261108T015242Z/` depuis le
projet distant. Les cookies de session sont conservés ; recharger la page pour charger le nouvel écran.
Fiche : `docs/features/decouverte-labels.md`.

**Découverte des labels et Discogs, 1.7.10 (08/11/2026, déployé et vérifié)** : deux modes depuis un label identifié :
tirage varié sans popularité (artistes, disques, décennies, sorties sans note incluses) et Top sourcé (note/votes de
l’édition Discogs représentative, ou auditeurs/écoutes de l’album Last.fm). Rééditions regroupées avant sélection ;
analyse progressive avec périmètre visible. Recherche locale prioritaire, choix explicite des versions YouTube,
écoute et enregistrement par les playlists mixtes existantes.
Discogs est proposé en premier sur les pages album et artiste : crédits d’une édition choisie, labels et musiciens
cliquables, membres/groupes, discographies illustrées avec correspondances locales. MusicBrainz reste en complément.
Services Discogs et Last.fm séparés, services de catalogue/crédits/sélection distincts, petits contrôleurs HTTP ;
SQL dans le dépôt. `DISCOGS_API_KEY` branchée à `WebConfig` et au conteneur, jeton strictement serveur.
Métadonnées publiques projetées, cache 24 h, aucune disponibilité de bibliothèque partagée ; schéma 15 inchangé.
API réelles vérifiées depuis Docker : Clivage Music (19 disques regroupés), notes/votes, découverte, premier lot du
Top puis classement complet des 19 disques, associations de sociétés écartées ; statistiques Last.fm et discographie
de Vitalic. Comparaison réelle : mêmes sept membres de Kyuss ; douze groupes
de Josh Homme chez Discogs contre neuf chez MusicBrainz, avec des liens propres à chacune. L’édition comparée de
« Dissidænce Episode 2 » a sept crédits chez Discogs et aucune relation de crédit chez MusicBrainz.
Validation finale : **562 tests Python et les cinq parcours jsdom passent** dans l’image reconstruite. Contrôle Chrome
en thèmes clair/sombre, nouveaux blocs sans débordement à 390 px. La barre du haut et le lecteur PC existants restent
peu adaptés à cette largeur ; pas de changement de ces composants dans cette livraison.
**Déployé sur le site de production le 08/11/2026** avec `deploy/pc/push.sh` : HTTPS et conteneur sains, version
publique 1.7.10, nouvelles routes authentifiées (401 sans session), JavaScript/CSS/textes servis vérifiés. Les 187
fichiers applicatifs du conteneur correspondent aux sources testées ; base au schéma 15, `quick_check` OK.
Clé Discogs ajoutée au `.env` serveur par SSH, sans affichage ; Last.fm déjà configuré. Depuis la production :
catalogue et notes Discogs, premier lot du Top, compteurs Last.fm, discographie et recherche des crédits validés.
Sauvegarde préalable du code, du `.env`, d’une copie cohérente de SQLite et de l’image précédente :
`../pimedia-backups/pre-1.7.10-20261107T233314Z/` depuis le dossier du projet distant (horodatage UTC).
Fiche complète : `docs/features/decouverte-labels.md`. Écoute audio YouTube réelle et parcours dans un navigateur
connecté à la bibliothèque de production encore à essayer.

**Crédits complets des albums corrigés, préparés en 1.7.9 et déployés avec la 1.7.10** : le filtre MusicBrainz
accepte aussi le crédit complet et ses noms d’usage (« Fennesz + Sakamoto », « Prodigy »), en conservant les
noms canoniques et le choix explicite de l’édition. Trois tests de régression ajoutés ; les 44 tests d’exploration
et d’architecture passent sur les sources refactorisées. Fiche : `docs/features/labels-et-collaborations.md`.

**Mutualisation des comparaisons de noms, préparée en 1.7.9 et déployée avec la 1.7.10** : une seule fonction
`shared.text.normalize` pour l’exploration MusicBrainz, les dossiers Pi et web, les pochettes, les genres et les
raccourcis. Casse, accents, ligatures et ponctuation suivent les mêmes règles ; les textes d’origine sont conservés.
`MusicMetadata` devient `MusicBrainzMetadata` pour nommer sa source. SQL conservé dans le dépôt et entités
MusicBrainz documentées. Les options des mix sont fournies par le serveur à la page ; les parcours utilisent la
profondeur demandée, et les décennies vont jusqu’à la décennie courante. `AGENTS.md` reprend les conventions et
demande explicitement une review de la structure et des duplications, en plus des bugs. Vérification : 531 tests
Python et le parcours jsdom PC passent dans l’image de test locale, sans réseau externe ; 86 tests d’exploration
et de mix repassent après les dernières corrections, ainsi que 56 tests unitaires et d’architecture. Aucun déploiement effectué.

**Revue de portabilité du 07/11/2026** : recherche de chemins personnels, hôtes privés et identifiants d'exemple dans
les 139 fichiers Python et 62 JavaScript de `src/`, plus les scripts de déploiement. Aucun autre chemin personnel
utilisé à l'exécution trouvé dans l'application. Ancien chemin local retiré de `REPRISE.md`, exemple de compte rendu
générique dans l'aide CLI. Règle étendue aux diagnostics temporaires dans `CONVENTIONS.md` ; contrôle des chaînes
Python exécutables ajouté à `tests/test_architecture.py` (documentation et commentaires exclus). Les chemins du
conteneur Pi correspondent à son utilisateur créé par l'image ; les paramètres de l'installation viennent de la
configuration. Les adresses historiques de production dans les notes d'exploitation sont conservées pour la reprise.
Reprise avec une autre IA : `docs/REPRISE.md` (message à coller, pièges à connaître).
**Ce que fait chaque fonctionnalité, ce qui existe et ce qui manque : `docs/features/`** (site web et Pi) ; **qui est partagé et ce que chaque déploiement embarque : `docs/architecture/`**. À tenir à jour avec le code.

**Pour reprendre** : le projet est dans `sub2/sources/` (le `.env`, caché par le Finder, est à côté de
`compose.yaml`). Tests : `docker compose run --rm tests` (tout, y compris jsdom). Site de test :
`docker compose up -d web` → https://pimedia.localhost (Traefik local, Subsonic = https://music.foos.fr, clé YouTube
réglée, Jamendo vide). Démo : `docker compose --profile demo up -d demo` → https://demo.pimedia.localhost.
Dépôt GitHub cloné sur ce poste le 07/11/2026. **Déployer** (site et Pi) : `docs/DEPLOIEMENT.md` (`bash deploy/pc/push.sh`, `bash deploy/pi/push.sh`).
**En production depuis le 27/10/2026 : https://music2.foos.fr** (music.foos.fr reste le Subsonic d'origine). Serveur :
compte `subsonic` (sans sudo ; clé SSH du Mac `~/.ssh/pimedia_ed25519`, accès rétabli et vérifié le 07/11/2026), code dans
`/home/subsonic/pimedia`, conteneur `pimedia-web-1` sur le réseau `subsonic_default` (compose de Subsonic à la racine du
home, conteneur `subsonic`), `SUBSONIC_URL=http://subsonic:4040`, vhost `/etc/apache2/sites-available/music2.foos.fr.conf`
(l'ancien vhost Navidrome `music2.foos.fr-le-ssl.conf` est désactivé, Navidrome arrêté). Mise à jour :
`bash deploy/pc/push.sh subsonic@music.foos.fr`.
**Prochaine étape conseillée** : la suite du point 3 (marque-pages, radios Internet), puis la mise en route de l'envoi de fichiers sur le serveur (groupe, `.env`, voir
`docs/DEPLOIEMENT.md`). Faits le 25/10/2026 : page Mix, radio et artistes similaires, file d'attente, playlists (dont
communautaires, glisser-déposer), scrobble et « Écouté en ce moment », envoi de fichiers dans Incoming.
**Incoming débloqué le 27/10/2026** : 551 dossiers d'artistes appartenaient à `root`, le rattrapage échouait sur le
premier (« Permission denied ») et abandonnait tout le passage. Rendus au site (`sudo find <MUSIC_DIR> -mindepth 1
-maxdepth 1 -type d ! -user 1001 -exec chown 1001:100 {} +`) ; ~85 albums rangés à 13h37, scan vérifié. Reste du code
à corriger : un album bloqué ne devrait pas arrêter les autres (Tâche 1 du plan ci-dessous).
**À venir : page « Rangement »** (administrateurs) : ce qui a été rangé et où, ce qui reste dans Incoming et pourquoi,
groupes en double à réunir (orthographe proche ou MusicBrainz, ex. `Osees` / `Thee Oh Sees` / `Thee Oh Sees _ Osees`).
Conception validée : `docs/superpowers/specs/2026-10-27-page-rangement-design.md` ; plan de construction prêt, à lancer
tel quel : `docs/superpowers/plans/2026-10-27-page-rangement.md`.
**Veille de l'ampli (Pi), corrigé le 25/10/2026, À VÉRIFIER SUR LE PI** : mpv (lecture haute fidélité) gardait son flux
ouvert vers le DAC en pause (« corked » mais ouvert) → l'ampli croyait qu'on écoutait. Maintenant `HifiPlayer.release_if_idle`
arrête mpv après 30 s de pause ou de file vide et le relance à la reprise (même seconde, même volume, titre suivant
re-préchargé). Mesure sur le Pi : `python3 diagnostic-ampli.py` (voir `docs/features/pi/veille-ampli-meteo.md`).
**Attention** : `docker compose run --rm tests` ne reconstruit pas l'image (le code y est copié) : lancer
`docker compose build tests` avant, sinon on teste l'ancien code. Idem `docker compose up -d --build web`.
Chemins de code ci-dessous : relatifs à `src/`.

**Profondeur des mix ajoutée le 07/11/2026 (1.7.8, déployée et vérifiée)** : le créateur du site propose 1, 2, 3 ou
4 niveaux d'artistes proches, au lieu du bouton 1 ou 4. Le choix (4 par défaut) fixe la profondeur maximale depuis
l'artiste de départ, pour l'écoute et la playlist. Le serveur valide `depth` ; les anciennes pages envoyant `wide`
restent compatibles. Radio de l'artiste et édition Pi inchangées. Fiche : `docs/features/mix-et-radios.md`.
Validation Docker finale avant déploiement : **525 tests Python et les cinq parcours jsdom passent** dans l'image
reconstruite. La chaîne de cinq artistes vérifie l'arrêt aux quatre profondeurs ; la page vérifie les choix exclusifs,
le lancement à 2 niveaux et la playlist à 3 niveaux.
Déployée sur `music2.foos.fr` le 07/11/2026 : copie ciblée des quatre fichiers applicatifs, reconstruction du seul
conteneur web. HTTPS sain, version publique 1.7.8, libellés disponibles et JavaScript servi identique au fichier testé.
Les quatre fichiers dans le conteneur sont identiques aux sources testées ; base au schéma 15, intégrité OK.
Sauvegarde préalable des quatre fichiers, de la base SQLite et de la référence de l'image 1.7.7 :
`/home/subsonic/pimedia-backups/pre-1.7.8-20261107T221218Z/`. Le parcours connecté contre le vrai Last.fm reste à essayer.

**Essai API Discogs du 07/11/2026** : `DISCOGS_API_KEY` présente dans le `.env` local et reconnue comme jeton
personnel. Treize lectures HTTP 200 : authentification, recherche et catalogues d'On-U Sound, Dischord Records et
Clivage Music, puis une édition de chaque label. Notes / nombre de votes, pistes et liens YouTube récupérés ; aucune
lecture vidéo ni sélection « Top » validée. Jeton et identité non affichés. État historique de cet essai :
l’intégration est désormais déployée et vérifiée en 1.7.10.
Détails et points à traiter (regroupement des éditions, conservation des données) : `docs/features/bibliotheque.md`.

**Lecture au survol des pochettes ajoutée le 07/11/2026 (1.7.7, déployée et vérifiée)** : petite flèche en haut
à gauche des pochettes, reprise de l'icône et du bouton lecture existants. Depuis l'accueil et les autres grilles,
la flèche lance l'album sans navigation ; le reste de la carte ouvre la fiche. Fiche : `docs/features/bibliotheque.md`.
Validation : 519 tests Python passent ; les cinq parcours jsdom passent, avec reprises isolées du PC (attente initiale
de connexion) et de la haute fidélité Pi (démarrage). Les contrôles des deux nouvelles fonctions passent.
Déployée sur `music2.foos.fr` : copie ciblée des cinq fichiers d'interface, reconstruction du seul conteneur web.
Santé HTTPS 200, version publique 1.7.7, JavaScript et CSS servis identiques aux sources testées, conteneur sain.
Aucun changement de schéma. Sauvegarde des cinq fichiers précédents et référence de l'image 1.7.5 :
`/home/subsonic/pimedia-backups/pre-1.7.7-20261107T181450Z/`. Le parcours connecté sur le vrai serveur reste à regarder.

**Radio de ce titre ajoutée le 07/11/2026 (1.7.6, livrée avec la 1.7.7)** : bouton d'ondes dans les listes de
morceaux Subsonic, avec le droit `stream`. Réutilise `/api/radio/song` : morceau choisi en premier, titres proches,
repli même style puis hasard si Last.fm ne propose rien. Titres d'ailleurs exclus. Bouton occupé pendant le chargement ;
en cas d'erreur, file et lecture conservées. Fiche : `docs/features/mix-et-radios.md`.
Validation Docker sur les sources courantes : 9 tests ciblés (radios et versions), syntaxe JavaScript et parcours
jsdom PC complet passent. Aucun changement de base ; livrée en production avec la 1.7.7, vérifiée ci-dessus.

**Accents et ponctuation des envois corrigés le 07/11/2026 (1.7.5)** : deux problèmes à l'extraction des ZIP :
le nettoyage remplaçait `$` par `_` (`Mon$rock` → `Mon_rock`) et un nom UTF-8 sans marqueur était lu en CP437
(`Na\u0301n Fiero` → `Na╠ün Fiero` → `Na_ün Fiero`). Les noms UTF-8 non déclarés sont maintenant reconnus quand
ils sont valides ; les anciens ZIP CP437, les accents combinés et la ponctuation sont conservés. La normalisation
reste réservée aux comparaisons de `layout.py`, qui garde le nom du dossier existant. Régression reproduite avec
l'ancien code ; 58 tests d'envoi, rangement et versions et le parcours jsdom PC passent dans Docker. Correctif
déployé sur `music2.foos.fr` (1.7.5), santé HTTP 200 et ZIP problématique vérifié dans un dossier temporaire du
conteneur de production. Dossier existant renommé en `BigDaddyChop, Mon$rock & Nán Fiero` : ses deux albums
(`Medalla`, `Medalla II`) et leurs 22 fichiers sont conservés à l'identique ; scan Subsonic lancé. Sauvegarde du
code précédent : `/home/subsonic/pimedia-accents-backup-20261107-4ljjbgz5` ; manifeste du renommage dans
`/data/accents-repair-20261107-4ljjbgz5.json`. Fiche : `docs/features/envoi-fichiers.md`.

## Contexte
- Raspberry Pi 4, écran tactile 7" 800×480, ampli Advance Paris A10 Classic en USB (son DAC).
- **Serveur de musique : Subsonic d'origine** (pas Navidrome). Tout passe par l'API Subsonic standard (1.16.1).
- Last.fm :
  - **global** = réglage du serveur Subsonic : alimente `getSimilarSongs2`, `getTopSongs`, `getArtistInfo2`
    (radios, artistes proches, titres populaires) ;
  - **par personne** = chacun relie son compte dans Subsonic, « Paramètres → Personnel » ; le site doit
    seulement envoyer `scrobble`.
- YouTube : **pas de clé par personne** (la clé ne change ni les résultats ni la pub : seulement le quota).
  Lecture YouTube : lecteur officiel ou fenêtre youtube.com. Tout les moyens sont bon pour réduire le quota **Recherche** : un moyen non officiel, sans clé ni quota (ex. ytmusicapi), est autorisé (décision du 27/10/2026).
- L'utilisateur veut : peu de questions, avancer seul, honnêteté sur ce qui n'est pas fait ou pas vérifié.

## Deux éditions, séparées (aucun `if serveur`)
1. **Pi** (un utilisateur) : `subsonic-web.py`, `pimedia/server/`, `pimedia/menu/` (menu Tk), `web/`.
   Déploiement : `python3 deploy/pi/build_archive.py` → `dist/` (install.sh pour un Pi neuf, deploy.sh pour les
   mises à jour, migration.sh). L'archive Pi n'embarque pas l'édition PC.
2. **PC** (plusieurs utilisateurs, souris/clavier) : `pimedia-web.py`, `pimedia/webapp/`, `web-pc/`.
   Données : `~/.local/share/pimedia-web/` (`.env` avec SUBSONIC_URL, `webapp.db`). Service, Apache et nginx : `deploy/pc/`.
   **Docker** (`compose.yaml`, images dans `docker/`) : `docker compose up -d web` (site sur 127.0.0.1:8200,
   données dans le volume `web-data`), `docker compose run --rm tests` (tous les tests),
   `docker compose --profile demo up demo` (bibliothèque inventée, port 8300).
   **Édition Pi en conteneur, pour l'essayer sur le Mac** (26/10/2026) : `docker compose --profile pi up -d --build pi`
   (vrai Subsonic : `SUBSONIC_URL`, `PI_SUBSONIC_USER`/`PI_SUBSONIC_PASS` du `.env`, port 8399, `https://pi.pimedia.localhost`)
   ou `--profile pi-demo up -d --build pi-demo` (faux Subsonic, port 8499). Image `docker/pi/` : l'archive de
   `build_archive.py` installée par `deploy.sh` au démarrage (mode `PI_MEDIA_SERVICE=direct`, sans systemd), vrai mpv
   avec sortie nulle ; `bash docker/pi/push.sh` répète une mise à jour. Page web seulement : ni menu Tk, ni écran,
   ni son, ni Bluetooth, ni AirPlay, ni bouton Éteindre. Détails : `docs/DEPLOIEMENT.md`.
   Réglages par machine dans `.env` (modèle `.env.example`). Test local : Traefik (`compose.traefik.yaml`,
   `https://pimedia.localhost`, vérifié : page, connexion, salon en temps réel). Prod : Apache → 127.0.0.1:port
   (`deploy/pc/apache-exemple.conf`, non vérifié).

## Édition PC : fait et testé
- Connexion avec son compte Subsonic (jeton seulement), sessions, CSRF, limitation des essais.
- Barre des artistes à gauche : fixe / au survol / masquée, largeur, filtre, index, artiste en cours.
- Accueil (derniers albums, mieux notés du site, albums commentés), artiste, album, recherche, favoris.
- Étoiles 1–5 **lues et écrites dans Subsonic** (rien en base locale, migration 3) : comme l'exige Subsonic d'origine,
  la note va sur le **dossier** de l'album (`parent` de ses titres ; album en plusieurs disques : dossier parent),
  `userRating` / `averageRating` (moyenne de tous les comptes) lus par `getMusicDirectory`. Mieux notés :
  `getAlbumList type=highest`. Cœur (`star`/`unstar`).
- Écoutes « Écouté N fois » (`playCount` des albums ID3), accueil « Les plus écoutés » (`frequent`).
- Page **Albums** (`/api/albums`, `/api/genres`) : Nouveaux (en premier, voulu), Plus écoutés, Mieux notés, Écoutés
  récemment, Au hasard, Favoris, Par décennie, Par genre (pastilles avec nombre d'albums), De A à Z ; 40 par page,
  « Afficher plus ». Présentation provisoire (pastilles) : à refaire plus tard en s'inspirant de Spotify/Deezer.
- **Droits Subsonic** (25/10/2026) : lus par `getUser` à la connexion puis à chaque page (`/api/me`, 0,1 s) ; un
  changement fait dans Subsonic s'applique sans se reconnecter, et si Subsonic ne répond pas on garde les derniers
  connus (colonne `users.roles`, migration 6). Appliqués côté serveur (`Guard.reader/writer(..., right=)`, erreur
  `auth.missing_right`) et côté page (`App.can`). `stream` : écouter ; `download` : **télécharger** un album (zip fait
  par Subsonic du dossier de l'album, `/api/download?album=`, bouton sur la page album) ou un titre
  (`/api/download?song=`, icône au survol de chaque ligne des listes de titres) ; `playlist` : créer/modifier/supprimer des playlists ;
  `comment` : étoiles et commentaires d'album (le salon reste libre) ; `admin` : modérer le salon. Réglages : liste
  « Votre compte Subsonic permet de… ». Réservés aux fonctions à venir : `coverArt` (pochettes et **tags ID3**),
  `upload` (envoi de fichiers), `share` (liens publics `createShare`), `settings` (lien Last.fm). Sans objet sur le
  site : `podcast`, `jukebox`, `videoConversion`. Vérifié sur music.foos.fr : droits lus, zip d'album reçu
  (« Made In Chicago.zip »). Pas vérifié : un compte non administrateur réel, un gros album complet derrière Traefik.
- Le chat (salon, commentaires) reste dans la base du site (`webapp.db`), volontairement séparé du chat Subsonic.
- Salon global temps réel (SSE) : réponses, @mentions + notification, réactions, modification, suppression
  (auteur ou admin Subsonic), partage d'album, recherche, mentions, non-lus, « écrit… », en ligne, anti-spam.
- Commentaires sous chaque album. Lecteur (file, raccourcis clavier), réglages par utilisateur, icônes SVG.
- Tests : `python3 -m unittest discover -s tests -t .` (458 OK le 27/10/2026 dans Docker, PyYAML requis : `requirements.txt`) ;
  tous les parcours jsdom : `python3 -m tests.run_e2e [chemin/jsdom]` (5 parcours OK, dont 52 contrôles PC).
  Le plus simple : `docker compose run --rm tests` (tout, avec Node et jsdom). `e2e_hifi` et `e2e_queue` (Pi)
  échouaient souvent sur machine chargée (« queue is not defined ») : ils attendaient 2,5 s fixes que la page soit
  chargée ; ils attendent maintenant qu'elle soit prête (15 s au plus).
- Captures : `python3 -m tests.demo_webapp` (bibliothèque inventée) + Playwright/Chromium.

## Édition PC : routes serveur (25/10/2026) — certaines ont maintenant leur interface (voir `docs/features/`)
Routes testées (unitaires + HTTP, `tests/test_webapp_music.py`, faux Subsonic complet `FakeSubsonicFull`) :
- Mix : `GET /api/mix?kind=random|favorites|discover|newest[&genre=]`, `GET /api/radio/song?id=`,
  `GET /api/radio/artist?id=&name=` (4 niveaux d'artistes proches), `GET /api/mix/genres` (styles regroupés),
  `POST /api/mix/build` (styles, décennies, artiste de départ, favoris, chronologique, nom proposé).
  Sans Last.fm : radio d'un titre → même style ; radio d'artiste → erreur `mix.no_lastfm`.
- Playlists : `GET /api/playlists`, `GET /api/playlist?id=`, `POST /api/playlist/create|add|remove|rename|delete|community`
  (`create` accepte `community`, `add` renvoie `{added}`). Communautaires : tables `community_playlists` et
  `playlist_additions` (migration 7).
- Pochette d'un album : `GET /api/cover/status`, `GET /api/cover/search`, `POST /api/cover/save` (droit `upload`, `LASTFM_API_KEY`, voir `features/pochettes.md`).
- Envoi de fichiers : `GET /api/upload/status`, `POST /api/upload?name=` (corps brut), `POST /api/upload/finish` (droit `upload`).
- Écoute : `POST /api/scrobble {id, submission}`, `GET /api/now-playing`, `GET /api/bookmarks`,
  `POST /api/bookmark/save|delete`, `GET /api/play-queue`, `POST /api/play-queue/save`.
- Photos : `GET /api/avatar?user=` (site, sinon Subsonic, sinon 404 → initiale), `GET /api/avatars`,
  `POST /api/avatar/upload` (300 Ko, PNG/JPEG/WebP vérifiés aux octets), `POST /api/avatar/delete`.
- Radios Internet : `GET /api/radios`, `GET /api/radios/stream?id=` (seules les adresses de la liste Subsonic).
- Titres populaires d'un artiste : `GET /api/artist/top?name=` (getTopSongs, Last.fm), gardé une heure ; section
  « Titres populaires » sur la page artiste (5, puis 10), chargée après la page. **Seule partie avec interface.**
- **Paroles** (avec interface) : `GET /api/lyrics?artist=&title=&album=&duration=`, directement LRCLIB (synchronisées)
  puis lyrics.ovh, **sans Subsonic** (décision : l'externe non essentiel ne passe pas par Subsonic), gardées un jour.
  Bouton micro du lecteur ou touche L : panneau à droite à la place du salon, ligne chantée en surbrillance au
  milieu ; paroles simples : défilement estimé. Vérifié contre le vrai LRCLIB depuis le conteneur.
- **Musique d'ailleurs** (avec interface) : Jamendo et YouTube, UNE clé par source dans le `.env` du site
  (`EXT_JAMENDO_ID`, `EXT_YOUTUBE_KEY`, `EXT_YOUTUBE_REGION`, passés par `compose.yaml`), jamais renvoyées à la page.
  Service du Pi réutilisé (`server/extmusic/`) : chaînes « Topic » d'abord, vidéos lisibles vérifiées, versions
  originales seulement. Routes : `GET /api/ext/status`, `GET /api/ext/search?src=&q=`, `POST /api/ext/alternative`,
  `POST /api/ext/unplayable`, `POST /api/ext/played`. Quota YouTube partagé (~100 recherches/jour) : YouTube
  proposé **seulement si Subsonic n'a ni titre ni album** pour la recherche, et seulement sur clic ; recherches
  gardées **90 jours en base** (migration 4, `ext_searches`), partagées entre tous ; 120 par personne et par heure.
  **Recherche par YouTube Music** (`ytmusicapi`, 27/10/2026) : sans quota ; repli sur l'API officielle limité à 20
  recherches par heure pour tout le site. Voir `docs/features/musique-ailleurs.md`.
- **Importer une playlist** (27/10/2026, demandé) : page `#/import` + guide `#/import/guide` ; lien Deezer, CSV
  (Spotify par Exportify, TuneMyMusic…), XML Apple Music, M3U, texte ; rapprochement par le texte avec `search3`
  (pas d'ISRC), introuvables cherchés sur YouTube Music, aperçu avec un choix par titre, playlist mixte créée dans
  l'ordre. **Pas essayé contre le vrai Subsonic.** Voir `docs/features/import-playlists.md`.
- **1.3 (28/10/2026)** : choix de la playlist dans un export de toute la bibliothèque Apple ; vidéos YouTube refusées
  (code 150, labels) : une seule autre version par titre, plus de cascade d'échecs. Voir les deux fiches.
  Vidéos (`youtube_videos`) : refus gardé avec le code d'erreur YouTube, réessayée après 90 jours ; lectures
  réussies comptées → en tête des résultats avec « déjà lue ici », et une lecture efface un refus. Page : section « Ailleurs » de la recherche ;
  moteur de lecture `engine.js` (audio ou lecteur officiel YouTube dans une petite fenêtre vidéo visible) ; vidéo
  refusée → autre version sûre, sinon « Ouvrir sur YouTube » et titre suivant. Politique de sécurité de la page :
  seuls youtube.com (script, cadre), i.ytimg.com et *.jamendo.com sont ajoutés. **Pas vérifié avec de vraies clés.**
- Erreurs précises renvoyées comme clés de texte (`mix.*`, `playlist.*`, `avatar.*`).
- Défauts trouvés par ces tests et corrigés : réponse Subsonic vide `{}` (sans Last.fm) transformée en titre
  fantôme « ? » ; styles sans titre proposés ; « jamais deux titres du même artiste à la suite » pas garanti.

## Reste à faire (dans l'ordre)
1. ~~Brancher les modules~~ et 2. ~~faux Subsonic complet + tests~~ : faits le 25/10/2026 (voir plus haut).
~~Barre des artistes vide~~ : **réglé le 25/10/2026**. Cause : `getArtists` met **34 s** à répondre sur
music.foos.fr (5 424 artistes ; calcul côté Subsonic, premier octet à 34 s, `getIndexes` 19 s, les autres appels
< 2 s) et le client coupait à 20 s → `subsonic.unreachable`. Correctif : délai par appel (`SLOW_TIMEOUT` = 180 s,
`pimedia/webapp/subsonic.py`) et **une liste pour tout le site** (`pimedia/webapp/artist_index.py`, table
`artist_indexes`, migration 5) : calculée une fois, gardée en base (survit aux redémarrages), servie à tous tout de
suite. Au démarrage du site puis toutes les 10 min, comparaison avec Subsonic par `getIndexes ifModifiedSince`
(0,1 s si rien n'a changé) ; après un scan, recalcul (34 s, en arrière-plan) et, si la liste a changé, événement
temps réel `artists` : les barres ouvertes se rechargent sans attente. Préchauffage avec un compte connu
(administrateur d'abord). Une liste par ensemble de dossiers de musique visibles (`getMusicFolders`) : un compte
limité par Subsonic à certains dossiers a la sienne. **Vérifié sur music.foos.fr** : liste prête 34 s après le
démarrage, pas recalculée au redémarrage suivant. Barre : « Chargement des artistes… » (seulement si rien en base),
« Réessayer » en cas d'échec, affichage paresseux par lettre (`IntersectionObserver`, tout d'un coup sans lui).
L'API Subsonic standard n'a pas de pagination pour `getArtists` : impossible de la charger par morceaux chez Subsonic.
(Depuis le 26/10/2026 la barre suit les dossiers : `getIndexes`, 19 s, même principe de liste gardée en base.)
3. Interface. **Fait le 25/10/2026** : page **Mix** (`#/mix`, `web-pc/static/js/mix.js`, lien dans le menu) avec
   4 mix rapides (au hasard, favoris, découverte, nouveautés) et le **créateur de mix du Pi** (artiste de départ
   cherché ou venu de la page artiste `#/mix/<id>`, styles avec nombre de titres, époques, 30/60/100 titres, favoris
   d'abord, proches de proches, chronologique ; « Lancer le mix », « Enregistrer en playlist » si droit `playlist`) ;
   page artiste : **« Radio de l'artiste »**, « Créer un mix à partir de cet artiste », section **« Artistes
   similaires »** (`GET /api/artist/similar?id=`, getArtistInfo2, gardé une heure, vide sans Last.fm). Vérifié sur
   music.foos.fr côté serveur (15 similaires de Depeche Mode en 0,7 s, 1 124 styles, mix de 30 titres en 5,6 s,
   radio de 100 titres en 6,1 s) ; interface testée dans jsdom seulement.
   **Playlists, fait le 25/10/2026** : onglets **Artistes | Playlists** dans la barre de gauche (`web-pc/static/js/playlists.js`,
   réglage `sidebar_tab`) ; sections Mes playlists / Communautaires / Partagées ; page `#/playlist/<id>` ; création
   (« + », nom + case Communautaire) ; **glisser-déposer** (`dnd.js`) d'un titre ou d'un album sur une playlist
   (ou sur « + » pour en créer une), l'onglet Playlists s'ouvre tout seul pendant le glissé ; bouton « Ajouter à une
   playlist » au survol de chaque titre. **Communautaire** : playlist Subsonic de son créateur, rendue publique ; quand
   un autre y ajoute, le site écrit avec le jeton du créateur (gardé à sa dernière connexion) et note qui a ajouté
   chaque titre (`community_playlists`, `playlist_additions`, migration 7) — Subsonic ne garde pas l'auteur. Un titre
   n'y est ajouté qu'une fois ; chacun ne retire que ce qu'il a ajouté, le créateur retire tout. Si le créateur
   change son mot de passe, les ajouts des autres sont refusés (`playlist.owner_unavailable`) jusqu'à sa reconnexion.
   Testé avec le faux Subsonic et jsdom, **pas vérifié contre le vrai Subsonic** (paramètre `public` de `updatePlaylist`).
   **Écoute, fait le 25/10/2026** : le lecteur signale chaque titre de Subsonic (`/api/scrobble`, « en cours » au
   démarrage, « écoutée » après la moitié du titre ou 4 min réellement écoutées, un saut en avant ne compte pas) ;
   section **Écouté en ce moment** en haut du panneau de droite, au-dessus du salon, comme dans Subsonic
   (`web-pc/static/js/listening.js`, `getNowPlaying`, relu toutes les 30 s) : chacun, soi-même en premier, avec la pochette.
   **Page « Mon compte », faite le 27/10/2026** (demandée) : photo de profil (image envoyée, **copie de Gravatar**, ou
   celle de Subsonic par `getAvatar`), affichage, droits, bouton vers les réglages Subsonic (Last.fm, mot de passe :
   `SUBSONIC_PUBLIC_URL`, **à ajouter au `.env` de prod**), import d'un lien YouTube/SoundCloud ; photos en haut, dans le
   salon et « Écouté en ce moment ». Réglages rapides (roue dentée) gardés. Voir `docs/features/comptes-et-droits.md`.
   Connexion aux comptes YouTube/SoundCloud : **pas faite** (OAuth, voir la fiche).
   **Reste** : page radios Internet, Marque-pages (reprendre à la position). Bouton « Radio de ce titre » ajouté en 1.7.6.
3 bis. **YouTube et Jamendo** : faits le 25/10/2026 (voir « Musique d'ailleurs » plus haut). **Favoris d'ailleurs et
   SoundCloud, faits le 26/10/2026** (demandés) : favoris par personne (`ext_favorites`, migration 12), ajout par cœur
   ou par **lien collé** (vidéo ou playlist YouTube publique/non répertoriée, titre SoundCloud par oEmbed sans clé),
   lecteur officiel SoundCloud ; **titres d'ailleurs dans les playlists Subsonic** (`playlist_ext_tracks`, migration 13) :
   décision de l'utilisateur, le site montre les deux mêlés, les applications Subsonic seulement les titres Subsonic
   (pas de faux fichiers dans la bibliothèque). Fiches : `docs/features/musique-ailleurs.md`, `playlists.md`.
   **Pas vérifié avec les vrais YouTube et SoundCloud.** Pas fait : « J'aime » privés (il faudrait relier le compte
   Google), playlists SoundCloud, fenêtre youtube.com avec compte à rebours comme sur le Pi (`web/static/js/ytpopup.js`).
3 bis bis. **Page « Nouveautés »** (27/10/2026, demandée) : `#/whatsnew`, explique aux utilisateurs, sur un ton léger,
   tout ce que le site fait en plus de Subsonic (fiche `docs/features/nouveautes.md`). À tenir à jour avec les fonctionnalités.
3 bis ter. **Page « Versions »** (27/10/2026, demandée) : `#/versions`, historique daté version par version, numéro
   `v1.1` et pastille à côté du titre du site ; à compléter à chaque version mineure ou majeure dans
   `src/i18n/versions.yaml` avant de déployer (fiche `docs/features/versions.md`). **Version 1.1 pas encore déployée**
   (avec le rangement qui ignore espaces et ponctuation : « A.A.Williams » = « A.A. Williams »).
3 ter. **Retours de test du 25/10/2026 (interface, à faire)** — s'inspirer de Spotify / Deezer :
   - salon : pouvoir le fermer ou régler sa largeur pour laisser plus de place aux albums ;
   - ~~lecteur agrandi au survol~~ et ~~file d'attente en bas~~ : **faits le 25/10/2026** (`web-pc/static/js/queue.js`).
     Survol du lecteur : bande album · année · genre · format · position ; la souris reste 0,7 s : file sur toute
     la largeur (comme Subsonic : titre, album, artiste, durée, genre, année, format, « N titres • durée »),
     « Vider la suite », « Annuler » (20 niveaux), glisser-déposer (poignée ⋮⋮) ou Alt+↑/↓, Entrée, Suppr.
     Fermeture : clic ailleurs, souris repartie au-dessus (0,6 s), Échap, bouton ☰. Testé dans jsdom seulement ;
   - album : bouton « Lire juste après » en plus de « Lire » et « Ajouter à la file » ;
   - ~~pochettes : petit bouton lecture au survol, en haut à gauche~~ : **fait en 1.7.7** depuis l'accueil,
     Albums, artiste, recherche et favoris ; le nom et le reste de la carte ouvrent toujours la fiche ;
   - thème sombre au choix dans les réglages (aujourd'hui il suit le système) ;
   - page Albums : présentation provisoire (pastilles) à revoir ;
   - ~~envoi de fichiers~~ : **fait le 25/10/2026**. L'API Subsonic n'a pas d'envoi : page `#/upload` (lien « Envoyer »,
     droit Subsonic `upload`), fichiers audio envoyés un par un (corps brut, 300 Mo au plus, mp3/flac/m4a/aac/ogg/opus/wav/aiff)
     puis `startScan`. **Revu le 26/10/2026** (décisions de l'utilisateur) : le site tourne sous l'utilisateur de Subsonic
     (`music`, `APP_UID`/`APP_GID`), `MUSIC_DIR` = racine de la musique (montée en écriture ; `datas/Music` en local) ; un
     zip est décompressé et chaque album `Artiste/Album/titre` (majuscule au début, disques `CD1`…) part **aussitôt** chez
     son artiste (retrouvé sans majuscules ni accents : un seul dossier par artiste), dossiers en trop ignorés ; le reste
     attend dans `Incoming` ; jamais d'écrasement ; rattrapage d'Incoming corrigé à la main (`INCOMING_WAIT_HOURS`) ;
     barres de progression par fichier et pour le lot ; proxy : bloc `/api/upload` (avant, 1 Mo bloquait tout). Fiche
     complète avec exemples : `docs/features/envoi-fichiers.md`. **Pas vérifié sur le vrai serveur.**
   - **Barre des artistes, page artiste et page album par dossiers : fait le 26/10/2026** (demandé par l'utilisateur) :
     `getIndexes` + `getMusicDirectory` au lieu de `getArtists`/`getArtist`/`getAlbum` ; identifiants de dossier préfixés
     `f` ; liens ID3 ramenés au dossier ; commentaires, notes, cœur d'album, téléchargement restent sur l'ID3 ; radio et
     mix par l'ID3 du premier titre ; `Incoming` caché ; plus de nombre d'albums dans la barre (réglage retiré) ;
     migration 8 (liste recalculée). Détail : `docs/features/bibliotheque.md`. **Pas vérifié sur le vrai Subsonic.**
   - Raccourci **Compilations** en haut de la barre des artistes (26/10/2026) : dossiers réglés par `SHORTCUT_FOLDERS`
     dans le `.env` (`docs/features/barre-gauche.md`).
3 quater. **Corriger les tags audio** : version 1.11 du 18/11/2026, déployée. Droit `coverArt`,
   saisie manuelle ou propositions MusicBrainz/Discogs, aperçu puis écriture Mutagen et scan Subsonic.
   Les dossiers restent inchangés et les tags restent dans les fichiers, sans catalogue SQL.
   Détail et vérifications restantes : `docs/features/tags-albums.md` et entrée en tête de ce document.
   **Actualité** (fait le 26/10/2026, voir `docs/features/actualite.md`) : page `#/news`, flux de webzines ajoutés par
   chacun et partagés, lus toutes les heures, articles gardés ; chacun décoche les flux qu'il ne veut pas voir (pour
   lui seul) ; « Dans la presse » sur la page artiste. Plus tard, éventuellement : recherche dans les archives des
   webzines (API WordPress) et Google Actualités.
4. Sauvegarde distante (demandée) : Forgejo à la maison + copie automatique vers Codeberg pour le code ;
   restic ou borg chiffré, chaque nuit, pour les données (`.env`, bases) — jamais sur Codeberg.
5. Plus tard : thème lu par la page web (variables CSS `--theme-*`), templates.
6. **À la fin (décidé le 27/10/2026) : fermer Subsonic au public.** Seul le site parle à Subsonic, en interne
   (`SUBSONIC_URL=http://subsonic:4040`). D'ici là, Subsonic reste public, deux adresses : `SUBSONIC_URL` interne et
   `SUBSONIC_PUBLIC_URL=https://music.foos.fr` (bouton « Ouvrir mes réglages Subsonic »). Avant de fermer :
   - **relais de l'API Subsonic par le site** (`/rest/...` relayé vers Subsonic) pour que les applis Subsonic du
     téléphone continuent de marcher, et pour une future API téléphone propre au site ;
   - **mot de passe dans le site** (`changePassword` de l'API, puis jeton du site mis à jour) ;
   - **Last.fm par personne** : l'API Subsonic ne permet pas de relier un compte Last.fm → soit l'admin le fait dans
     Subsonic, soit le site envoie lui-même les écoutes à Last.fm (clé du site, chacun autorise une fois) ;
   - `SUBSONIC_PUBLIC_URL` vide → aujourd'hui elle retombe sur `SUBSONIC_URL` (lien cassé si interne) : changer pour
     « vide = pas de bouton » (`config.py`, `controllers/profile.py`).

## Version 1.7.4 : membres visibles directement (07/11/2026)
- Demande utilisateur : supprimer le clic supplémentaire pour afficher les membres dans les participations.
  Après le choix de l'édition d'un album, les relations de chaque artiste principal se chargent directement.
  Le bouton par musicien pour ses autres groupes / projets reste dépliable. Aucun changement d'API ni de base.
- Parcours jsdom existant adapté à l'affichage automatique ; suites non relancées selon la demande utilisateur.
  Syntaxe JavaScript et historique valides. **1.7.4 déployée le 07/11/2026** : HTTPS et conteneur sains, version
  publique et JavaScript servi vérifiés (bouton intermédiaire absent). Le parcours connecté reste à regarder en
  production. Sauvegarde du code et de l'image précédents :
  `/home/subsonic/pimedia-backups/pre-1.7.4-20261107T141821Z/` ; pas de changement de base.

## Version 1.7.3 : membres et autres projets (07/11/2026)
- Décision utilisateur : cette livraison reste une évolution des labels / collaborations, donc **1.7.3** à la suite
  de 1.7.1 et 1.7.2. Le numéro 1.8, brièvement publié, est retiré de l'historique public. Les évolutions de cette
  fonctionnalité restent dans la série 1.7.x (règle ajoutée à CONVENTIONS.md et à la fiche Versions).
- Finition visuelle rapide demandée : cartes avec initiales en médaillon, hiérarchie des noms / dates, projets en
  pastilles, couleurs du thème, adaptation mobile et réduction des animations. Aucun appel réseau ni règle métier
  d'exploration ajouté pour cette finition. Contrôle de syntaxe / YAML uniquement ; pas de relance des suites de
  tests à la demande explicite de l'utilisateur. Les compteurs de tests ci-dessous concernent la version fonctionnelle
  précédant cette finition. **1.7.3 déployée et vérifiée le 07/11/2026** : historique public renuméroté (sans entrée
  1.8), fichiers visuels servis, HTTPS sain. Code et image précédents conservés dans
  `/home/subsonic/pimedia-backups/pre-1.7.3-20261107T111208Z/` ; pas de changement de base.
- Demande : suivre les musiciens d'un groupe vers les autres groupes où ils jouent (exemple public Kyuss).
- Ajouté : bloc sur la page artiste (choix explicite des homonymes) et dans les crédits d'album ; cartes des membres,
  périodes regroupées, bouton « Autres groupes et projets », liens vers les fiches musicales. Même présentation sur
  la fiche musicale du groupe. Relations personnelles exclues, composition toutes périodes distincte des crédits
  d'un album. Chargement au clic, un seul appel de relations par membre, cache et reprise 1.7.2 conservés.
- API authentifiée : `/api/explore/artists?name=`, `/api/explore/connections?id=`. Pas de nouvelle migration.
- Vérification de la source réelle : Kyuss a sept membres renseignés ; Josh Homme mène notamment à Queens of the
  Stone Age, Desert Sessions, Eagles of Death Metal, Them Crooked Vultures. Les homonymes de Kyuss sont conservés
  au choix. **511 tests Python passent**, dont 36 ciblés, et le nouveau parcours PC est validé. Les quatre parcours
  Pi passent également ; le préchargement haute fidélité a nécessité un rejeu isolé après son échec intermittent connu.
- Livraison fonctionnelle initiale brièvement numérotée **1.8**, déployée et vérifiée le 07/11/2026 avant sa
  renumérotation en **1.7.3** : HTTPS sain, conteneur sain, nouvelles routes authentifiées (401 sans session),
  intégrité de la base OK, schéma 15 inchangé.
  Depuis le conteneur, les sept membres de Kyuss et leurs liens musicaux ont été chargés en cache ; pour Josh Homme,
  huit autres groupes / projets sont référencés. Contrôle sur ces seules métadonnées publiques, sans compte ni jeton
  de production. Sauvegarde préalable : `/home/subsonic/pimedia-backups/pre-1.8-20261107T092702Z/`
  (code 1.7.2, référence de l'image et base SQLite vérifiée, schéma 15).

## Correctif 1.7.2 : interruptions MusicBrainz (07/11/2026)
- Signalement utilisateur : message d'indisponibilité dès l'ouverture des crédits. L'API répond aux sondes publiques,
  le site est sain ; le code ne tentait qu'un appel et un échec bloquait ensuite toutes les URL non présentes en cache
  pendant une minute. Ce défaut de gestion est corrigé ; aucune panne permanente de MusicBrainz n'est affirmée.
- Une reprise automatique bornée pour les erreurs temporaires, respect de `Retry-After`, délai limité à l'URL en
  échec, données de moins de 30 jours en secours avec un avertissement. Cache public uniquement, jamais de
  disponibilité de fichiers ou d'identité de compte partagée. Diagnostics limités au type d'entité et au statut HTTP.
- 30 tests ciblés passent, dont reprise 503, isolement des URL, `Retry-After`, âge du cache, panne HTTP et indicateur
  de données anciennes. **505 tests Python et les cinq parcours jsdom passent** dans l'image reconstruite.
- **Version 1.7.2 déployée et vérifiée le 07/11/2026** : HTTPS sain, version publique 1.7.2, conteneur sain,
  intégrité de la base OK. Les métadonnées publiques fournies pour Vitalic / Dissidaence Episode 2 ont été chargées
  dans le cache persistant de production : édition et crédits, catalogue Clivage Music (25 éditions, première page),
  fiche Vitalic (45 sorties et participations chargées). Aucun compte, jeton ni fichier de la bibliothèque utilisé
  pour ce préchargement. Sauvegarde préalable :
  `/home/subsonic/pimedia-backups/pre-1.7.2-20261107T012921Z/` (code 1.7.1, référence de l'image, base SQLite
  dont l'intégrité est vérifiée ; schéma 15, inchangé par le correctif).

## Correctif 1.7.1 : ligatures des titres et artistes (07/11/2026)
- Signalement utilisateur : « Dissidaence Episode 2 » de Vitalic affichait « Aucune édition trouvée ».
  Reproduction avec l'API publique : elle renvoie « Dissidænce Episode 2 », ensuite écarté par notre filtre parce
  que NFKD ne transforme pas `æ` en `ae`.
- Correction limitée aux métadonnées de l'exploration : `æ` / `ae`, `œ` / `oe` reconnus comme équivalents, y compris
  dans les résultats locaux. Aucun changement des règles de rangement ou des fichiers. L'épisode 1 et le coffret
  « 1 & 2 » restent exclus. Trois tests de non-régression ajoutés (unitaires et HTTP).
- Version 1.7.1 ajoutée à l'historique. **497 tests Python et les cinq parcours jsdom passent** dans l'image
  reconstruite. Cas réel vérifié avec les seules métadonnées fournies : édition retrouvée, label Clivage Music.
- Sauvegarde préalable de la 1.7 : `/home/subsonic/pimedia-backups/pre-1.7.1-20261107T011416Z/` (code, image,
  base SQLite dont l'intégrité est vérifiée, schéma 15).
- **Version 1.7.1 déployée et vérifiée en production le 07/11/2026** : HTTPS sain, version publique 1.7.1,
  conteneur sain, base au schéma 15 et intégrité OK. Depuis le conteneur, le titre et l'artiste fournis retrouvent
  l'édition « Dissidænce Episode 2 » et le label Clivage Music, sans utiliser de compte ni de jeton de production.

## Labels et collaborations (07/11/2026, version 1.7)
- Implémenté côté PC : depuis l'album, choix explicite d'une édition MusicBrainz, labels et crédits cliquables,
  catalogue d'un label, sorties et participations d'une personne, membres et groupes liés, recherche des disques
  dans la bibliothèque avec le compte courant. Cache SQLite partagé pour les seules métadonnées publiques,
  migration 15 ; régulation commune des appels MusicBrainz, erreurs et reprises sans bloquer les titres locaux.
- Aucun compte ni clé supplémentaire nécessaire pour MusicBrainz. Discogs est désormais branché dans la 1.7.10.
- Vérification Docker finale : **494 tests Python OK**, parcours PC et les quatre parcours Pi validés ; le parcours
  Pi haute fidélité a eu un échec intermittent de préchargement, puis est passé entièrement au rejeu isolé.
- **Version 1.7 déployée en production le 07/11/2026** : https://music2.foos.fr. Accès SSH rétabli avec
  `~/.ssh/pimedia_ed25519`. Code 1.6, base SQLite (schéma 14, intégrité vérifiée) et référence de l'image sauvegardés
  dans `/home/subsonic/pimedia-backups/pre-1.7-20261107T010615Z/` avant la mise à jour.
- Contrôles après déploiement : conteneur sain, base au schéma **15**, `quick_check` OK, HTTPS `/health` OK,
  `/api/versions` annonce **1.7**, nouveau module JS servi, routes d'exploration protégées (401 sans session),
  aucune trace d'exception au démarrage. Depuis le conteneur de production, exemple public fixe ABBA / Arrival :
  33 éditions, 49 crédits et catalogue Atlantic (25 éditions) chargés. Aucun jeton de compte de production utilisé
  pour ce contrôle ; pas de vérification dans un vrai navigateur connecté à la bibliothèque.
- Tests unitaires, HTTP et parcours jsdom ajoutés. Essai réel depuis le poste : 33 éditions d'Arrival / ABBA, crédits,
  membres et sorties chargés ; catalogue du label Polar validé (25 éditions). API intermittente (503 rencontrés).
  Pas encore essayé dans un vrai navigateur contre la production.
  Détails et limites : `docs/features/labels-et-collaborations.md`.
- Le plan historique de la page Rangement réserve les migrations 15–17 : la 15 est désormais utilisée ici ;
  renuméroter ses migrations à la suite du schéma en vigueur lors de son implémentation.

## Discogs sur la page artiste : intégré en 1.7.10
Demande du 07/11/2026 réalisée : bouton ouvrant la discographie dans le site, identité au choix, pochettes, années,
formats et participations, rééditions regroupées et repères de bibliothèque. Les membres, groupes et crédits
d’album permettent de poursuivre l’exploration dans Discogs. Fiche : `docs/features/decouverte-labels.md`.
La couverture dépend des contributions à Discogs ; pas de garantie d’exhaustivité. Déployé en production le 08/11/2026.

## Décisions (25/10/2026)
- Le Pi est à part (local, à la maison) : on n'y touche pas, pas de socle commun à construire pour l'instant.
- Le site PC lit tout depuis Subsonic (notes, écoutes, favoris, playlists, marque-pages) ; seuls le chat, les
  comptes du site et les réglages sont dans `webapp.db`. Mixes calculés par le serveur du site (mêmes pour tous).
- Interface : s'inspirer de Spotify/Deezer plutôt que de l'interface Subsonic.
- **Code commun** : `src/pimedia/shared/` contient les classes pures utilisées par les deux éditions (pour l'instant
  `external.py` : paroles, MusicBrainz, Wikipédia, anecdotes). Règle vérifiée par `tests/test_architecture.py` :
  `shared` n'importe ni le Pi ni le site, le Pi n'importe jamais le site. Pas de dépôt séparé (inutile tant que
  tout est dans le même dépôt). À déplacer ensuite dans `shared` : client Subsonic (deux versions aujourd'hui),
  serveur HTTP (`server/transport.py`, `webfiles.py`, encore importés par le site depuis le Pi), entités communes.
- Proposé, pas tranché : ranger l'édition PC en couches hexagonales (domain / application / infrastructure /
  interfaces).

## Non vérifié sur le vrai matériel / vrai serveur
Barre des artistes paresseuse avec 5 424 artistes dans un vrai navigateur (testée seulement dans jsdom).
**À tester sur music.foos.fr** (Subsonic 1.16.1 confirmé par `ping`) : notes posées sur le dossier de l'album et
moyenne relue ; album en plusieurs disques ; « Mieux notés » (`highest`) relié aux albums ID3 par le premier titre du
dossier ; écoutes ; listes par décennie et par genre.
Édition PC contre le vrai Subsonic ; nouveau menu Tk sur le Pi ; install.sh sur un Pi neuf ; bouton Éteindre ;
AirPlay (sortie PulseAudio) ; mpv sur le Pi.

Analyse acoustique expérimentale pour les administrateurs, développée localement le 17/12/2026. Voir [fonctionnement et limites](features/analyse-acoustique.md).

Analyse acoustique 1.53 : profil temporel et échantillonnage lié à la durée, contribution rapide des
navigateurs connectés avec suspension locale, mix acoustique pondéré. Les signatures anciennes sont
archivées par la migration 38 ; la file commune calcule les nouvelles signatures.

Version 1.53.1 publiée le 19/12/2026 : contribution automatique active aussi sur Analyse. HTTPS sain, schéma 38, aucune clé étrangère orpheline, 19 335 anciens titres archivés et 5 nouveaux profils / 116 passages au contrôle.

Version 1.54 : réutilisation des vecteurs de la version précédente pour la recherche et les mix pendant le recalcul des profils temporels. Le mix direct privilégie le genre musical et l’esthétique sonore.

Version 1.55 : compteurs de contribution par navigateur depuis les passages validés, fenêtre de
débit de 60 secondes et activité de 120 secondes. Migration 39 additive, sans changement des signatures.

Version 1.56 : cumul acoustique dédupliqué, distinction entre signatures utilisables, profils enrichis,
premières analyses et enrichissements en attente, échecs séparés. Priorité aux titres jamais analysés,
puis aux enrichissements par durée croissante. Aucun changement de schéma.

Analyse 1.56 : schéma 40, données acoustiques par passage (vecteur, 50 tags estimés, spectre mel,
classes de hauteur, enveloppe et mesures temporelles). Reprise détaillée indépendante des anciens
profils, priorité aux titres jamais analysés. Source audio dédiée sans comptage d'écoute ; accès
Subsonic download ou fichier autorisé via getSong pour les comptes stream sans téléchargement.
La page expose la place disponible sur le volume SQLite et suspend les contributions sous la réserve de 4 Gio.

Correctifs de revue 1.56.2 : route v4 commune, réconciliation des titres à la fin de chaque inventaire
(schéma 41, profils conservés) et mix complété après refus Subsonic.

Correctifs de revue 1.56.3 : projections du dépôt typées, classement paginé à mémoire bornée,
familles de genres normalisés et paires résilientes à la disparition de titres.

Version 1.56 publiée le 19/12/2026 : sauvegarde `../pimedia-backups/pre-1.56-20261219T232204Z/`,
version HTTPS et santé vérifiées, schéma 40, contrôle des clés étrangères vide. 19 335 signatures
anciennes, 11 376 profils de construction et 19 375 titres analysés au moins une fois au contrôle.
Volume SQLite : 12,78 Gio libres, réserve de 4 Gio. L'export historique fonctionne en lecture seule.
Aucun passage détaillé validé au premier contrôle ; une actualisation des navigateurs est nécessaire
pour utiliser la nouvelle route v4.

Version 1.57 : lien Même ambiance dans le lecteur et icône visible par titre. Mix rapide de sonorités
et genre proches, sans le titre de départ ni son artiste, minimum cosinus 0,8. Mix pondéré conservé.
Tests ciblés acoustiques et parcours lecteur/titres verts. Aucun changement de schéma.

Version 1.57.1 : l'onglet Écoutés récemment agrège les écoutes confirmées de tous les comptes PiMedia,
sans les anciennes lectures techniques de Subsonic. Pagination par curseur et cartes dédupliquées.
L'accueil personnel reste privé. Aucun changement de schéma ni correction des compteurs Subsonic.

Version 1.58 : message de contribution à l'analyse acoustique sur l'accueil, fermable par compte
et navigateur. Aucun changement de schéma ni du fonctionnement de la contribution.
Version 1.59 : texte d'accueil précisant les mix envisagés et l'objectif de couvrir toute la bibliothèque.
Version 1.59.1 : l’encart d’accueil indique le bouton Même ambiance dans le lecteur et illustre son
icône dans les listes de titres, avec un aperçu de la couverture de l'analyse au lancement.
Version 1.59.2 : l'encart d'accueil garde un en-tête visible, même replié. Les anciennes fermetures
sont reprises comme état replié, avec possibilité de déplier sans recharger la page.
Version 1.59.3 : le message est déplié par défaut à chaque arrivée sur l’accueil ; le repli est local à la visite.
Version 1.59.4 : présentation aérée du message de contribution en paragraphes distincts.

### 1.67 — Contribution acoustique serveur

Un conteneur facultatif `acoustic-contributor` exécute le même calcul MusiCNN V4 que les
navigateurs, un titre à la fois, via la file et les réservations existantes. CPU Docker limité
à 0,50 par défaut, configurable ; extraction PCM locale au site. Une clé de service limitée
aux trois routes de contribution associe le travail au compte existant ; débit « Serveur Subsonic »
affiché séparément. Activation documentée dans
`docs/DEPLOIEMENT.md`. Aucun changement de schéma ni de format de signature.

# Analyse acoustique du site · 1.56

En 1.65.1, la contribution automatique se met en pause dans l'onglet qui lit de la musique et
reprend après la pause du lecteur. Les analyses de préparation du mix restent possibles pendant
l'écoute lorsque le flux est stable et suffisamment mis en mémoire tampon. Elles sont suspendues
en cas d'attente, de changement de morceau ou à l'approche d'un fondu. Les passages validés restent
enregistrés et les réservations interrompues sont libérées.

En 1.65, la demande d'un mix progressif peut réserver en priorité le titre de référence lorsqu'il
possède une signature simple mais qu'une mesure d'intensité ou de pulsation est indisponible. Le
navigateur reçoit au plus trois passages successifs de cinq secondes via `/api/acoustic/audio`
(paramètre `sample`, réservé au compte et au passage courant). MusiCNN calcule les mesures dans
le navigateur et chaque passage est enregistré dans la base normale. La réservation est relâchée
après le dernier passage demandé, sans perdre l'état d'accumulation ni déclarer l'analyse terminée.
Le travail de fond reprend et pourra terminer ce profil ultérieurement.

En 1.64, les extraits déjà analysés servent aussi à guider les points d'entrée des fondus. Le
worker de transition du navigateur calcule l'enveloppe et la pulsation des clips PCM autorisés,
sans charger un deuxième modèle MusiCNN. Il commence par deux fenêtres de 12 secondes et peut
prolonger l'examen autour du passage de référence retenu, jusqu'à une minute. Cette préparation
ne modifie ni les données V4 ni les compteurs d'écoute ou de contribution.

Depuis la 1.63, l'accueil affiche un classement des cinq comptes ayant terminé le plus d'analyses
approfondies. Le dépôt acoustique regroupe les titres détaillés terminés par le compte relevé dans
la réservation du dernier passage (y compris les analyses précédentes dont le compte est connu).
Le compteur anonyme par navigateur de la page d'analyse reste disponible. Aucun changement de schéma.

Dans **Mon compte → Analyse acoustique**, chaque administrateur peut contribuer depuis son navigateur. La finalité est la découverte à partir d’un morceau d’exemple. L’analyse se fait en silence et peut être lancée sur plusieurs ordinateurs. Le modèle est chargé au lancement. Aucun client à installer. Chaque lancement traite un lot configurable de 30 titres par défaut, puis s’arrête. Une barre locale montre les titres traités du lot. Les deux débits locaux sont calculés depuis son lancement sur les passages et titres validés, avec une minute minimale pour stabiliser le départ.

## Ordre et progression

Le site inventorie les albums et leurs pistes via Subsonic. Pendant l’inventaire, un traitement indépendant continue de repérer les albums. Les navigateurs commencent immédiatement sur les titres disponibles et classent les titres déjà repérés par leur compteur Subsonic d’écoutes décroissant, tous auditeurs confondus sur le serveur d’origine. À égalité, les premières analyses puis les enrichissements courts sont prioritaires. La page montre la file paginée, les titres terminés et les échecs. Le réexamen actualise l’inventaire et les priorités.

Chaque navigateur réserve un titre dans SQLite. Il prélève cinq secondes au début de tranches adaptées à la durée, avec un dernier passage raccourci si nécessaire. Dix minutes donnent quarante passages, soit deux cents secondes d’audio. Le lecteur conserve le flux du titre et se déplace entre les passages. Les octets réellement transférés dépendent du format, du tampon et des requêtes Range prises en charge par Subsonic.

Chaque passage validé enregistre son index et la somme intermédiaire et renouvelle la réservation. Après fermeture ou perte du réseau, le titre redevient disponible au bout de cinq minutes. Un résultat tardif ou envoyé deux fois ne compte qu’une fois. L’estimation après inventaire utilise les passages restants et le débit collectif observé depuis les premiers résultats, sur cinq minutes au plus. Une veille, un changement de nombre de machines ou de réseau la fait varier.

## Modèle et comparaison

Le worker utilise **MSD MusiCNN v1**, modèle musical du MTG de 2020 entraîné à reconnaître des tags. Le signal mono à 16 kHz est transformé en spectrogramme mel à 96 bandes. Des fenêtres d’environ trois secondes recouvrent tout le passage. La couche dense interne fournit 200 valeurs par fenêtre. Le navigateur en prend la moyenne sur le passage. Le serveur normalise chaque vecteur puis le pondère par la durée du passage. En fin de titre il normalise la somme et la quantifie à 200 octets. SQLite conserve la signature et les informations de file. La recherche classe les voisins par distance euclidienne entre signatures finales.

Les poids originaux occupent 3 148 708 octets et sont sous CC BY-NC-SA 4.0. TensorFlow.js 3.21.0, sous Apache 2.0, est livré avec les poids dans static/acoustic. En mode rapide, le navigateur peut télécharger et décoder un titre entier pour parcourir les passages plus vite que la lecture. Limites de 64 Mio et 20 minutes, puis retour au prélèvement par flux. Le mode accéléré essaie WebGL dans le worker et utilise le CPU si le navigateur refuse ce moteur. [Modèles du MTG](https://essentia.upf.edu/models.html)

## Essayer à l’écoute

Chercher un titre déjà analysé ou laisser le champ vide pour obtenir des exemples, puis demander ses voisins. On peut écouter la référence et les propositions. L’artiste de départ est exclu par défaut. « Même esthétique, autre genre » conserve le classement acoustique et exige deux genres renseignés et différents après normalisation. La qualité des tags de genre affecte ce filtre. Un afrobeat pourrait partager la pulsation hypnotique de *Mother Sky* de Can. La pertinence de ce rapprochement reste à juger à l’écoute.

Deux profils d’analyse différents demandent des index compatibles ou un recalcul. Les anciennes signatures à extrait central restent hors recherche jusqu’au recalcul. Tests ciblés dans test_acoustic.py, test_acoustic_sampling.py et e2e_acoustic.js.

Les similarités découvertes proposent jusqu’à cinq paires parmi 100 titres analysés, artistes différents, genres différents prioritaires. Le score est le cosinus des signatures, exprimé en pourcentage. Les exemples sont chargés à l’ouverture et sur demande.

## Version 1.53 — construction, contribution et mix

La file SQLite reste unique. Les signatures 1.52 et leur progression sont conservées dans `acoustic_legacy` ;
les titres sont remis en attente pour la version 3. Depuis la 1.54, les deux générations de signatures MusiCNN restent accessibles : la signature enrichie est utilisée dès qu’elle existe, sinon la précédente sert à la recherche acoustique. La construction nécessite le nouveau profil. La durée fixe des extraits est de cinq secondes, avec
un intervalle de 30 s jusqu’à 3 min, 20 s jusqu’à 6 min, 15 s jusqu’à 10 min et 10 s au-delà. Une dernière
tranche incomplète peut être plus courte. Le serveur fixe l'intervalle et conserve la somme intermédiaire.
Le modèle MusiCNN estime l'esthétique sonore. La construction combine similarité entre extraits consécutifs,
variation de texture (premier/dernier et transitions), tendance du niveau d'énergie, dynamique, périodicité
de l'enveloppe et stabilité du rythme. Ce sont des estimations acoustiques, pas une transcription musicale.

Les comptes ayant le droit Subsonic de lecture contribuent automatiquement en mode rapide, avec un avis
visible et une commande de suspension locale dans le menu du compte. Une tâche par navigateur ; le lecteur
automatique utilise le décodage hors ligne sans jouer de son. Les fichiers dépassant le budget du mode
rapide ou non décodables sont remis en attente. L’administration peut consulter la progression de la contribution automatique sur la page Analyse ou lancer un lot manuel qui prend le relais.
L’inventaire reprend sur un nouveau scan Subsonic (ou chaque jour sans statistiques). Les réservations sont
liées au compte et restent valables cinq minutes. Les autres droits administratifs restent réservés aux admins.

Dans Mix, le mix expérimental propose trois pondérations de 0 à 5. Genre : tag normalisé et famille de
genre existante ; esthétique : cosinus des signatures ; construction : distance des descripteurs temporels.
Le bouton d’un morceau favorise le genre (4/5) et l’esthétique (5/5), sans poids de construction. Le mix expérimental privilégie les profils complets, puis utilise les axes disponibles pour compléter la sélection si nécessaire ; le site indique cette situation. Le résultat ouvre la file du lecteur et peut être
enregistré par la commande existante. Le titre de départ doit avoir été analysé ; le critère construction seul nécessite le profil enrichi.

Tests : `test_acoustic_v3.py` (intervalles, structure, pondération, migration et propriétaire), parcours
`e2e_acoustic_mix.js`, `e2e_acoustic_auto.js`, et tests acoustiques existants.

## Contribution en direct (1.55)

Le tableau présente les navigateurs qui ont enregistré au moins un passage dans les deux dernières
minutes, leur nombre de titres et de passages validés pendant les 60 dernières secondes et le total
global. L'identifiant aléatoire du navigateur est partagé entre ses onglets via le stockage local.
Deux navigateurs sur une même machine peuvent donc compter séparément. Les clients de versions
précédentes alimentent le débit global à partir de la migration, avec des passages non identifiés
jusqu'à leur actualisation. Les données de débit expirent automatiquement ; seules les validations
acceptées par SQLite sont comptées, y compris en cas de reprise, sans doubler une retransmission.

## Progression et priorité (1.56)

Le total des titres analysés compte une seule signature par identifiant, y compris les signatures
archivées dont le titre attend encore son repérage. Le compteur utilisable est limité aux titres
repérés dans l'inventaire. La barre représente les analyses détaillées terminées ; le nombre de profils acoustiques enrichis des générations précédentes reste visible. Le reste à traiter
est ventilé entre premières analyses et enrichissements de signatures précédentes, avec les échecs
à réessayer à part. Pendant l'inventaire, ce reste est provisoire et le total estimé provient de Subsonic.
Depuis la 1.66, toutes les analyses approfondies en attente sont classées par nombre d'écoutes
décroissant. À égalité, les premières signatures passent avant les enrichissements, puis les enrichissements les plus courts.
Le profil temporel nécessite des
passages successifs : les vecteurs anciens restent disponibles pour les autres axes.
Tests : `test_acoustic_legacy.py` et `e2e_acoustic.js`.

## Données détaillées par passage (1.56, schéma 40)

Chaque identifiant Subsonic conserve son profil global, utilisable jusqu'à la fin d'un enrichissement.
La file privilégie les titres les plus écoutés, y compris les signatures à enrichir. Les profils
précédents et les points de reprise 1.53 sont conservés par la migration. Les nouveaux points de reprise
sont indépendants et les écritures des passages sont protégées par le jeton et l'index dans la même
transaction SQLite. Les navigateurs doivent actualiser la page pour passer à `/api/acoustic/v4/`.

`acoustic_passages` conserve pour chaque position en secondes et durée : 200 valeurs MusiCNN,
50 scores de tags (`TAG_LABELS` dans `acoustic/details.py` dans l'ordre officiel du modèle), les trois
mesures temporelles, la moyenne et variance de chacun des 96 canaux mel, 12 classes de hauteur (do à si)
et les niveaux RMS toutes les 20 ms. Les valeurs sont conservées en float32 little-endian. Les scores
d'ambiance (dont sad, happy, mellow et chillout) sont des estimations et les chromas permettent
d'étudier l'harmonie sans constituer une transcription. Source des classes :
[MSD MusiCNN v1](https://essentia.upf.edu/models/autotagging/msd/msd-musicnn-1.json).
Les mesures ne conservent pas le signal audio brut ni le spectrogramme complet. Les nouveaux critères
pourront être calculés à partir des données disponibles ; un descripteur nécessitant le signal absent
pourra appeler une analyse complémentaire. Les radios par humeur et autres usages restent à développer.

L'accès audio d'analyse utilise `/api/acoustic/audio` et vérifie la réservation et le compte. Avec le droit
de téléchargement, il utilise l'API Subsonic `download`. Pour les requêtes Range ignorées par Subsonic
et pour les comptes autorisés à lire sans ce droit, il utilise un accès en lecture au fichier audio résolu
par `getSong` sous leur identité et
validé sous la racine musicale configurée. Aucun appel à `stream` ou `scrobble` pendant la contribution.
Les écoutes volontaires des exemples et du lecteur restent des écoutes. Les compteurs Subsonic passés
ne sont pas modifiés ; le nombre de passages ne suffit pas à retrouver les écoutes artificielles.
Tests : `test_acoustic_details.py`, `e2e_acoustic_worker.js` (vrai modèle), parcours et tests précédents.

La page affiche l'espace libre et la taille de la base (WAL compris). Une réserve de 4 Gio sur le volume
SQLite suspend les nouvelles analyses et libère proprement les réservations en cours, sans perdre les
passages validés. La contribution peut reprendre lorsque l'espace est à nouveau suffisant.

Pour préparer un audit, `python -m pimedia.webapp.acoustic.audit /chemin/vers/webapp.db` exporte un CSV
par identifiant avec le compteur du dernier inventaire et les passages des trois générations séparés.
Ce rapport est en lecture seule et ne calcule pas de soustraction automatique : le nombre de connexions
stream ayant incrémenté le compteur n'a pas été conservé.

## Correctifs 1.56.2

Les contributions manuelles et automatiques utilisent la même demande de tâche v4. L’inventaire
conserve le catalogue actif pendant le parcours, puis retire les titres absents de la bibliothèque
à la fin du scan (migration 41). Les profils et passages restent archivés, y compris si un titre
revient plus tard. Le classement du mix continue jusqu’à la taille maximale parmi les titres accessibles.
Les tests de régression sont dans `test_acoustic_legacy.py`, `e2e_acoustic.js` et `e2e_acoustic_auto.js`.

En 1.56.3, le classement lit les profils par pages de taille bornée et complète le mix après les refus.
Les familles communes reconnaissent aussi les clés de genre déjà normalisées, et une paire dont un
titre a disparu est ignorée. Les projections du dépôt sont typées avant le service.

## Même ambiance (1.57)

Le lien visible dans le lecteur et le raccourci des listes créent un mix fondé sur la signature
MusiCNN et le genre, à partir de titres d'autres artistes uniquement. Le titre de départ doit
avoir une signature disponible. Les candidats doivent atteindre un cosinus de 0,8 et la file
peut être enregistrée en playlist. Les nouveaux scores d'humeur détaillés restent destinés aux
futurs filtres d'ambiance explicites ; ils ne sont pas requis pour ce mix.

## Invitation sur l'accueil (1.58)

Un encart explique les objectifs de l'analyse et invite les comptes autorisés à écouter à laisser
PiMedia ouvert. Il est fermable sur ordinateur et mobile ; sa fermeture est mémorisée dans le
navigateur pour ce compte, indépendamment de la contribution automatique. La commande de suspension
reste dans le menu du compte.
Le message 1.59.1 montre aussi le raccourci Même ambiance sous le titre du lecteur et son icône
musicale dans les listes, utilisables avec la couverture des signatures déjà disponibles.
Depuis la 1.59.2, la commande replie le contenu et conserve le titre visible. Les comptes qui avaient
fermé l’encart retrouvent ainsi le message replié et peuvent le déplier.
Depuis la 1.59.3, le message est déplié à chaque arrivée sur l'accueil. Le repli ne vaut que pour la
visite en cours.

## Fonctions de composition des mix (1.60)

Le module `acoustic/maths.py` centralise les distances de signature, interpolation sphérique (SLERP),
transport de distributions spectrales, entropie spectrale, divergence de Jensen-Shannon, variation spectrale,
comparaison de séquences par DTW, estimation de pulsation par autocorrélation des attaques RMS,
phase et percussivité estimées. Les mesures sont indépendantes du genre et leurs seuils/coefficients
sont définis dans les profils serveur (`acoustic/presets.py`).

`acoustic/mix_profiles.py` transforme jusqu'à trois passages disponibles par titre en mesures de répétition,
énergie, graves, pulsation, spectre, chroma, scores d'ambiance et évolution temporelle. La proximité de
construction utilise également les descripteurs V3. Les paramètres du titre de référence modulent le poids
accordé à ses caractéristiques marquées. Les calculs utilisent SQLite et les signatures existantes,
sans réanalyse du fichier audio ni changement de schéma.

L'estimation de pulsation et de phase est locale aux extraits mesurés. Elle fournit des plans de fondus
expérimentaux pour le lecteur ; une grille précise et continue de battements/mesures sur le titre entier
reste à établir. La part des basses bandes mel et les scores d'ambiance sont des approximations.
Voir [Mix et radios](mix-et-radios.md) pour les profils, les parcours et les limites.

## Affinage d'une transition pendant la lecture (1.62)

Les profils sont calculés sur les signatures et jusqu'à quatre passages représentatifs
(début, deuxième passage, milieu et fin). L'intensité combine le niveau, la percussivité,
la part des graves et l'entropie spectrale ; la brillance du spectre et l'ambiance servent à
conserver la couleur sonore du titre de référence. L'estimation du tempo accepte un consensus
majoritaire et les rapports demi/double tempo.

Pour une transition dont le calage reste incertain, `acoustic/cues.py` peut décoder deux extraits
locaux limités à 12 secondes, sans calcul MusiCNN. Il réutilise la résolution de chemin autorisée
d'`AcousticSource` et les fonctions mathématiques existantes ; FFmpeg est fourni dans l'image Web.
Les résultats sont temporaires, sans nouvelle migration ni écriture de signatures.

## Contribution permanente du serveur (1.67)

Le service Docker facultatif `acoustic-contributor` traite un seul titre à la fois sur la machine
Subsonic. Il se connecte à PiMedia avec une clé de service associée à un compte disposant du droit de lecture, réclame les
réservations V4 existantes, puis utilise les extraits PCM de `/api/acoustic/audio?sample=…`.
PiMedia lit et décode uniquement le passage réservé à partir du fichier local ; aucun stream
ni scrobble Subsonic n'est déclenché. Le calcul du modèle est exécuté dans le conteneur Node,
avec les mêmes poids, `worker.js` et descripteurs que le navigateur. Les passages validés et
les statistiques de contribution sont enregistrés par le service existant.

La limite Docker par défaut est d'un demi-cœur CPU, configurable via `ACOUSTIC_CPU_LIMIT`.
L'extraction PCM reste exécutée par le conteneur Web ; cette limite couvre le calcul du contributeur.
Les résultats sont crédités au compte configuré ; la contribution et son débit apparaissent sur la ligne
« Serveur Subsonic », avec un identifiant dérivé de la clé de service. La clé autorise uniquement la réservation,
la lecture audio réservée et la validation V4. En cas d'arrêt, le processus libère le passage courant dès
que possible ; après une interruption brutale, la réservation expire normalement. Il vérifie
périodiquement la file et attend si la collection est terminée ou l'espace disque insuffisant.

Code : `src/web-pc/acoustic-contributor/`, `docker/acoustic-contributor/Dockerfile`.
Tests : `e2e_acoustic_contributor.js` (réservation, reprise, enregistrement et authentification),
`e2e_acoustic_worker.js` (modèle réel). Voir le déploiement pour l'activation.

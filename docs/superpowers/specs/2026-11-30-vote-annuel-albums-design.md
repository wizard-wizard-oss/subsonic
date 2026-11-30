# Vote annuel des meilleurs albums (conception)

Date : 30/11/2026 · Site PC uniquement (pas d'édition Pi) · Version visée : 1.38 (nouvelle fonctionnalité ; le site
publié est en 1.37.1, à revérifier avant la PR au cas où une autre version aurait pris 1.38)

## Intention

Chaque année, les personnes qui ont un compte sur le site votent pour leurs meilleurs albums de l'année, puis un
classement est publié. Un administrateur crée la campagne de l'année depuis le site : **on ne change pas le code
d'une année à l'autre**, et les classements passés restent consultables.

Pourquoi : donner un rendez-vous collectif au site, faire découvrir des albums entre comptes, et garder une
mémoire des années (le classement 2026 doit encore se lire en 2030).

## Objectifs

- Un admin (compte Subsonic admin, `user.is_admin`) crée, modifie, ouvre, clôture une campagne depuis le site.
- Une personne connectée classe un top de N albums (N fixé par l'admin, 5 par défaut), modifiable jusqu'à la clôture.
- Un classement par points (rang 1 = N points, … rang N = 1 point), avec le détail des votes par album.
- Les campagnes passées restent lisibles même si la bibliothèque Subsonic change (identifiants d'albums instables
  après un rescan : on copie titre, artiste et pochette dans la campagne).
- Un point d'entrée sur l'accueil ordinateur qui donne envie de voter.

## Hors périmètre

- Vote par des personnes sans compte (lien public) : écarté, il faudrait une défense contre les votes en double.
- Quiz « devine l'album » (pochette floutée, extrait) : ajout séparé, plus tard.
- Édition Pi, application mobile native : non concernées. La disposition mobile du site doit rester utilisable
  (même page, grille à une ou deux colonnes).
- Plusieurs campagnes ouvertes en même temps : une seule à la fois (décision de simplicité, voir « Laissé au constructeur »).

## À ne pas faire (échec même si ça marche)

- Écrire la liste d'albums d'une année dans le code ou dans un fichier de configuration.
- Perdre l'historique en réinitialisant les votes d'une année sur l'autre.
- Laisser un vote modifiable ou comptable après la clôture, ou un compte voter deux fois.
- Dévoiler le classement en cours avant la clôture quand le réglage dit « à la clôture ».

## Approches envisagées

- **A. Campagnes en base, écran admin** (retenue) : tables dédiées, écran admin, page de vote, résultats, historique.
  Aucun déploiement par année.
- **B. Fichier de configuration par année** : léger, mais demande un déploiement annuel ; contraire à « côté admin ».
- **C. Une seule campagne remise à zéro** : plus rapide, mais perd les classements passés.

Retenue : A, car c'est ce que décrit la demande et l'écart de coût avec C est faible.

## Comportement

### Cycle de vie d'une campagne

`brouillon` → `ouverte` → `clôturée`. Règles (calculées à la lecture, en un seul endroit du service, sans tâche
planifiée) :

- Les dates sont des **jours entiers** (fuseau Europe/Paris) : ouverte du début du jour d'ouverture à la fin du jour
  de clôture.
- Un brouillon ne s'ouvre **jamais tout seul**, même si sa date d'ouverture est passée : l'admin clique « Ouvrir ».
- Une campagne ouverte se clôture toute seule à la fin du jour de clôture ; l'admin peut aussi clôturer à la main.
- Rouvrir une campagne clôturée exige une date de clôture future (l'admin la repousse en même temps). Les votes
  existants restent valables.
- **Une seule campagne ouverte à la fois** : le refus se fait à l'ouverture (message nommant la campagne déjà
  ouverte). Les brouillons sont illimités et leurs dates ne comptent pas.
- Une campagne ne s'ouvre que si elle a au moins `N` albums (sinon refus avec un message).
- Une fois qu'un vote existe : `N` ne peut plus changer ; la visibilité des résultats peut changer à tout moment
  (le serveur applique le réglage courant).

Réglages d'une campagne : titre, année, taille du top `N` (3, 5 ou 10), dates, visibilité des résultats
(« à la clôture » par défaut, ou « en direct »), liste des albums en lice.

### Albums en lice

L'admin cherche dans la bibliothèque (recherche Subsonic existante) et ajoute des albums. À l'ajout, on copie dans la
campagne : identifiant Subsonic (pour ouvrir l'album, quand il existe encore), titre, artiste, année et une
**vignette de la pochette (JPEG réduit, environ 300 px) stockée dans la base**, donc couverte par les sauvegardes
SQLite existantes : l'identifiant de pochette Subsonic peut changer après un rescan, seule une copie tient dans
le temps. L'affichage ne dépend jamais d'un nouvel appel à Subsonic.
Ajout et retrait d'albums possibles tant qu'aucun vote n'existe ; ensuite seul l'ajout est permis (le retrait d'un
album déjà voté est refusé).

### Vote

Une personne connectée classe `N` albums distincts, dans l'ordre. Le vote est un tout : il est enregistré
complet (exactement `N` albums) ou refusé. Un compte a au plus un vote par campagne ; le renvoyer le remplace.
Modifiable jusqu'à la clôture. L'écran refuse de valider tant que le top n'est pas complet et le dit
(« Il manque 2 albums pour compléter ton top 5 »). Un vote enregistré **pré-remplit** l'écran sur n'importe quel
navigateur ou appareil ; le brouillon local (clé par identifiant de campagne) ne sert que tant qu'aucun vote n'est
enregistré, et ignore les albums qui ne sont plus dans la campagne. Un brouillon d'une autre campagne n'est jamais lu.
Un compte supprimé voit ses votes supprimés avec lui (suppression en cascade).

### Résultats

Points = somme, sur tous les votes, de `N - rang + 1`. Égalité : plus de votes « n°1 », puis plus de votants, puis
ordre alphabétique de l'artiste (clé `pimedia.shared.text.normalize`). Affichage : rang, pochette, titre, artiste,
points, barre, et, en dépliant un album, le nombre de votes reçus à chaque rang (n°1, n°2…). Nombre de votants affiché. Si la visibilité est « à la clôture », l'API de résultats répond « pas
encore » avant la clôture (le serveur décide, pas le front) ; l'admin voit toujours les résultats.

### Accueil

Rangée en tête de l'accueil ordinateur, sous la reprise de la lecture, selon l'état pour la personne connectée :

1. **Campagne ouverte, pas de vote** : rangée de pochettes défilante (même format que les autres rangées), jours
   restants, nombre de votants, bouton « Voter ». Un « + » sur une pochette l'ajoute au brouillon du top et ouvre
   la page de vote. Ordre mélangé à chaque visite.
2. **Campagne ouverte, vote enregistré** : encadré « Vote enregistré · Modifier mon vote ».
3. **Campagne clôturée depuis moins de 30 jours** : encadré annonçant le n°1 et renvoyant au classement
   (si les résultats sont visibles).
4. **Autre cas** (aucune campagne, brouillon) : rien n'est affiché.

Le brouillon du top avant validation vit dans le navigateur de la personne (par campagne) ; seul « Valider » écrit
sur le serveur.

### Navigation

Entrée « Votes » dans le menu de gauche (ordinateur), vers la campagne ouverte, ou la plus récente clôturée, avec
un sélecteur d'éditions précédentes. L'écran d'administration n'est accessible qu'aux comptes admin (contrôle serveur).

## Contraintes du dépôt (AGENTS.md)

- Un paquet `webapp/album_votes/` (entités, service), SQL dans `webapp/storage/`, un contrôleur dans `controllers/`,
  câblage hors de `app.py`. Entités avec `to_api()`. Limites (3/5/10, durée du badge de 30 jours, taille max de
  titre) définies une fois côté serveur et envoyées au front.
- Migration 34 (schéma publié : 33 ; à revérifier avant la PR) : nouvelle, jamais modifier les migrations publiées,
  avec test partant d'une base 33 remplie : rien n'est perdu, `PRAGMA foreign_key_check` vide.
- Tables : `vote_campaigns`, `vote_campaign_albums`, `vote_ballots`, `vote_ballot_picks` (une ligne par rang).
  Le compte se référence par `users.id` (`REFERENCES users (id) ON DELETE CASCADE`, comme les autres tables du
  site). Clés étrangères en cascade depuis la campagne ; unicité (campagne, compte) pour un vote par compte, et
  (vote, rang) et (vote, album) pour des rangs et albums distincts.
- Droit admin : `user.is_admin` (colonne `users.is_admin`, relue depuis Subsonic à chaque page) ; contrôle fait
  dans le service, avec une exception de `webapp/errors.py`.
- Textes dans `i18n/fr.yaml` (clés anglaises) ; texte venant des gens ou de Subsonic via `textContent`.
- Liste des campagnes paginée ; résultats lus sans sous-requête corrélée par ligne.
- Entrée dans `src/i18n/versions.yaml` (1.38), doc `docs/features/votes-annuels.md`, mise à jour de `docs/ETAT.md`.
- Tests écrits et vus en échec avant le code : unitaires (règles de points, égalités, états, droits) et parcours jsdom
  (voter, valider incomplet refusé, modifier, admin crée une campagne, accueil dans ses trois états).

## Décisions prises par le concepteur (à vérifier)

- Seuls les comptes du site votent (réponse supposée à « bien sûr »).
- Barème 5-4-3-2-1 plutôt que des étoiles.
- Résultats à la clôture par défaut ; nombre de votants affiché avant.
- Une seule campagne ouverte à la fois.
- Ordre des candidats mélangé sur l'accueil.
- Les votants ne sont pas affichés nominativement (le détail par personne reste invisible, y compris pour l'admin).
  Le nombre de votants reste affiché même quand les résultats sont masqués (avec peu de votants, il révèle un peu
  de la participation ; accepté).
- Cycle de vie : dates en jours entiers, ouverture toujours manuelle, clôture automatique, refus à l'ouverture si une
  autre campagne est ouverte (détails dans « Cycle de vie »).
- Vignette de pochette copiée en base plutôt qu'un identifiant Subsonic.
- Détail par rang des votes visible en dépliant un album.
- Un compte supprimé emporte ses votes.

## Laissé au constructeur

- Découpage exact des fichiers JS et noms de routes.
- Comment obtenir et réduire la vignette (réutiliser la route de pochettes existante si possible).
- Gabarit visuel précis (suivre les rangées et dialogues existants).
- Mécanisme de mélange (côté client ou graine côté serveur).

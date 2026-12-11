# Fonctionnalités : ce qui existe, ce qui n'existe pas

Une fiche par fonctionnalité, écrite pour **savoir ce qu'elle fait de A à Z** sans relire le code : ce qui est
implémenté, où se trouve le code, quels tests la couvrent, et ce qui **n'existe pas** ou n'est **pas vérifié**.
Les deux éditions sont séparées (voir `docs/architecture/`) : les fiches du site sont préfixées « (web) » ci-dessous,
celles du Pi dans `pi/`.

**À mettre à jour dans le même geste que le code** : toute fonctionnalité ajoutée, changée ou retirée change sa fiche.
Dans une fiche, « Pas vérifié » veut dire : non essayé sur le vrai matériel / le vrai serveur (testé seulement avec les
faux Subsonic, mpv et jsdom).

## Site web (édition PC)

Artistes proches : [cache Last.fm conservé et compléments Deezer/MusicBrainz](artistes-similaires.md).

Exploitation : [sauvegardes et place disque](exploitation.md) — quatre instantanés, rotation et nettoyage ciblé Docker.

| Fiche | Résumé | Interface | Vérifié en vrai |
|---|---|---|---|
| [notifications](notifications.md) | messages privés de l’administration, pastille et lecture persistante | oui | oui (production, message à Mnu ; Chrome PC/mobile) |
| [comptes-et-droits](comptes-et-droits.md) | connexion Subsonic, sessions, droits, réglages, page « Mon compte », photos (Gravatar) | oui | en partie (photos : Chromium) |
| [barre-gauche](barre-gauche.md) | artistes + playlists, modes | oui | oui (liste d'artistes) |
| [bibliotheque](bibliotheque.md) | accueil, artiste, album, albums, recherche, favoris | oui | en partie |
| [accueil-personnel](accueil-personnel.md) | accueil en rangées, menu ordinateur, reprise, écoutes privées, suggestions et thèmes | oui | tests locaux, non déployé |
| [tags-albums](tags-albums.md) | édition des tags, application groupée, MusicBrainz ou Discogs, écriture et réindexation | oui | fichiers de test et faux Subsonic |
| [labels-et-collaborations](labels-et-collaborations.md) | crédits, labels, membres et leurs autres groupes / projets depuis l'album ou l'artiste (MusicBrainz) | oui | API oui (ABBA, Vitalic, Kyuss), interface jsdom |
| [decouverte-labels](decouverte-labels.md) | découverte variée, Top sourcé, playlists mixtes, crédits, musiciens et discographies Discogs | oui | API Discogs/Last.fm, interface jsdom |
| [navigation-labels](navigation-labels.md) | **brouillon** : index des labels de la bibliothèque, pages avec histoire/logo, catalogue et compléments YouTube | non | non implémenté |
| [listen-later](listen-later.md) | artistes, albums et morceaux à écouter, recommandations regroupées, lecture de tous les morceaux et retrait individuel | oui | simulations locales et Chrome |
| [notes-et-commentaires](notes-et-commentaires.md) | étoiles, cœur, commentaires d'album | oui | en partie |
| [votes-annuels](votes-annuels.md) | vote annuel des meilleurs albums : campagne créée par un administrateur, top classé par chaque compte, classement, invitation sur l'accueil | oui | tests locaux (faux Subsonic, jsdom), non déployé |
| [salon](salon.md) | discussion temps réel | oui | oui (Traefik) |
| [lecteur](lecteur.md) | lecteur, file, raccourcis | oui | jsdom seulement |
| [paroles](paroles.md) | LRCLIB / lyrics.ovh | oui | oui (LRCLIB) |
| [mix-et-radios](mix-et-radios.md) | mix, créateur, radio d'artiste et d'un titre | oui | serveur oui ; radio d'un titre : jsdom |
| [playlists](playlists.md) | playlists, communautaires, glisser-déposer | oui | non |
| [import-playlists](import-playlists.md) | importer une playlist Deezer, Spotify, Apple Music (+ guide) | oui | lien Deezer oui ; bibliothèque non |
| [ecoute-en-cours](ecoute-en-cours.md) | scrobble, « Écouté en ce moment » | oui | non |
| [musique-ailleurs](musique-ailleurs.md) | YouTube, Jamendo | oui | non (clés) |
| [envoi-fichiers](envoi-fichiers.md) | envoi dans Incoming (fichiers, zip décompressé) + scan | oui | non (pas mis en route) |
| [pochettes](pochettes.md) | crayon sur la pochette d'un album : recherche Last.fm ou adresse, écrite en cover.jpg dans le dossier | oui | non (faux Last.fm et Subsonic) |
| [telechargement](telechargement.md) | zip d'album, titre | oui | oui |
| [actualite](actualite.md) | flux RSS, articles par artiste et sorties de la semaine par style MusicBrainz | oui | jsdom et tests ciblés |
| [nouveautes](nouveautes.md) | Help : sept thèmes, 40 guides pas à pas, captures et accès aux fonctions existantes | oui | jsdom + navigateur local |
| [versions](versions.md) | page « Versions » : historique daté, numéro et pastille près du titre | oui | jsdom + démo |
| [journaux](journaux.md) | rotation Docker et conservation bornée des logs du site | non | configuration testée |
| [serveur-sans-interface](serveur-sans-interface.md) | marque-pages, file partagée, radios Internet… | **non** | non |

## Pi
Voir [pi/README.md](pi/README.md) : 18 fiches, inventaire d'après le code, rien de vérifié sur le vrai Pi.

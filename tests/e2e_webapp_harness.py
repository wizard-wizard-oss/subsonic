"""Lance l'édition PC avec un faux Subsonic, pour les parcours dans un navigateur simulé (jsdom).
Usage : python3 -m tests.e2e_webapp_harness [secondes]   (affiche le port, puis attend)"""
import os
import sys
import tempfile
import threading
import time
import urllib.error

from pimedia.webapp.app import WebApplication
from pimedia.server.transport import ThreadedServer
from tests.fake_subsonic import FakeSubsonicFull
from tests.fake_discogs import FakeDiscogs, FakeLastFm as FakeDiscoveryLastFm
from tests.support import PROJECT, youtube_music_down
from tests.test_podcasts import FakeHttp
from tests.test_webapp_covers import FakeDownloader, FakeLastFm, lastfm
from tests.test_webapp_ext import JAMENDO, KEYS, VIDEOS, YOUTUBE
from tests.test_playlist_import import DEEZER_PLAYLIST, DEEZER_TRACKS
from tests.test_webapp_ext_favorites import OEMBED, PLAYLIST
from tests.test_webapp_news import ATOM, PAGE, RSS, FakeFeeds
from tests.webapp_support import FakeGravatar, FakeLyricsSites, use_fake_info_sites, use_fake_musicbrainz, without_waiting


def slow_then_failing_once(answer):
    """Première liste des artistes lente puis ratée (Subsonic débordé, réponse qui n'est pas du JSON) :
    la barre doit dire qu'elle patiente, puis proposer de réessayer."""
    calls = []

    def api(h, p):
        calls.append(p)
        if len(calls) > 1:
            return answer(h, p)
        time.sleep(0.6)
        h.reply(200, b"<html>Gateway Timeout</html>", "text/html")
    return api


VOTE_GENRE = "Vote longue liste"   # style réservé au parcours des votes (e2e_votes.js) : 120 albums
SPECIAL_VOTE_ALBUMS = {1: ("Aurore", "Premier jour"), 2: ("Aurore", "Second souffle"), 3: ("Zéphyr", "Matin d'aurore"),
                       4: ("Groupe 004", "Été indien"), 5: ("Groupe 005", "<b>gras</b>")}


def vote_album(number):
    artist, title = SPECIAL_VOTE_ALBUMS.get(number, ("Groupe %03d" % number, "Album %03d" % number))
    ident = "vl%03d" % number
    return {"id": ident, "name": title, "artist": artist, "artistId": "vla%03d" % number, "year": 2026,
            "genre": VOTE_GENRE, "coverArt": ident}


def with_vote_albums(answer):
    """Liste par style : le style VOTE_GENRE renvoie 120 albums (page `offset`/`size`), les autres la liste du faux."""
    albums = [vote_album(number) for number in range(1, 121)]

    def api(h, p):
        if p.get("type") != "byGenre" or p.get("genre") != VOTE_GENRE:
            return answer(h, p)
        offset, size = int(p.get("offset", "0")), int(p.get("size", "10"))
        h.reply_json({"albumList2": {"album": albums[offset:offset + size]}})
    return api


def main():
    # Let jsdom load all application scripts without overflowing the local TCP backlog.
    ThreadedServer.request_queue_size = 128
    fake = FakeSubsonicFull().start()
    fake.users["charlie"] = "pw3"
    fake.api_getIndexes = slow_then_failing_once(fake.api_getIndexes)
    fake.api_getAlbumList2 = with_vote_albums(fake.api_getAlbumList2)
    music = tempfile.mkdtemp(prefix="pmw-music-")                 # Incoming y est créé au premier passage
    statistics = os.path.join(music, "subsonic.properties")
    with open(statistics, "w", encoding="iso-8859-1") as source:
        source.write("LastScanned=1794150239000\nMediaLibraryStatistics=5440 11843 137315 1587931675620 33224428\n")
    app = WebApplication(PROJECT, environ=dict(KEYS, PI_MEDIA_WEB_SUBSONIC_URL=fake.url, PI_MEDIA_WEB_MUSIC_DIR=music,
                                               PI_MEDIA_WEB_SUBSONIC_STATISTICS_FILE=statistics),
                         data_dir=tempfile.mkdtemp(prefix="pmw-e2e-"))
    # Pas de dossier Compilations dans le faux Subsonic : sans ça, la rangée de l'accueil ordinateur peut demander la liste
    # des artistes avant la barre et prendre à sa place le seul échec prévu (le « Réessayer » n'apparaîtrait jamais).
    app.personal_home.random_compilations.folder_name = ""
    app.lyrics.finder.http = FakeLyricsSites()
    use_fake_musicbrainz(app)
    app.discogs.api_key = "discogs-test"
    app.lastfm.api_key = "lastfm-test"
    app.discogs.http, app.lastfm.http = FakeDiscogs(), FakeDiscoveryLastFm()
    without_waiting(app)
    app.musicbrainz.http.failures = [urllib.error.HTTPError(
        "https://musicbrainz.org", 503, "busy", {}, None)]
    use_fake_info_sites(app)
    app.avatars.gravatar = FakeGravatar()
    covers_music = tempfile.mkdtemp(prefix="pmw-covers-")        # musique à part (l'envoi de zip range déjà « Abba/Arrival »)
    os.makedirs(os.path.join(covers_music, "ABBA", "Arrival", "CD1"))
    app.covers.music_dir = covers_music
    app.covers.lastfm = lastfm(FakeLastFm())        # ni Last.fm ni le net pour les pochettes
    app.covers.http = FakeDownloader()
    app.news.fetcher = FakeFeeds({"https://webzine.example": PAGE, "https://webzine.example/feed/": RSS,
                                  "https://atom.example/feed": ATOM})
    ext_http = FakeHttp({"jamendo.com": JAMENDO, "youtube/v3/videos": VIDEOS, "youtube/v3/search": YOUTUBE,
                         "youtube/v3/playlistItems": PLAYLIST, "soundcloud.com/oembed": OEMBED})
    for source in app.extmusic.service.sources.values():          # Jamendo, YouTube et SoundCloud simulés
        source.http = ext_http
    app.ext_favorites.http = ext_http
    app.extmusic.youtube.music = youtube_music_down()
    app.imports.reader.deezer.http = FakeHttp({"playlist/77/tracks": DEEZER_TRACKS, "playlist/77": DEEZER_PLAYLIST})   # Deezer simulé
    server = app.make_server(os.environ.get("PI_MEDIA_DEMO_BIND", "127.0.0.1"),
                             int(os.environ.get("PI_MEDIA_DEMO_PORT", 0)))
    threading.Thread(target=server.serve_forever, args=(0.05,), daemon=True).start()
    print(server.server_address[1], flush=True)
    time.sleep(float(sys.argv[1]) if len(sys.argv) > 1 else 120)


if __name__ == "__main__":
    main()

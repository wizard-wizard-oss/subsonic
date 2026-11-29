"""Vraie page d'accueil devant un genre Subsonic dominé par un même artiste."""
import sys
import time

from pimedia.server.transport import ThreadedServer
from tests.webapp_support import WebAppTestCase


def genre_albums(genre="Pop"):
    # Deux pages pleines du même artiste, puis onze autres : douze choix sont possibles.
    repeated = [dict(id=genre + "-repeat-%s" % i, name="The Maniacal Vale (Disc %s)" % i,
                     artist=("Esoteric" if i % 2 == 0 else "ESOTÉRIC") if genre == "Pop" else "Electronic band",
                     artistId="esoteric" if genre == "Pop" else "electronic", genre=genre)
                for i in range(80)]
    return repeated + [dict(id=genre + "-other-%s" % i, name="Another album", artist=genre + " Band %s" % i,
                            artistId=genre + "-band-%s" % i, genre=genre) for i in range(83)]


def main():
    ThreadedServer.request_queue_size = 128
    case = WebAppTestCase()
    try:
        case.setUp()
        original = case.subsonic.api_getAlbumList2
        albums = {genre: genre_albums(genre) for genre in ("Pop", "Electronic")}

        def album_list(handler, params):
            if params.get("type") != "byGenre":
                return original(handler, params)
            start, size = int(params.get("offset", 0)), int(params.get("size", 10))
            handler.reply_json({"albumList2": {"album": albums.get(params.get("genre"), [])[start:start + size]}})

        case.subsonic.api_getAlbumList2 = album_list
        case.subsonic.api_getGenres = lambda h, p: h.reply_json({"genres":{"genre":[
            dict(value=genre, albumCount=len(values), songCount=len(values)) for genre, values in albums.items()]}})
        print(case.port, flush=True)
        time.sleep(float(sys.argv[1]) if len(sys.argv) > 1 else 120)
    finally:
        case.doCleanups()


if __name__ == "__main__":
    main()

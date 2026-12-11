"""Assemblage de l’historique et de l’accueil sur les instances existantes du site."""
from ..library.cache import RefreshingCache
from ..storage.listening_history import ListeningHistoryRepository
from .catalog import HomeCatalog
from .compilations import HomeCompilations
from .entities import TASTE_KEEP_SECONDS, TASTE_SECONDS
from .history import ListeningHistory
from .service import PersonalHome
from .playback import HomeAlbumMix
from .selections import HomeSelections
from .sources import HomeSources


def build(app, targets):
    history = ListeningHistory(ListeningHistoryRepository(app.db), targets)
    catalog = HomeCatalog(app.library, app.listening)
    sources = HomeSources(history, catalog, app.favorites, app.uploads, app.upload_attribution, app.library,
                          cache=RefreshingCache(TASTE_SECONDS, TASTE_KEEP_SECONDS))
    selections = HomeSelections(catalog, sources, cache=RefreshingCache(TASTE_SECONDS, TASTE_KEEP_SECONDS))
    app.favorites.on_change(lambda user: (sources.forget(user), selections.forget(user)))
    history.on_record(selections.refresh)
    compilations = HomeCompilations(app.folders, app.artist_indexes, sources, app.config.compilations_folder)
    app.home_album_mix = HomeAlbumMix(app.folders)
    return history, PersonalHome(history, catalog, selections, compilations)

"""Assemblage de l’historique et de l’accueil sur les instances existantes du site."""
from ..storage.listening_history import ListeningHistoryRepository
from .catalog import HomeCatalog
from .compilations import HomeCompilations
from .history import ListeningHistory
from .service import PersonalHome
from .selections import HomeSelections
from .sources import HomeSources


def build(app, targets):
    history = ListeningHistory(ListeningHistoryRepository(app.db), targets)
    catalog = HomeCatalog(app.library, app.listening)
    sources = HomeSources(history, catalog, app.favorites, app.uploads, app.upload_attribution, app.library)
    compilations = HomeCompilations(app.folders, app.artist_indexes, sources, app.config.compilations_folder)
    return history, PersonalHome(history, catalog, HomeSelections(catalog, sources), compilations)

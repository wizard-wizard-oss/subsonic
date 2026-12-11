"""Import relançable dans le cache de l'application ; copie brute gardée dans son volume de données."""
from dataclasses import asdict, dataclass
import hashlib
import os
from pathlib import Path
import shutil
import tarfile
import tempfile
from uuid import uuid4

from pimedia.storage.database import Database
from pimedia.webapp.providers.lastfm import LastFm
from pimedia.webapp.providers.lastfm_preserved import SIMILAR_PREFIX
from pimedia.webapp.schema import MIGRATIONS
from pimedia.webapp.storage.exploration import ExplorationRepository
from .archive import verify_archive

IMPORT_PAGE = 100


@dataclass(frozen=True)
class ImportedCache:
    archive: str
    files: int
    responses: int
    artists: int
    added_relations: int

    def to_api(self):
        return asdict(self)


def _checksum(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _keep_archive(source, directory):
    directory.mkdir(mode=0o700, exist_ok=True)
    digest = _checksum(source)
    target = directory / (digest + ".tar.gz")
    if target.exists():
        if _checksum(target) != digest:
            raise ValueError("lastfm_cache.checksum_mismatch")
        return target
    temporary = directory / (digest + "." + uuid4().hex + ".partial")
    try:
        with temporary.open("xb") as output, source.open("rb") as original:
            os.chmod(temporary, 0o600)
            shutil.copyfileobj(original, output)
        if _checksum(temporary) != digest:
            raise ValueError("lastfm_cache.checksum_mismatch")
        verify_archive(temporary)
        try:
            os.link(temporary, target)
        except FileExistsError:
            if _checksum(target) != digest:
                raise ValueError("lastfm_cache.checksum_mismatch") from None
        return target
    finally:
        temporary.unlink(missing_ok=True)


def _import_responses(path, provider):
    responses, added, artists = 0, 0, set()
    with tarfile.open(path, "r|gz") as archive:
        for member in archive:
            if not member.name.endswith(".xml"):
                continue
            result = provider.preserve_subsonic_xml(archive.extractfile(member).read(), int(member.mtime))
            if result.accepted:
                responses += 1
                added += result.added
                artists.add(result.artist)
    if not responses:
        raise ValueError("lastfm_cache.no_similar_artists")
    provider.seal_preserved_cache()
    return responses, len(artists), added


def import_archive(source, database):
    source, database = Path(source), Path(database)
    if not database.is_file():
        raise ValueError("lastfm_cache.database_missing")
    manifest = verify_archive(source)
    target = _keep_archive(source, database.parent / "lastfm-archives")
    with tempfile.TemporaryDirectory(prefix="lastfm-import-", dir=database.parent) as temporary:
        staging = Database(str(Path(temporary) / "cache.db"), MIGRATIONS)
        try:
            repository = ExplorationRepository(staging)
            with staging.transaction():
                responses, artists, _ = _import_responses(target, LastFm(repository, ""))
            added = _merge_into_application(repository, database)
        finally:
            staging.close()
    return ImportedCache(str(target), len(manifest["files"]), responses, artists, added)


def _merge_into_application(staged, database):
    db = Database(str(database), migrations=())
    try:
        provider = LastFm(ExplorationRepository(db), "")
        added, offset = 0, 0
        with db.transaction():
            while entries := staged.page(SIMILAR_PREFIX, offset, IMPORT_PAGE):
                added += sum(provider.preserve_cached(entry).added for entry in entries)
                offset += len(entries)
            provider.seal_preserved_cache()
        return added
    finally:
        db.close()

"""Archive les réponses publiques et leur expiration, sans toucher aux fichiers d'origine."""
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import re
import stat
import tarfile
from datetime import datetime, timezone
from uuid import uuid4

CACHE_DIRECTORIES = ("lastfmcache2", "lastfmcache")
ENTRY = re.compile(r"(?:" + "|".join(CACHE_DIRECTORIES) + r")/[0-9a-f]{32}\.(?:xml|meta)")
MANIFEST = "manifest.json"
FORMAT_VERSION = 1
READ_ATTEMPTS = 3


def _paths(source):
    if source.is_symlink() or not source.is_dir():
        raise ValueError("lastfm_cache.source_invalid")
    paths = []
    for name in CACHE_DIRECTORIES:
        folder = source / name
        if folder.is_symlink():
            raise ValueError("lastfm_cache.source_link")
        if not folder.exists():
            continue
        for path in sorted(folder.iterdir()):
            relative = path.relative_to(source).as_posix()
            if path.is_symlink() or not path.is_file() or not ENTRY.fullmatch(relative):
                raise ValueError("lastfm_cache.unexpected_entry")
            paths.append(path)
    if not paths:
        raise ValueError("lastfm_cache.empty_source")
    return paths


def _signature(info):
    return info.st_ino, info.st_size, info.st_mtime_ns


def _read_stable(path):
    for _ in range(READ_ATTEMPTS):
        descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
        with os.fdopen(descriptor, "rb") as stream:
            before = os.fstat(stream.fileno())
            if not stat.S_ISREG(before.st_mode):
                raise ValueError("lastfm_cache.unexpected_entry")
            data = stream.read()
            after = os.fstat(stream.fileno())
        current = path.lstat()
        if _signature(before) == _signature(after) == _signature(current) and len(data) == before.st_size:
            return data, before.st_mtime_ns
    raise ValueError("lastfm_cache.source_changed")


def _member(archive, name, data, modified_ns=0):
    member = tarfile.TarInfo(name)
    member.size, member.mode, member.mtime = len(data), 0o600, modified_ns // 10**9
    archive.addfile(member, io.BytesIO(data))


def _write_archive(source, paths, output):
    manifest = {"version": FORMAT_VERSION, "created_at": datetime.now(timezone.utc).isoformat(), "files": []}
    with output.open("xb") as stream:
        os.chmod(output, 0o600)
        with tarfile.open(fileobj=stream, mode="w:gz") as archive:
            for path in paths:
                name = path.relative_to(source).as_posix()
                data, modified_ns = _read_stable(path)
                entry = {"path": name, "size": len(data), "sha256": hashlib.sha256(data).hexdigest(),
                         "modified_ns": modified_ns}
                _member(archive, name, data, modified_ns)
                manifest["files"].append(entry)
            _member(archive, MANIFEST, json.dumps(manifest, ensure_ascii=False).encode("utf-8"))
    return manifest


def _digest(stream):
    digest, size = hashlib.sha256(), 0
    while block := stream.read(1024 * 1024):
        digest.update(block)
        size += len(block)
    return {"sha256": digest.hexdigest(), "size": size}


def _read_archive(path):
    manifest, actual, names = None, {}, set()
    with gzip.open(path, "rb") as compressed:
        with tarfile.open(fileobj=compressed, mode="r|") as archive:
            for member in archive:
                if not member.isfile() or member.name in names:
                    raise ValueError("lastfm_cache.archive_entry_invalid")
                names.add(member.name)
                stream = archive.extractfile(member)
                if member.name == MANIFEST:
                    manifest = json.load(stream)
                elif ENTRY.fullmatch(member.name):
                    actual[member.name] = _digest(stream)
                else:
                    raise ValueError("lastfm_cache.archive_entry_invalid")
        # tarfile s'arrête aux blocs de fin ; lire aussi la fin gzip pour vérifier son CRC.
        while compressed.read(1024 * 1024):
            pass
    return manifest, actual


def verify_archive(path):
    manifest, actual = _read_archive(Path(path))
    if not isinstance(manifest, dict) or manifest.get("version") != FORMAT_VERSION:
        raise ValueError("lastfm_cache.manifest_invalid")
    entries = manifest.get("files")
    if not isinstance(entries, list) or not entries:
        raise ValueError("lastfm_cache.manifest_invalid")
    expected = {entry["path"]: {"size": entry["size"], "sha256": entry["sha256"]} for entry in entries}
    if len(expected) != len(entries) or expected != actual:
        raise ValueError("lastfm_cache.checksum_mismatch")
    return manifest


def create_archive(source, destination):
    source, destination = Path(source), Path(destination)
    if destination.exists() or destination.is_symlink():
        raise FileExistsError(destination)
    paths = _paths(source)
    temporary = destination.with_name(destination.name + "." + uuid4().hex + ".partial")
    try:
        manifest = _write_archive(source, paths, temporary)
        if verify_archive(temporary) != manifest:
            raise ValueError("lastfm_cache.verification_failed")
        os.link(temporary, destination)  # publication atomique, refus si la destination existe entre-temps
        return manifest
    finally:
        temporary.unlink(missing_ok=True)

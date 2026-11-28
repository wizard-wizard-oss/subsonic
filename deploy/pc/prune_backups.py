"""Garde les quatre instantanés SQLite les plus récents ; simulation sans --apply."""
import argparse
import fcntl
import gzip
import json
import re
import shutil
from datetime import datetime
from pathlib import Path


RETAIN = 4
SNAPSHOT = re.compile(r"(?:pre-\d+(?:\.\d+){1,2}|manual-webapp)-(\d{8}T\d{6}(?:\d{6})?Z)")
DATABASE_NAMES = ("webapp.db", "data/webapp.db", "webapp.db.gz")


def snapshot_date(path):
    match = SNAPSHOT.fullmatch(path.name)
    if not match or path.is_symlink() or not path.is_dir():
        return None
    stamp = match[1]
    try:
        return datetime.strptime(stamp, "%Y%m%dT%H%M%S%fZ" if len(stamp) > 16 else "%Y%m%dT%H%M%SZ")
    except ValueError:
        return None


def validate_database(directory):
    """Refuse les fichiers manquants, tronqués et les liens ; vérifie aussi le CRC gzip."""
    for name in DATABASE_NAMES:
        path = directory / name
        if not path.is_file() or path.is_symlink() or path.parent.is_symlink():
            continue
        opener = gzip.open if path.suffix == ".gz" else open
        with opener(path, "rb") as stream:
            header = stream.read(100)
            size = len(header)
            while block := stream.read(1024 * 1024):
                size += len(block)
        if header[:16] != b"SQLite format 3\x00" or len(header) < 100:
            raise ValueError(f"Sauvegarde SQLite invalide : {path}")
        page_size = int.from_bytes(header[16:18], "big")
        page_size = 65536 if page_size == 1 else page_size
        if page_size < 512 or page_size > 65536 or page_size & (page_size - 1) or size % page_size:
            raise ValueError(f"Sauvegarde SQLite tronquée : {path}")
        pages = int.from_bytes(header[28:32], "big")
        if header[24:28] == header[92:96] and pages and size != pages * page_size:
            raise ValueError(f"Nombre de pages SQLite incohérent : {path}")
        return
    raise ValueError(f"Aucune base SQLite dans {directory}")


def plan(root):
    root = Path(root)
    if root.is_symlink():
        raise ValueError("Le dossier de sauvegardes ne doit pas être un lien")
    if not root.exists():
        return [], []
    dated = [(date, path) for path in root.iterdir() if (date := snapshot_date(path)) is not None]
    ordered = [path for _, path in sorted(dated, reverse=True)]
    kept, removed = ordered[:RETAIN], ordered[RETAIN:]
    for directory in kept:
        validate_database(directory)
    return kept, removed


def prune(root, apply=False):
    root = Path(root)
    # Le plan est recalculé sous verrou ; une sauvegarde incomplète interrompt toute purge.
    if root.is_symlink():
        raise ValueError("Le dossier de sauvegardes ne doit pas être un lien")
    if not root.exists():
        return {"kept": [], "removed": [], "would_remove": []}
    with (root / ".prune.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        kept, removed = plan(root)
        if apply:
            for directory in removed:
                shutil.rmtree(directory)
    return {"kept": [p.name for p in kept], "removed": [p.name for p in removed] if apply else [],
            "would_remove": [] if apply else [p.name for p in removed]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="Dossier contenant les instantanés pre-* et manual-webapp-*")
    parser.add_argument("--apply", action="store_true", help="Supprimer les anciens instantanés")
    args = parser.parse_args()
    print(json.dumps(prune(args.root, apply=args.apply), ensure_ascii=False))


if __name__ == "__main__":
    main()

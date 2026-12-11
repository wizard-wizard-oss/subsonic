"""Outil de conservation et d'import des réponses Last.fm de Subsonic."""
import argparse
import json
from pathlib import Path
import tarfile

import pimedia
from pimedia.i18n import Texts

from .archive import create_archive, verify_archive
from .importer import import_archive


def main():
    texts = Texts(Path(pimedia.__file__).resolve().parents[1] / "i18n")
    t = lambda key: texts.t("lastfm_cache." + key)
    parser = argparse.ArgumentParser(description=t("description"))
    commands = parser.add_subparsers(dest="command", required=True)
    create = commands.add_parser("create", help=t("create_help"))
    create.add_argument("source", type=Path, help=t("source_help"))
    create.add_argument("destination", type=Path, help=t("destination_help"))
    verify = commands.add_parser("verify", help=t("verify_help"))
    verify.add_argument("archive", type=Path)
    importer = commands.add_parser("import", help=t("import_help"))
    importer.add_argument("archive", type=Path)
    importer.add_argument("database", type=Path, help=t("database_help"))
    args = parser.parse_args()
    try:
        if args.command == "import":
            print(json.dumps(import_archive(args.archive, args.database).to_api()))
        else:
            manifest = (create_archive(args.source, args.destination) if args.command == "create"
                        else verify_archive(args.archive))
            print(json.dumps({"files": len(manifest["files"]), "bytes": sum(e["size"] for e in manifest["files"]),
                              "created_at": manifest["created_at"]}))
    except FileExistsError:
        parser.exit(1, t("destination_exists") + "\n")
    except ValueError as error:
        key = str(error)
        parser.exit(1, (texts.t(key) if key.startswith("lastfm_cache.") else t("verification_failed")) + "\n")
    except (OSError, EOFError, tarfile.TarError):
        parser.exit(1, t("verification_failed") + "\n")


if __name__ == "__main__":
    main()

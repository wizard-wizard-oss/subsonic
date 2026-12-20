"""Export CSV des passages historiques en lecture seule, sans modifier les écoutes Subsonic."""
import argparse
import csv
import sqlite3
import sys
from dataclasses import astuple, fields
from pathlib import Path

from .entities import HistoricalPassages
from ..storage.acoustic import historical_passages

PAGE_SIZE = 1000


def export(connection, output):
    writer = csv.writer(output)
    writer.writerow(field.name for field in fields(HistoricalPassages))
    after = ""
    while rows := historical_passages(connection, after, PAGE_SIZE):
        writer.writerows(astuple(row) for row in rows)
        after = rows[-1].song


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path, help="base SQLite PiMedia en schéma 40 ou ultérieur")
    args = parser.parse_args()
    connection = sqlite3.connect(args.database.resolve().as_uri()+"?mode=ro", uri=True)
    try:
        export(connection, sys.stdout)
    finally:
        connection.close()


if __name__ == "__main__":
    main()

"""Local command line interface."""

import argparse
import json
import sqlite3
from pathlib import Path

from .records import read_jsonl, search
from .storage import open_database, save_lead
from .zbj import parse_zbj


def emit(value):
    print(json.dumps(value, ensure_ascii=False, indent=2))


def import_zbj(connection, args):
    ids = set()
    for row in read_jsonl(args.input):
        record = parse_zbj(row, args.kind)
        ids.add(save_lead(connection, record, row))
    return {"kind": args.kind, "unique_leads_imported": len(ids)}


def search_leads(connection, args):
    rows = connection.execute(
        """SELECT * FROM leads WHERE (? IS NULL OR source = ?)
        ORDER BY published_at DESC, lead_id""",
        (args.source, args.source),
    )
    return {"kind": args.kind, "leads": list(search(map(dict, rows), args.keyword))}


def main(argv=None):
    parser = argparse.ArgumentParser(prog="gtm-agent")
    parser.add_argument("--db", required=True, type=Path)
    parser.add_argument("--kind", required=True, choices=["observed", "synthetic"])
    commands = parser.add_subparsers(required=True)
    zbj = commands.add_parser("import-zbj", help="Import reviewed ZBJ demand records")
    zbj.add_argument("input", type=Path)
    zbj.set_defaults(run=import_zbj)
    leads = commands.add_parser("search", help="Search local titles and descriptions")
    leads.add_argument("--keyword", action="append", default=[])
    leads.add_argument("--source", choices=["zbj"])
    leads.set_defaults(run=search_leads)
    args = parser.parse_args(argv)
    try:
        with open_database(args.db, args.kind) as connection:
            result = args.run(connection, args)
        emit(result)
    except (ValueError, TypeError, OSError, sqlite3.Error) as error:
        parser.exit(2, f"{error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

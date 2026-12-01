"""Local command line interface."""

import argparse
import json
import sqlite3
from pathlib import Path

from .operations import import_costs, show_metrics
from .decision import import_decision, show_decision
from .entities import export_data, reconcile, sync_entities
from .outreach import record_outreach, review_drafts, show_history
from .qualification import qualify
from .research import import_research, show_research
from .records import read_jsonl, search
from .solution import generate_solution
from .storage import open_database, save_lead
from .tender import import_tender, load_keywords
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
    keywords = [*args.keyword, *load_keywords(args.keyword_file)]
    rows = connection.execute(
        """SELECT * FROM leads WHERE (? IS NULL OR source = ?)
        ORDER BY published_at DESC, lead_id""",
        (args.source, args.source),
    )
    return {"kind": args.kind, "leads": list(search(map(dict, rows), keywords))}


def main(argv=None):
    parser = argparse.ArgumentParser(prog="gtm-agent")
    parser.add_argument("--db", required=True, type=Path)
    parser.add_argument("--kind", required=True, choices=["observed", "synthetic"])
    commands = parser.add_subparsers(required=True)
    zbj = commands.add_parser("import-zbj", help="Import reviewed ZBJ demand records")
    zbj.add_argument("input", type=Path)
    zbj.set_defaults(run=import_zbj)
    tender = commands.add_parser("import-tender", help="Import reviewed procurement notices")
    tender.add_argument("input", type=Path)
    tender.add_argument("--keyword-file", type=Path)
    tender.set_defaults(run=import_tender)
    leads = commands.add_parser("search", help="Search local titles and descriptions")
    leads.add_argument("--keyword", action="append", default=[])
    leads.add_argument("--source", choices=["zbj", "tender"])
    leads.add_argument("--keyword-file", type=Path)
    leads.set_defaults(run=search_leads)
    commands.add_parser("sync-entities", help="Resolve source-scoped organization mentions").set_defaults(run=sync_entities)
    identity = commands.add_parser("reconcile", help="Link reviewed organization mentions")
    identity.add_argument("input", type=Path)
    identity.set_defaults(run=reconcile)
    commands.add_parser("export", help="Export normalized data and evidence as JSON").set_defaults(run=export_data)
    research_input = commands.add_parser("import-research", help="Import reviewed research and relationships")
    research_input.add_argument("input", type=Path)
    research_input.add_argument("--format", choices=["manual", "qichacha"], default="manual")
    research_input.set_defaults(run=import_research)
    research = commands.add_parser("research", help="Show a source-backed organization dossier")
    research.add_argument("enterprise_id")
    research.set_defaults(run=show_research)
    scoring = commands.add_parser("qualify", help="Score evidence on six dimensions")
    scoring.add_argument("lead_id", type=int)
    scoring.add_argument("--mention")
    scoring.add_argument("--review", type=Path)
    scoring.set_defaults(run=qualify)
    decision_input = commands.add_parser("import-decision", help="Import reviewed public positions and entry points")
    decision_input.add_argument("input", type=Path)
    decision_input.set_defaults(run=import_decision)
    decision = commands.add_parser("decision", help="Map likely decision functions, with evidence")
    decision.add_argument("enterprise_id")
    decision.set_defaults(run=show_decision)
    solution = commands.add_parser("solution", help="Draft a sourced solution for human review")
    solution.add_argument("lead_id", type=int)
    solution.add_argument("--mention")
    solution.add_argument("--review", type=Path)
    solution.set_defaults(run=generate_solution)
    for command, handler in (("review-drafts", review_drafts), ("record-outreach", record_outreach)):
        entry = commands.add_parser(command)
        entry.add_argument("input", type=Path)
        entry.set_defaults(run=handler)
    history = commands.add_parser("outreach-history", help="Show local approvals and outreach events")
    history.add_argument("lead_id", type=int)
    history.set_defaults(run=show_history)
    cost = commands.add_parser("import-costs", help="Record actual or unknown costs")
    cost.add_argument("input", type=Path)
    cost.set_defaults(run=import_costs)
    commands.add_parser("metrics", help="Show channel volume, outcomes and recorded costs").set_defaults(run=show_metrics)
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

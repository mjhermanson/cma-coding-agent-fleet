"""Command line: python -m roster summary FILE, python -m roster coverage FILE DAY, or python -m roster export FILE."""
from __future__ import annotations

import argparse
import csv
import sys
from datetime import date

from . import io


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog='roster', description='Park ranger shift roster.')
    sub = parser.add_subparsers(dest='command', required=True)
    summary = sub.add_parser('summary', help='weekly summary, one row per ranger')
    summary.add_argument('file')
    coverage = sub.add_parser('coverage', help='rangers at each post on a day')
    coverage.add_argument('file')
    coverage.add_argument('day', help='YYYY-MM-DD')
    export = sub.add_parser('export', help='all shifts as CSV on stdout')
    export.add_argument('file')
    args = parser.parse_args(argv)

    roster = io.load(args.file)
    if args.command == 'summary':
        print(f'{roster.park}: weekly roster')
        for row in roster.summary():
            print(f"{row['name']:<16} {row['badge']:<7} {row['shifts']:>2} shifts {row['hours']:>5} h"
                  f"   average {row['average']:>4} h   longest {row['longest']:>4} h")
    elif args.command == 'export':
        writer = csv.writer(sys.stdout, lineterminator='\n')
        writer.writerow(io.EXPORT_HEADER)
        writer.writerows(io.export_rows(roster))
    else:
        for post, count in sorted(roster.coverage(date.fromisoformat(args.day)).items()):
            print(f'{post:<24} {count}')
    return 0

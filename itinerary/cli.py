"""python3 -m itinerary: export a trip plan the way the desk does."""
import argparse
import sys

from .plan import PlanError, load
from .share import email_link
from .text import to_text


def read_plan(path: str):
    """The plan in a JSON file, or on stdin when the path is "-"."""
    if path == '-':
        return load(sys.stdin)
    with open(path, encoding='utf-8') as fp:
        return load(fp)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog='python3 -m itinerary',
                                 description="Export a Visit Las Vegas trip plan's itinarary.")
    commands = ap.add_subparsers(dest='command', required=True)
    text = commands.add_parser('text', help='the itinerary as plain text')
    text.add_argument('plan', help='a plan JSON file, or - to read it from stdin')
    email = commands.add_parser('email', help='a mailto: link that emails the itinerary')
    email.add_argument('plan', help='a plan JSON file, or - to read it from stdin')
    args = ap.parse_args(argv)
    try:
        plan = read_plan(args.plan)
    except (OSError, PlanError) as e:
        print(f'itinerary: {e}', file=sys.stderr)
        return 1
    if args.command == 'email':
        try:
            print(email_link(plan))
        except ValueError as e:             # a plan too long to email, even with every day left out
            print(f'itinerary: {e}', file=sys.stderr)
            return 1
        return 0
    print(to_text(plan))
    return 0

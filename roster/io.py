"""Reading and writing the roster file (JSON)."""
from __future__ import annotations

import json
from datetime import date, time
from pathlib import Path

from .models import Ranger, Shift
from .roster import Roster


def load(path) -> Roster:
    doc = json.loads(Path(path).read_text())
    rangers = []
    for r in doc['rangers']:
        shifts = [Shift(date.fromisoformat(s['day']), time.fromisoformat(s['start']), time.fromisoformat(s['end']),
                        s['post']) for s in r.get('shifts', [])]
        rangers.append(Ranger(r['name'], r['badge'], shifts))
    return Roster(doc['park'], rangers)


def dumps(roster: Roster) -> str:
    return json.dumps({
        'park': roster.park,
        'rangers': [{
            'name': r.name,
            'badge': r.badge,
            'shifts': [{'day': s.day.isoformat(), 'start': s.start.strftime('%H:%M'), 'end': s.end.strftime('%H:%M'),
                        'post': s.post} for s in r.shifts],
        } for r in roster.rangers],
    }, indent=2)


EXPORT_HEADER = ['ranger', 'badge', 'day', 'start', 'end', 'post', 'hours']


def export_rows(roster: Roster) -> list[list[str]]:
    """One CSV row per shift, ordered by ranger name, then day, then start; hours with one decimal place."""
    rows = [(r, s) for r in roster.rangers for s in r.shifts]
    rows.sort(key=lambda rs: (rs[0].name, rs[1].day, rs[1].start))
    return [[r.name, r.badge, s.day.isoformat(), s.start.strftime('%H:%M'), s.end.strftime('%H:%M'), s.post,
             f'{s.hours:.1f}'] for r, s in rows]

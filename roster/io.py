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

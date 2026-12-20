import io
import json
from pathlib import Path

import pytest

from itinerary.plan import PlanError, from_dict, load

SAMPLE = Path(__file__).resolve().parents[1] / 'data' / 'sample-plan.json'


def sample() -> dict:
    return json.loads(SAMPLE.read_text(encoding='utf-8'))


def test_loads_the_sample_plan():
    plan = load(io.StringIO(SAMPLE.read_text(encoding='utf-8')))
    assert plan.trip == 'Las Vegas'
    assert plan.dates == '2027-01-06 to 2027-01-08'
    assert [d.date for d in plan.days] == ['2027-01-06', '2027-01-07', '2027-01-08']
    assert plan.days[0].items[0] == 'Monorail to the Las Vegas Convention Center'


def test_keeps_the_watch_outs_and_ignores_the_map():
    plan = from_dict(sample())
    assert plan.watch_out == ('Morning lows near 35F; bring a jacket', 'Monorail lines are long at 18:00')
    assert not hasattr(plan, 'stops')


def test_a_plan_needs_days():
    with pytest.raises(PlanError, match='at least one day'):
        from_dict({'trip': 'Las Vegas', 'days': []})


def test_items_must_be_strings():
    d = sample()
    d['days'][0]['items'] = ['Lunch', 42]
    with pytest.raises(PlanError, match='items'):
        from_dict(d)


def test_not_json():
    with pytest.raises(PlanError, match='not JSON'):
        load(io.StringIO('TRIP_PLAN_JSON: {'))

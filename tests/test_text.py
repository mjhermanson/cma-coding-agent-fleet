import json
from pathlib import Path

from itinerary.plan import Day, from_dict
from itinerary.text import day_heading, to_text

SAMPLE = Path(__file__).resolve().parents[1] / 'data' / 'sample-plan.json'


def plan():
    return from_dict(json.loads(SAMPLE.read_text(encoding='utf-8')))


def test_first_line_names_the_trip_dates_and_party():
    assert to_text(plan()).splitlines()[0] == 'Las Vegas · 2027-01-06 to 2027-01-08 · 1 conference attendee'


def test_summary_is_the_second_line():
    assert to_text(plan()).splitlines()[1].startswith('Two days at the convention center')


def test_day_heading_has_the_weekday_date_and_title():
    day = Day(day='Wednesday', date='2027-01-06', title='Show floor and Peppermill dinner', items=())
    assert day_heading(day) == 'Wednesday, Jan 6 · Show floor and Peppermill dinner'


def test_day_heading_without_a_title():
    assert day_heading(Day(day='Friday', date='2027-01-08', title='', items=())) == 'Friday, Jan 8'


def test_each_item_is_a_bullet_under_its_day():
    lines = to_text(plan()).splitlines()
    i = lines.index('Thursday, Jan 7 · Keynotes and a show')
    assert lines[i + 1:i + 4] == ['  - Keynote at 09:00, doors 08:15', '  - Lunch at the convention center',
                                  '  - Show at 19:30 & a late dinner']


def test_days_are_separated_by_a_blank_line():
    text = to_text(plan())
    assert '\n\nWednesday, Jan 6' in text
    assert '\n\nThursday, Jan 7' in text
    assert '\n\nFriday, Jan 8' in text

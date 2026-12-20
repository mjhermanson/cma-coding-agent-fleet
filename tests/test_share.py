import json
import time
from dataclasses import replace
from pathlib import Path
from urllib.parse import parse_qs, quote, unquote, urlsplit

import pytest

from itinerary import email_link
from itinerary.plan import Day, Plan, PlanError, from_dict
from itinerary.share import MAX_URL
from itinerary.text import day_heading, to_text

SAMPLE = Path(__file__).resolve().parents[1] / 'data' / 'sample-plan.json'
UNRESERVED = set('ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-._~%')


def sample() -> dict:
    return json.loads(SAMPLE.read_text(encoding='utf-8'))


def fields(link: str) -> dict:
    """The link's headers, decoded."""
    parts = urlsplit(link)
    assert parts.scheme == 'mailto'
    return {k: v[0] for k, v in parse_qs(parts.query, keep_blank_values=True).items()}


def query(link: str, key: str) -> str:
    """A header's raw, still percent-encoded value."""
    return dict(p.split('=', 1) for p in urlsplit(link).query.split('&'))[key]


def test_a_mailto_link_with_the_trip_dates_in_the_subject():
    link = email_link(from_dict(sample()))
    assert link.startswith('mailto:?subject=Your%20Las%20Vegas%20trip%3A%202027-01-06%20to%202027-01-08&body=')
    assert fields(link)['subject'] == 'Your Las Vegas trip: 2027-01-06 to 2027-01-08'


def test_the_body_is_the_text_itinerary_with_crlf_line_breaks():
    plan = from_dict(sample())
    link = email_link(plan)
    assert '%0D%0A' in link
    assert unquote(query(link, 'body')) == to_text(plan).replace('\n', '\r\n')


def test_everything_but_unreserved_characters_is_percent_encoded_as_utf8():
    link = email_link(from_dict(sample()))
    for key in ('subject', 'body'):
        assert set(query(link, key)) <= UNRESERVED
    body = query(link, 'body')
    assert '%C2%B7' in body          # the · between trip, dates and party
    assert 'Show%20at%2019%3A30%20%26%20a%20late%20dinner' in body
    assert '+' not in link


def test_a_recipient_is_percent_encoded_too():
    link = email_link(from_dict(sample()), to='traveller@example.com')
    assert link.startswith('mailto:traveller%40example.com?subject=')
    assert urlsplit(link).path == 'traveller%40example.com'
    assert email_link(from_dict(sample()), to='a b+c,d@x.com').startswith('mailto:a%20b%2Bc%2Cd%40x.com?subject=')


def test_a_recipient_too_long_for_any_link_is_an_error():
    with pytest.raises(ValueError, match='recipient'):
        email_link(from_dict(sample()), to='x' * MAX_URL + '@example.com')


def test_a_recipient_that_leaves_no_room_for_the_note_is_an_error():
    with pytest.raises(ValueError, match='recipient'):
        email_link(from_dict(sample()), to='x' * (MAX_URL - 100) + '@example.com')


def test_no_dates_no_dates_in_the_subject():
    d = sample()
    del d['dates']
    assert fields(email_link(from_dict(d)))['subject'] == 'Your Las Vegas trip'


def test_undated_days_do_not_crash():
    d = sample()
    del d['dates']
    for day in d['days']:
        day['date'] = ''
    link = email_link(from_dict(d))
    body = fields(link)['body']
    assert 'Wednesday · Show floor and Peppermill dinner\r\n  - Monorail' in body
    assert 'Friday · Hoover Dam morning, flight home' in body


def test_a_malformed_date_still_raises():
    with pytest.raises(ValueError):
        day_heading(Day(day='Thursday', date='Jan 7', title='Keynotes and a show', items=()))


def test_an_undated_day_heading():
    assert day_heading(Day(day='Thursday', date='', title='Keynotes and a show', items=())) == \
        'Thursday · Keynotes and a show'
    assert day_heading(Day(day='Thursday', date='', title='', items=())) == 'Thursday'
    assert day_heading(Day(day='', date='', title='', items=())) == 'Day'


def test_a_short_plan_is_not_truncated():
    link = email_link(from_dict(sample()))
    assert len(link) <= MAX_URL
    assert 'on the desk' not in fields(link)['body']


def long_plan():
    d = sample()
    d['days'] = [{'day': 'Saturday', 'date': f'2027-01-{n:02d}', 'title': f'Day {n} on the Strip',
                  'items': [f'Stop {i} of day {n}, with a long walk between casinos' for i in range(1, 5)]}
                 for n in range(1, 21)]
    return from_dict(d)


def test_a_long_plan_drops_whole_days_from_the_end():
    plan = long_plan()
    assert len(email_link(replace(plan, days=plan.days[:1]))) <= MAX_URL
    link = email_link(plan)
    assert len(link) <= MAX_URL
    body = fields(link)['body']
    shown = [n for n in range(1, 21) if f'Day {n} on the Strip\r\n' in body]
    assert shown == list(range(1, len(shown) + 1))       # the first days, in order
    assert 0 < len(shown) < 20
    last = shown[-1]
    assert f'  - Stop 4 of day {last}, with a long walk between casinos' in body   # the last day is whole
    assert body.endswith(f'\r\n\r\n...and {20 - len(shown)} more day(s) on the desk.')


def test_a_long_plan_keeps_as_many_days_as_fit():
    plan = long_plan()
    shown = email_days(plan)
    longer = replace(plan, days=plan.days[:shown + 1])
    link = email_link(plan)
    body = to_text(longer) + f'\n\n...and {20 - shown - 1} more day(s) on the desk.'
    assert len(link[:link.index('&body=') + 6]) + len(quote(body.replace('\n', '\r\n'), safe='')) > MAX_URL


def test_one_more_day_uses_the_same_note():
    plan = long_plan()
    link = email_link(replace(plan, days=plan.days[:email_days(plan) + 1]))
    assert fields(link)['body'].endswith('\r\n\r\n...and 1 more day(s) on the desk.')


def email_days(plan):
    body = fields(email_link(plan))['body']
    return sum(f'{d.title}\r\n' in body for d in plan.days)


def test_a_plan_too_long_for_any_day_still_fits():
    d = sample()
    d['summary'] = 'A very long summary. ' * 200
    link = email_link(from_dict(d))
    assert len(link) <= MAX_URL
    assert fields(link)['subject'] == 'Your Las Vegas trip: 2027-01-06 to 2027-01-08'
    body = fields(link)['body']
    assert body.endswith('\r\n\r\n...and 3 more day(s) on the desk.')   # the note is whole; the text before it is cut
    assert body.startswith('Las Vegas · 2027-01-06 to 2027-01-08 · 1 conference attendee\r\nA very long summary.')
    assert 'Wednesday' not in body
    assert len(link) > MAX_URL - 10                  # the cut uses the room there is


def test_the_cut_does_not_split_a_line_break_or_a_character():
    d = sample()
    d['summary'] = 'Ünïcödé\n' * 400
    for extra in range(8):
        d['trip'] = 'L' * extra
        body = fields(email_link(from_dict(d)))['body']
        assert '\r\r' not in body and not body.replace('\r\n', '').count('\r')
        assert '\ufffd' not in body


def test_cutting_a_huge_plan_is_quick():
    d = sample()
    d['summary'] = 'A very long summary. ' * 50_000
    start = time.perf_counter()
    link = email_link(from_dict(d))
    assert time.perf_counter() - start < 5
    assert len(link) <= MAX_URL


def test_a_plan_without_days_is_cut_without_a_note():
    with pytest.raises(PlanError, match='at least one day'):   # a loaded plan always has a day ...
        from_dict({**sample(), 'days': []})
    plan = Plan(trip='Las Vegas', dates='', party='', summary='A very long summary. ' * 200,
                days=())                                                   # ... a built one need not
    link = email_link(plan)
    assert len(link) > MAX_URL - 10 and len(link) <= MAX_URL
    body = fields(link)['body']
    assert body.startswith('Las Vegas\r\nA very long summary.')
    assert 'on the desk' not in body
    assert email_link(replace(plan, summary='Short.')) == \
        'mailto:?subject=Your%20Las%20Vegas%20trip&body=Las%20Vegas%0D%0AShort.'


def test_a_plan_without_days_and_a_recipient_too_long_is_an_error():
    plan = Plan(trip='Las Vegas', dates='', party='', summary='Short.', days=())
    with pytest.raises(ValueError, match='recipient'):
        email_link(plan, to='x' * MAX_URL)

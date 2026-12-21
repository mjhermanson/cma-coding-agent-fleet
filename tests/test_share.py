import dataclasses
import json
from pathlib import Path
from urllib.parse import quote, unquote

from itinerary.plan import Day, Plan, from_dict
from itinerary.share import MAX_URL, email_link
from itinerary.text import day_heading, to_text

SAMPLE = Path(__file__).resolve().parents[1] / 'data' / 'sample-plan.json'


def plan():
    return from_dict(json.loads(SAMPLE.read_text(encoding='utf-8')))


def parts(url):
    assert url.startswith('mailto:')
    to, _, query = url[len('mailto:'):].partition('?')
    fields = dict(field.split('=', 1) for field in query.split('&'))
    return to, fields['subject'], fields['body']


def long_plan(days=30):
    return Plan(trip='Las Vegas', dates='2027-01-01 to 2027-01-30', party='2 adults', summary='A long stay.',
                days=tuple(Day(day='', date=f'2027-01-{n:02d}', title=f'Day {n} on the Strip',
                               items=('Breakfast at the café', 'Pool & spa afternoon', 'Show at 19:30'))
                          for n in range(1, days + 1)))


def test_subject_names_the_dates():
    _, subject, _ = parts(email_link(plan()))
    assert subject == 'Your%20Las%20Vegas%20trip%3A%202027-01-06%20to%202027-01-08'


def test_body_is_the_text_itinerary():
    _, _, body = parts(email_link(plan()))
    assert unquote(body) == to_text(plan()).replace('\n', '\r\n')


def test_line_breaks_are_crlf():
    _, _, body = parts(email_link(plan()))
    assert '%0D%0A%0D%0AWednesday%2C%20Jan%206' in body
    assert '%0A' not in body.replace('%0D%0A', '')


def test_only_unreserved_characters_are_left_as_they_are():
    _, subject, body = parts(email_link(plan()))
    for field in (subject, body):
        assert set(field.replace('%', '')) <= set('ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-._~')
    assert '%C2%B7' in body          # the middle dot, as UTF-8
    assert '%26' in body             # "&" in "Show at 19:30 & a late dinner"
    assert '%20' in body and '+' not in body


def test_recipient():
    assert email_link(plan(), to='me@example.com').startswith('mailto:me@example.com?subject=')
    assert email_link(plan()).startswith('mailto:?subject=')


def test_a_short_plan_is_not_truncated():
    url = email_link(plan())
    assert len(url) <= MAX_URL
    assert 'on%20the%20desk' not in url


def test_a_long_plan_drops_days_from_the_end_with_a_note():
    p = long_plan()
    url = email_link(p)
    assert len(url) <= MAX_URL
    body = unquote(parts(url)[2])
    note = body.rsplit('\r\n', 1)[1]
    assert note.startswith('...and ') and note.endswith(' more day(s) on the desk.')
    dropped = int(note.split()[1])
    kept = len(p.days) - dropped
    assert 0 < kept < len(p.days)
    assert day_heading(p.days[kept - 1]) in body
    assert day_heading(p.days[kept]) not in body


def test_as_few_days_as_needed_are_dropped():
    p = long_plan()
    url = email_link(p)
    dropped = int(unquote(parts(url)[2]).rsplit('\r\n', 1)[1].split()[1])
    # keeping one more day, with its own note, would make the link too long
    kept = dataclasses.replace(p, days=p.days[:len(p.days) - dropped + 1])
    body = f'{to_text(kept)}\n\n...and {dropped - 1} more day(s) on the desk.'.replace('\n', '\r\n')
    longer = url.partition('&body=')[0] + '&body=' + quote(body, safe='')
    assert len(longer) > MAX_URL

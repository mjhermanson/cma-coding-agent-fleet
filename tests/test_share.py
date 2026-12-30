import dataclasses
import json
from pathlib import Path

import pytest
from urllib.parse import parse_qs, quote, unquote, urlsplit

from itinerary.plan import Day, Plan, from_dict
from itinerary.share import email_link, subject
from itinerary.text import to_text

SAMPLE = Path(__file__).resolve().parents[1] / 'data' / 'sample-plan.json'
UNRESERVED = set('ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-._~%')


def plan():
    return from_dict(json.loads(SAMPLE.read_text(encoding='utf-8')))


def long_plan(n=30):
    days = tuple(Day(day='', date=f'2027-01-{i:02d}', title=f'Day {i} on the Strip',
                     items=('Breakfast at the café, 08:00', 'Pool & spa until 15:00', 'Dinner and a show at 19:30'))
                 for i in range(1, n + 1))
    return dataclasses.replace(plan(), days=days)


def fields(url):
    parts = urlsplit(url)
    raw = dict(f.split('=', 1) for f in parts.query.split('&'))
    return parts, raw


def test_a_mailto_link_with_subject_and_body():
    parts, raw = fields(email_link(plan()))
    assert parts.scheme == 'mailto'
    assert parts.path == ''
    assert unquote(raw['subject']) == subject(plan())
    assert unquote(raw['body']) == to_text(plan()).replace('\n', '\r\n')


def test_the_subject_names_the_trip_and_its_dates():
    assert subject(plan()) == 'Your Las Vegas trip: 2027-01-06 to 2027-01-08'


def test_the_subject_without_dates():
    assert subject(dataclasses.replace(plan(), dates='')) == 'Your Las Vegas trip'
    assert fields(email_link(dataclasses.replace(plan(), dates='')))[1]['subject'] == 'Your%20Las%20Vegas%20trip'


def test_the_address_goes_before_the_query():
    assert email_link(plan(), to='ann@example.com').startswith('mailto:ann@example.com?subject=')


def test_line_breaks_are_crlf():
    _, raw = fields(email_link(plan()))
    assert '%0D%0A%0D%0AWednesday%2C%20Jan%206' in raw['body']
    assert '%0A' not in raw['body'].replace('%0D%0A', '')


def test_everything_but_unreserved_characters_is_percent_encoded_as_utf8():
    _, raw = fields(email_link(plan()))
    for value in raw.values():
        assert set(value) <= UNRESERVED
    assert raw['subject'] == 'Your%20Las%20Vegas%20trip%3A%202027-01-06%20to%202027-01-08'
    assert '%C2%B7' in raw['body']                  # the middle dot, as UTF-8
    assert 'Show%20at%2019%3A30%20%26%20a%20late%20dinner' in raw['body']


def test_spaces_are_never_plus():
    url = email_link(plan())
    assert '+' not in url
    assert '%20' in url
    assert parse_qs(urlsplit(url).query)['subject'] == [subject(plan())]


def test_a_short_plan_is_not_cut():
    assert 'on%20the%20desk' not in email_link(plan())


def test_a_long_plan_fits_in_2000_characters():
    assert len(email_link(long_plan())) <= 2000
    assert len(email_link(long_plan(), to='ann@example.com')) <= 2000


def test_a_long_plan_drops_whole_days_from_the_end_and_says_so():
    long = long_plan()
    body = unquote(fields(email_link(long))[1]['body'])
    kept = body.count('on the Strip')
    assert 0 < kept < len(long.days)
    assert body.startswith(to_text(dataclasses.replace(long, days=long.days[:kept])).replace('\n', '\r\n'))
    assert body.endswith(f'\r\n\r\n...and {len(long.days) - kept} more days on the desk.')
    last = long.days[kept - 1]
    assert body.count(last.items[-1]) == kept       # the last day kept is whole


def test_as_many_days_as_fit_are_kept():
    long = long_plan()
    url = email_link(long)
    kept = unquote(fields(url)[1]['body']).count('on the Strip')
    head = url[:url.index('&body=') + len('&body=')]
    one_more = to_text(dataclasses.replace(long, days=long.days[:kept + 1]))
    dropped = len(long.days) - kept - 1
    one_more += f'\n\n...and {dropped} more {"day" if dropped == 1 else "days"} on the desk.'
    assert len(head + quote(one_more.replace('\n', '\r\n'), safe='')) > 2000


def test_one_day_dropped_is_singular():
    long = long_plan(7)                             # 7 days are just over 2,000 characters; 6 and the note fit
    url = email_link(long)
    body = unquote(fields(url)[1]['body'])
    assert len(url) <= 2000
    assert body.count('on the Strip') == 6
    assert body.endswith('\r\n\r\n...and 1 more day on the desk.')


def test_several_days_dropped_is_plural():
    url = email_link(long_plan(9))
    body = unquote(fields(url)[1]['body'])
    assert len(url) <= 2000
    assert body.count('on the Strip') == 6
    assert body.endswith('\r\n\r\n...and 3 more days on the desk.')
    assert 'day(s)' not in body


def test_a_plan_with_no_days_and_a_huge_address_is_a_value_error():
    empty = Plan(trip='Las Vegas', dates='2027-01-06 to 2027-01-08', party='', summary='', days=())
    assert email_link(empty).startswith('mailto:?subject=')
    with pytest.raises(ValueError, match='no days to leave out'):
        email_link(empty, to='a' * 2000 + '@example.com')


def test_an_address_too_long_even_without_any_day_is_a_value_error():
    to = 'a' * 1800 + '@example.com'
    with pytest.raises(ValueError, match='even with every day left out'):
        email_link(long_plan(), to=to)
    with pytest.raises(ValueError):
        email_link(plan(), to=to)


def test_a_long_address_still_cuts_days_when_they_can_fit():
    to = 'a' * 600 + '@example.com'
    url = email_link(long_plan(), to=to)
    body = unquote(fields(url)[1]['body'])
    assert len(url) <= 2000
    assert url.startswith(f'mailto:{to}?subject=')
    kept = body.count('on the Strip')
    assert 0 < kept < 30
    assert body.endswith(f'\r\n\r\n...and {30 - kept} more days on the desk.')

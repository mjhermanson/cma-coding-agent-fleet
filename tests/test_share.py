import dataclasses
import json
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

from itinerary import email_link
from itinerary.plan import Day, from_dict
from itinerary import share
from itinerary.share import MAX_URL
from itinerary.text import to_text

SAMPLE = Path(__file__).resolve().parents[1] / 'data' / 'sample-plan.json'
UNRESERVED = set('ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-._~%')


def plan():
    return from_dict(json.loads(SAMPLE.read_text(encoding='utf-8')))


def parts(url):
    """The recipient, the encoded subject and the encoded body of a mailto: link."""
    head, _, query = url.partition('?')
    fields = dict(f.split('=', 1) for f in query.split('&'))
    return head, fields['subject'], fields['body']


def long_plan(n=30):
    day = Day(day='Wednesday', date='2027-01-06', title='A long day on the Strip',
              items=tuple(f'Stop number {i} with a fairly long description' for i in range(6)))
    return dataclasses.replace(plan(), days=(day,) * n)


def test_a_mailto_link_with_the_subject_and_body():
    url = email_link(plan())
    assert url.startswith('mailto:?subject=')
    assert list(parse_qs(urlsplit(url).query)) == ['subject', 'body']


def test_subject_names_the_dates():
    _, subject, _ = parts(email_link(plan()))
    assert subject == 'Your%20Las%20Vegas%20trip%3A%202027-01-06%20to%202027-01-08'


def test_subject_without_dates():
    _, subject, _ = parts(email_link(dataclasses.replace(plan(), dates='')))
    assert unquote(subject) == 'Your Las Vegas trip'


def test_body_is_the_text_with_crlf_line_breaks():
    _, _, body = parts(email_link(plan()))
    assert unquote(body, encoding='utf-8') == to_text(plan()).replace('\n', '\r\n')
    assert '%0D%0A' in body
    assert '\n' not in body and '%0A%0A' not in body


def test_everything_but_unreserved_characters_is_percent_encoded():
    _, subject, body = parts(email_link(plan()))
    assert set(subject) <= UNRESERVED and set(body) <= UNRESERVED
    assert '%20' in body and '+' not in body
    assert '%C2%B7' in body          # the middle dot, as UTF-8
    assert '%26' in body             # "Show at 19:30 & a late dinner" does not split the query


def test_recipient():
    head, _, _ = parts(email_link(plan(), to='traveller@example.com'))
    assert head == 'mailto:traveller@example.com'


def test_recipient_is_encoded():
    head, _, _ = parts(email_link(plan(), to='a b?c@example.com'))
    assert head == 'mailto:a%20b%3Fc@example.com'


def test_a_short_plan_is_not_truncated():
    url = email_link(plan())
    assert len(url) <= MAX_URL
    assert 'more%20day' not in url


def test_a_long_plan_drops_whole_days_from_the_end():
    p = long_plan()
    url = email_link(p)
    assert len(url) <= MAX_URL
    body = unquote(parts(url)[2]).replace('\r\n', '\n')
    text, _, note = body.rpartition('\n\n')
    kept = text.count('Wednesday, Jan 6')
    assert 0 < kept < len(p.days)
    assert text == to_text(dataclasses.replace(p, days=p.days[:kept]))
    assert note == f'...and {len(p.days) - kept} more days on the desk.'


def test_one_more_day_is_singular():
    two_days = long_plan(2)
    for size in range(0, MAX_URL, 10):    # a summary long enough that the second day no longer fits
        p = dataclasses.replace(two_days, summary='x' * size)
        url = email_link(p)
        if 'more%20day' in url:
            break
    assert len(url) <= MAX_URL
    assert unquote(url).endswith('\r\n\r\n...and 1 more day on the desk.')


def test_the_link_keeps_as_many_days_as_fit():
    p = long_plan()
    url = email_link(p)
    kept = unquote(url).count('Wednesday, Jan 6')
    one_more = url.replace(share._encode(f'...and {len(p.days) - kept} more days'),
                           share._encode(to_text(dataclasses.replace(p, days=p.days[kept:kept + 1]))
                                         .split('\n', 3)[3] + f'\n\n...and {len(p.days) - kept - 1} more days'))
    assert len(one_more) > MAX_URL


def test_never_longer_than_2000_characters():
    assert MAX_URL == 2000
    for n in (1, 5, 30, 200):
        assert len(email_link(long_plan(n), to='traveller@example.com')) <= 2000
    huge = dataclasses.replace(plan(), summary='é' * 5000)
    assert len(email_link(huge)) <= 2000

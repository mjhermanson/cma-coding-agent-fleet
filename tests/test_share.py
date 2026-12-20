import json
from pathlib import Path
from urllib.parse import unquote

import pytest

from itinerary import share
from itinerary.plan import Plan, from_dict
from itinerary.share import MAX_URL, _url, email_link
from itinerary.text import to_text

SAMPLE = Path(__file__).resolve().parents[1] / 'data' / 'sample-plan.json'


def sample():
    return json.loads(SAMPLE.read_text(encoding='utf-8'))


def plan():
    return from_dict(sample())


def parts(url):
    head, query = url.split('?', 1)
    fields = dict(field.split('=', 1) for field in query.split('&'))
    return head, fields


def long_plan(days=30):
    d = sample()
    d['days'] = [{'day': 'Wednesday', 'date': f'2027-01-{i:02d}', 'title': f'Day number {i}',
                  'items': [f'Item {j} of day {i}, with some words to make it longer' for j in range(1, 4)]}
                 for i in range(1, days + 1)]
    return from_dict(d)


def test_it_is_a_mailto_link_to_the_address():
    head, _ = parts(email_link(plan(), to='me@example.com'))
    assert head == 'mailto:me@example.com'
    assert parts(email_link(plan()))[0] == 'mailto:'


def test_subject_names_the_dates():
    _, fields = parts(email_link(plan()))
    assert fields['subject'] == 'Your%20Las%20Vegas%20trip%3A%202027-01-06%20to%202027-01-08'
    assert unquote(fields['subject']) == 'Your Las Vegas trip: 2027-01-06 to 2027-01-08'


def test_body_is_the_text_with_crlf_line_breaks():
    _, fields = parts(email_link(plan()))
    body = fields['body']
    assert '%0D%0A' in body
    assert unquote(body) == to_text(plan()).replace('\n', '\r\n')


def test_encoding_is_strict_utf8_with_space_as_percent_20():
    url = email_link(plan())
    _, fields = parts(url)
    assert ' ' not in url and '+' not in url and '\n' not in url
    assert '%C2%B7' in fields['body']   # the middle dot, in UTF-8
    assert '%26' in fields['body']      # "Show at 19:30 & a late dinner"
    assert url.isascii()


def test_a_short_plan_is_not_truncated():
    url = email_link(plan())
    assert len(url) <= MAX_URL
    assert 'more%20day' not in url


def test_a_long_plan_drops_whole_days_from_the_end():
    p = long_plan()
    url = email_link(p)
    body = unquote(parts(url)[1]['body'])
    kept = [d for d in p.days if f'Day number {int(d.date[-2:])}\r\n' in body]
    assert 0 < len(kept) < len(p.days)
    assert kept == list(p.days[:len(kept)])
    assert body.endswith(f'\r\n\r\n...and {len(p.days) - len(kept)} more day(s) on the desk.')
    last = kept[-1]
    assert body.count(f'of day {int(last.date[-2:])},') == 3   # the last day kept is whole


def test_the_link_is_never_longer_than_the_limit():
    for days in (1, 5, 10, 20, 31):
        assert len(email_link(long_plan(days), to='someone@example.com')) <= MAX_URL


def test_a_huge_summary_still_fits_the_limit():
    p = from_dict({**sample(), 'summary': 'Très long résumé · ' * 300})
    url = email_link(p)
    assert len(url) <= MAX_URL
    body = unquote(parts(url)[1]['body'], errors='strict')
    assert body.endswith('\r\n\r\n...and 3 more day(s) on the desk.')


def no_days(summary):
    return Plan(trip='Las Vegas', dates='2027-01-06 to 2027-01-08', party='', summary=summary, days=())


def test_zero_days_and_a_huge_summary_is_cut_to_the_limit():
    url = email_link(no_days('Très long résumé · ' * 300))
    assert len(url) <= MAX_URL
    body = unquote(parts(url)[1]['body'], errors='strict')
    assert body.startswith('Las Vegas · 2027-01-06 to 2027-01-08\r\nTrès long résumé')
    assert body.endswith('...')


def test_the_cut_keeps_as_much_of_the_body_as_fits():
    summary = 'Très long résumé · ' * 300
    url = email_link(no_days(summary))
    body = unquote(parts(url)[1]['body'])[:-len('...')]
    text = to_text(no_days(summary))
    assert text.startswith(body.replace('\r\n', '\n'))
    one_more = text[:len(body.replace('\r\n', '\n')) + 1]
    assert len(_url('', 'Your Las Vegas trip: 2027-01-06 to 2027-01-08', one_more + '...')) > MAX_URL


def test_a_huge_summary_with_days_cuts_quickly(monkeypatch):
    calls = []

    def counted_url(*args):
        calls.append(args)
        return _url(*args)

    monkeypatch.setattr(share, '_url', counted_url)
    p = from_dict({**sample(), 'summary': 'Très long résumé · ' * 20000})
    url = email_link(p)
    assert len(calls) <= 30
    assert len(url) <= MAX_URL
    assert unquote(parts(url)[1]['body']).endswith('...\r\n\r\n...and 3 more day(s) on the desk.')


def test_an_address_and_subject_too_long_for_the_link_is_a_value_error():
    with pytest.raises(ValueError, match='longer than 2000'):
        email_link(plan(), to='a' * MAX_URL + '@example.com')


def test_a_plan_with_no_dates_has_a_plain_subject():
    _, fields = parts(email_link(from_dict({**sample(), 'dates': ''})))
    assert fields['subject'] == 'Your%20Las%20Vegas%20trip'
    assert unquote(fields['subject']) == 'Your Las Vegas trip'

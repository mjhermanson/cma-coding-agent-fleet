import json
from pathlib import Path
from urllib.parse import unquote, urlsplit

from itinerary.plan import Day, Plan, from_dict
from itinerary.share import MAX_URL, email_link
from itinerary.text import to_text

SAMPLE = Path(__file__).resolve().parents[1] / 'data' / 'sample-plan.json'


def plan():
    return from_dict(json.loads(SAMPLE.read_text(encoding='utf-8')))


def body(url):
    query = urlsplit(url).query
    assert query.startswith('body=')
    return unquote(query[len('body='):])


def long_plan(days=40):
    return Plan(trip='Las Vegas', dates='2027-01-06 to 2027-02-14', party='2 adults', summary='A long stay.',
                days=tuple(Day(day='', date=f'2027-01-{(i % 28) + 1:02d}', title=f'Day {i + 1} on the Strip',
                               items=('Breakfast at the café', 'Pool & spa until 15:00', 'Dinner, then a show'))
                           for i in range(days)))


def test_a_short_plan_is_the_whole_itinerary_with_crlf_line_breaks():
    url = email_link(plan())
    assert url.startswith('mailto:?body=')
    assert body(url) == to_text(plan()).replace('\n', '\r\n')
    assert '%0D%0A' in url


def test_everything_but_unreserved_characters_is_percent_encoded():
    url = email_link(plan())
    query = url[len('mailto:?body='):]
    assert ' ' not in query and '\n' not in query and '&' not in query and '·' not in query
    assert '%20' in query and '%C2%B7' in query and '%26' in query


def test_the_recipient_goes_before_the_query():
    assert email_link(plan(), to='guest@example.com').startswith('mailto:guest@example.com?body=')


def test_a_long_plan_drops_whole_days_from_the_end_and_says_how_many():
    p = long_plan()
    assert len('mailto:?body=') + len(to_text(p)) > MAX_URL  # it really is too long
    url = email_link(p)
    assert len(url) <= MAX_URL
    text = body(url).replace('\r\n', '\n')
    kept = text.count(' on the Strip')
    assert 0 < kept < len(p.days)
    assert text.endswith(f'\n\n...and {len(p.days) - kept} more days on the desk.')
    assert text.startswith(to_text(Plan(p.trip, p.dates, p.party, p.summary, p.days[:kept])))


def test_one_day_cut_says_day_not_days():
    p = long_plan()
    # find the shortest plan that is cut, which drops exactly one day
    n = next(n for n in range(1, len(p.days) + 1)
             if 'more' in body(email_link(Plan(p.trip, p.dates, p.party, p.summary, p.days[:n]))))
    url = email_link(Plan(p.trip, p.dates, p.party, p.summary, p.days[:n]))
    assert len(url) <= MAX_URL
    assert body(url).endswith('...and 1 more day on the desk.')


def test_a_summary_too_long_for_any_day_still_gives_a_short_link():
    p = Plan('Las Vegas', '', '', 'x' * 3000, (Day('', '2027-01-06', 'Arrive', ()),))
    url = email_link(p)
    assert len(url) <= MAX_URL
    assert body(url) == '...and 1 more day on the desk.'

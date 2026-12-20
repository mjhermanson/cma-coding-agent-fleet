"""A trip plan as a mailto: link: what the desk's Email this itinerary button opens."""
import dataclasses
from urllib.parse import quote

from .plan import Plan
from .text import to_text

MAX_URL = 2000  # the longest mailto: link mail clients and browsers reliably open


def _encode(s: str, safe: str = '') -> str:
    """Strict UTF-8 percent-encoding, a space as %20 and each line break as %0D%0A."""
    return quote(s.replace('\r\n', '\n').replace('\n', '\r\n'), safe=safe, encoding='utf-8')


def _url(to: str, subject: str, body: str) -> str:
    return f'mailto:{_encode(to, safe="@,")}?subject={_encode(subject)}&body={_encode(body)}'


def _cut(to: str, subject: str, body: str, more: str) -> str:
    """The longest link whose body is a start of body, then "..." and more; ValueError when none fits."""
    room = MAX_URL - len(_url(to, subject, f'...{more}'))
    # Estimate the cut from each character's encoded length, then trim or extend it a character at a time.
    kept, used = 0, 0
    for ch in body:
        used += len(_encode(ch))
        if used > room:
            break
        kept += 1
    url = _url(to, subject, f'{body[:kept]}...{more}')
    while len(url) > MAX_URL and kept:
        kept -= 1
        url = _url(to, subject, f'{body[:kept]}...{more}')
    while kept < len(body):
        longer = _url(to, subject, f'{body[:kept + 1]}...{more}')
        if len(longer) > MAX_URL:
            break
        kept += 1
        url = longer
    if len(url) > MAX_URL:
        raise ValueError(f'the address and subject alone make the link longer than {MAX_URL} characters')
    return url


def email_link(plan: Plan, to: str = '') -> str:
    """A mailto: link with the itinerary as its body, at most MAX_URL characters.

    When the whole itinerary does not fit, whole days are dropped from the end and the body says how many are left.
    Raises ValueError when not even the address and subject fit.
    """
    subject = f'Your Las Vegas trip: {plan.dates}' if plan.dates else 'Your Las Vegas trip'
    body = to_text(plan)
    more = ''
    url = _url(to, subject, body)
    for kept in range(len(plan.days) - 1, -1, -1):
        if len(url) <= MAX_URL:
            return url
        body = to_text(dataclasses.replace(plan, days=plan.days[:kept]))
        more = f'\n\n...and {len(plan.days) - kept} more day(s) on the desk.'
        url = _url(to, subject, body + more)
    if len(url) <= MAX_URL:
        return url
    # Not even the opening lines fit: cut the body.
    return _cut(to, subject, body, more)

"""A trip plan as an email: what the desk's Email this itinerary button opens (an RFC 6068 mailto: link)."""
import dataclasses
from urllib.parse import quote

from .plan import Plan
from .text import to_text

MAX_URL = 2000  # longer mailto: links are cut off by some browsers and mail clients


def _encode(s: str, safe: str = '') -> str:
    """Percent-encode as UTF-8, keeping only the unreserved characters; a space becomes %20."""
    return quote(s, safe=safe, encoding='utf-8')


def _url(to: str, subject: str, body: str) -> str:
    body = body.replace('\r\n', '\n').replace('\n', '\r\n')
    return f'mailto:{_encode(to, "@")}?subject={_encode(subject)}&body={_encode(body)}'


def email_link(plan: Plan, to: str = '') -> str:
    """A mailto: link with the itinerary as its body, at most MAX_URL characters.

    When the whole itinerary does not fit, as few days as needed are dropped from the end and a note says how many.
    """
    subject = f'Your Las Vegas trip: {plan.dates}' if plan.dates else 'Your Las Vegas trip'
    url = _url(to, subject, to_text(plan))
    for dropped in range(1, len(plan.days) + 1):
        if len(url) <= MAX_URL:
            break
        kept = dataclasses.replace(plan, days=plan.days[:len(plan.days) - dropped])
        body = f'{to_text(kept)}\n\n...and {dropped} more day(s) on the desk.'
        url = _url(to, subject, body)
    return url

"""A trip plan as an email: the mailto: link behind the desk's Email this itinerary button."""
from dataclasses import replace
from urllib.parse import quote

from .plan import Plan
from .text import to_text

MAX_URL = 2000  # the longest mailto: link mail clients and browsers reliably open


def _url(to: str, text: str) -> str:
    """A mailto: link (RFC 6068) with the text as its body, line breaks as CRLF."""
    body = quote(text.replace('\n', '\r\n'), safe='')
    return f"mailto:{quote(to, safe='@')}?body={body}"


def _more(n: int) -> str:
    return f"...and {n} more day{'' if n == 1 else 's'} on the desk."


def email_link(plan: Plan, to: str = '') -> str:
    """A mailto: link with the itinerary as its body, at most MAX_URL characters long.

    When the whole itinerary does not fit, whole days are dropped from the end and a note says how many are left
    on the desk.
    """
    url = _url(to, to_text(plan))
    kept = len(plan.days)
    while len(url) > MAX_URL and kept > 0:
        kept -= 1
        text = to_text(replace(plan, days=plan.days[:kept]))
        url = _url(to, f'{text}\n\n{_more(len(plan.days) - kept)}')
    if len(url) > MAX_URL:  # even the trip line and summary alone are too long: keep only the note
        url = _url(to, _more(len(plan.days)))
    return url

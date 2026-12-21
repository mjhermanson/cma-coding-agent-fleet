"""A trip plan as an email: what the desk's Email this itinerary button opens (an RFC 6068 mailto: link)."""
import dataclasses
from urllib.parse import quote

from .plan import Plan
from .text import to_text

MAX_URL = 2000  # the longest mailto: link the desk hands to a mail client


def _encode(s: str, safe: str = '') -> str:
    """Line breaks as CRLF, then everything but the unreserved characters percent-encoded as UTF-8."""
    return quote(s.replace('\r\n', '\n').replace('\n', '\r\n'), safe=safe, encoding='utf-8')


def subject(plan: Plan) -> str:
    """The email's subject, such as "Your Las Vegas trip: 2027-01-06 to 2027-01-08"."""
    return f'Your Las Vegas trip: {plan.dates}' if plan.dates else 'Your Las Vegas trip'


def _url(to: str, subj: str, body: str) -> str:
    return f'mailto:{_encode(to, safe="@")}?subject={_encode(subj)}&body={_encode(body)}'


def _body(plan: Plan, kept: int) -> str:
    text = to_text(dataclasses.replace(plan, days=plan.days[:kept]))
    dropped = len(plan.days) - kept
    if dropped:
        text += f'\n\n...and {dropped} more day{"s" if dropped > 1 else ""} on the desk.'
    return text


def email_link(plan: Plan, to: str = '') -> str:
    """A mailto: link to the itinerary as plain text, at most MAX_URL characters.

    When the whole itinerary does not fit, whole days are dropped from the end and the body says how many more
    days are on the desk.
    """
    to, subj = to.strip(), subject(plan)
    for kept in range(len(plan.days), -1, -1):
        url = _url(to, subj, _body(plan, kept))
        if len(url) <= MAX_URL:
            return url
    # Even without days the text is too long (a very long summary): cut the body to fit, a character at a time.
    body = _body(plan, 0)
    while body and len(_url(to, subj, body)) > MAX_URL:
        body = body[:-1]
    return _url(to, subj, body)

"""A trip plan as a link: what the desk's Email this itinerary button opens (an RFC 6068 mailto: URL)."""
from dataclasses import replace
from itertools import accumulate
from urllib.parse import quote

from .plan import Plan
from .text import to_text

MAX_URL = 2000  # longer links are cut off by some browsers and mail clients


def _crlf(s: str) -> str:
    return s.replace('\r\n', '\n').replace('\n', '\r\n')


def _encode(s: str) -> str:
    """Percent-encode everything but the unreserved characters, as UTF-8, with CRLF line breaks."""
    return quote(_crlf(s), safe='')


def _fit(text: str, room: int) -> str:
    """The longest start of text whose encoding takes at most room characters, never ending inside a CRLF."""
    text = _crlf(text)
    sizes = list(accumulate(len(quote(c, safe='')) for c in text))
    n = next((i for i, size in enumerate(sizes) if size > room), len(text))
    return text[:n - 1] if text[:n].endswith('\r') else text[:n]


def email_link(plan: Plan, to: str = '') -> str:
    """A mailto: link with the itinerary as its body, at most MAX_URL characters long.

    Whole days are dropped from the end to keep it short, and the body then ends with a note of how many more days
    there are; if not even the start of the itinerary fits, its text is cut before that note. Raises ValueError
    when the recipient (with the subject) leaves no room for the note.
    """
    subject = f'Your Las Vegas trip: {plan.dates}' if plan.dates else 'Your Las Vegas trip'
    head = f'mailto:{quote(to, safe="")}?subject={_encode(subject)}&body='
    text, note = to_text(plan), ''
    for kept in range(len(plan.days) - 1, -1, -1):
        if len(head) + len(_encode(text)) + len(note) <= MAX_URL:
            break
        text = to_text(replace(plan, days=plan.days[:kept]))
        note = _encode(f'\n\n...and {len(plan.days) - kept} more day(s) on the desk.')
    room = MAX_URL - len(head) - len(note)
    if room < 0:
        raise ValueError(f'the recipient is too long for a {MAX_URL}-character mailto: link')
    return head + _encode(_fit(text, room)) + note  # when not even the start fits, the text itself is cut

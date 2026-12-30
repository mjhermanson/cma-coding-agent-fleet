"""A trip plan as a mailto: link (RFC 6068): what the desk's Email this itinerary button opens."""
import dataclasses
from urllib.parse import quote

from .plan import Plan
from .text import to_text

MAX_URL = 2000  # longer mailto: links are cut off by some browsers and mail clients


def _encode(text: str) -> str:
    """Text as an RFC 6068 hfvalue: CRLF line breaks, everything but unreserved characters percent-encoded as UTF-8."""
    return quote(text.replace('\r\n', '\n').replace('\n', '\r\n'), safe='')


def subject(plan: Plan) -> str:
    """The email's subject: "Your Las Vegas trip: 2027-01-06 to 2027-01-08", or "Your Las Vegas trip" with no dates."""
    return f'Your Las Vegas trip: {plan.dates}' if plan.dates else 'Your Las Vegas trip'


def _note(dropped: int) -> str:
    """The line that ends a cut body, such as "...and 3 more days on the desk."."""
    return f'...and {dropped} more {"day" if dropped == 1 else "days"} on the desk.'


def email_link(plan: Plan, to: str = '') -> str:
    """A mailto: link with the itinerary as its body, at most MAX_URL characters.

    When the whole itinerary does not fit, whole days are dropped from the end and the body ends with a note
    saying how many more days are on the desk. ValueError when even the plan without any of its days does not fit.
    """
    head = f'mailto:{quote(to, safe="@")}?subject={_encode(subject(plan))}&body='
    url = head + _encode(to_text(plan))
    if len(url) <= MAX_URL:
        return url
    for kept in range(len(plan.days) - 1, -1, -1):
        dropped = len(plan.days) - kept
        text = to_text(dataclasses.replace(plan, days=plan.days[:kept]))
        url = head + _encode(text + '\n\n' + _note(dropped))
        if len(url) <= MAX_URL:
            return url
    if plan.days:
        raise ValueError(f'the email link is over {MAX_URL} characters even with every day left out')
    raise ValueError(f'the email link is over {MAX_URL} characters and the plan has no days to leave out')

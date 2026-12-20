"""A trip plan as plain text: what the desk's Copy itinerary button puts on the clipboard."""
import datetime

from .plan import Day, Plan


def day_heading(day: Day) -> str:
    """A day's heading, such as "Wednesday, Jan 6 · Show floor and Peppermill dinner".

    A day without a date (date "") is headed by its weekday as the plan names it, such as "Wednesday".
    """
    if day.date:
        d = datetime.date.fromisoformat(day.date)
        heading = f'{d:%A}, {d:%b} {d.day}'
    else:
        heading = day.day
    return ' · '.join(x for x in (heading, day.title) if x) or 'Day'


def to_text(plan: Plan) -> str:
    """The whole itinerary: a line naming the trip, the summary, then each day with its items as bullets."""
    lines = [' · '.join(x for x in (plan.trip, plan.dates, plan.party) if x)]
    if plan.summary:
        lines.append(plan.summary)
    for day in plan.days:
        lines.append('')
        lines.append(day_heading(day))
        lines.extend(f'  - {item}' for item in day.items)
    return '\n'.join(lines)

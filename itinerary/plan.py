"""A trip plan, as the Visit Las Vegas desk's coordinator writes it (its TRIP_PLAN_JSON line).

Only what an itinerary needs is kept: the trip, its dates and party, the summary, the days and the watch-outs. The
map's stops and the list of specialists are ignored.
"""
import json
from dataclasses import dataclass


class PlanError(ValueError):
    """The JSON is not a trip plan."""


@dataclass(frozen=True)
class Day:
    day: str                # the weekday as the plan names it, such as "Wednesday"
    date: str               # YYYY-MM-DD, or "" when the planner could not tell
    title: str              # at most six words, such as "Show floor and Peppermill dinner"
    items: tuple[str, ...]


@dataclass(frozen=True)
class Plan:
    trip: str
    dates: str
    party: str
    summary: str
    days: tuple[Day, ...]
    watch_out: tuple[str, ...] = ()


def _text(d: dict, key: str) -> str:
    value = d.get(key)
    if value is None:
        return ''
    if not isinstance(value, str):
        raise PlanError(f'"{key}" must be a string')
    return value.strip()


def _strings(d: dict, key: str) -> tuple[str, ...]:
    value = d.get(key) or []
    if not isinstance(value, list) or not all(isinstance(x, str) for x in value):
        raise PlanError(f'"{key}" must be a list of strings')
    return tuple(x.strip() for x in value if x.strip())


def from_dict(d) -> Plan:
    """A plan from the parsed JSON object."""
    if not isinstance(d, dict):
        raise PlanError('a plan is a JSON object')
    days = d.get('days')
    if not isinstance(days, list) or not days:
        raise PlanError('a plan needs at least one day')
    parsed = []
    for i, day in enumerate(days, 1):
        if not isinstance(day, dict):
            raise PlanError(f'day {i} must be an object')
        parsed.append(Day(day=_text(day, 'day'), date=_text(day, 'date'), title=_text(day, 'title'),
                          items=_strings(day, 'items')))
    return Plan(trip=_text(d, 'trip') or 'Las Vegas', dates=_text(d, 'dates'), party=_text(d, 'party'),
                summary=_text(d, 'summary'), days=tuple(parsed), watch_out=_strings(d, 'watch_out'))


def load(fp) -> Plan:
    """A plan from an open file of JSON."""
    try:
        data = json.load(fp)
    except json.JSONDecodeError as e:
        raise PlanError(f'not JSON: {e.msg} (line {e.lineno})') from None
    return from_dict(data)

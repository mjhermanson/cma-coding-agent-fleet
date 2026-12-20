"""The roster: who works where and when, and the weekly summary the duty officer prints."""
from __future__ import annotations

from collections import Counter
from datetime import date

from .models import Ranger, Shift

MAX_WEEKLY_HOURS = 48


class RosterError(ValueError):
    """A change that would break the roster's rules."""


class Roster:
    def __init__(self, park: str, rangers: list[Ranger] | None = None):
        self.park = park
        self.rangers: list[Ranger] = list(rangers or [])

    def add_ranger(self, name: str, badge: str) -> Ranger:
        if any(r.badge == badge for r in self.rangers):
            raise RosterError(f'badge {badge} is already on the roster')
        ranger = Ranger(name, badge)
        self.rangers.append(ranger)
        return ranger

    def find(self, name: str) -> Ranger | None:
        """The ranger with this name, ignoring case, or None."""
        return next((r for r in self.rangers if r.name.casefold() == name.casefold()), None)

    def assign(self, badge: str, shift: Shift) -> None:
        ranger = self._by_badge(badge)
        if any(s.day == shift.day for s in ranger.shifts):
            raise RosterError(f'{ranger.name} already has a shift on {shift.day}')
        if self.hours_for(badge) + shift.hours > MAX_WEEKLY_HOURS:
            raise RosterError(f'{ranger.name} would work more than {MAX_WEEKLY_HOURS} hours')
        ranger.shifts.append(shift)

    def hours_for(self, badge: str) -> float:
        return sum(s.hours for s in self._by_badge(badge).shifts)

    def coverage(self, day: date) -> Counter:
        """How many rangers are posted at each post on a day."""
        return Counter(s.post for r in self.rangers for s in r.shifts if s.day == day)

    def summary(self) -> list[dict]:
        """One row per ranger, by name, for the weekly print-out."""
        rows = []
        for r in sorted(self.rangers, key=lambda r: r.name):
            total = sum(s.hours for s in r.shifts)
            rows.append({
                'name': r.name,
                'badge': r.badge,
                'shifts': len(r.shifts),
                'hours': round(total, 1),
                'average': round(total / len(r.shifts), 1),
                'longest': round(max(s.hours for s in r.shifts), 1),
            })
        return rows

    def _by_badge(self, badge: str) -> Ranger:
        for r in self.rangers:
            if r.badge == badge:
                return r
        raise RosterError(f'no ranger with badge {badge}')

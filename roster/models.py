"""Rangers and their shifts."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta


@dataclass(frozen=True)
class Shift:
    day: date
    start: time
    end: time
    post: str  # where the ranger patrols, such as "Glacier Point"

    @property
    def hours(self) -> float:
        """Length of the shift in hours; a shift that ends at or before its start runs past midnight."""
        start = datetime.combine(self.day, self.start)
        end = datetime.combine(self.day, self.end)
        if end <= start:
            end += timedelta(days=1)
        return (end - start).total_seconds() / 3600


@dataclass
class Ranger:
    name: str
    badge: str
    shifts: list[Shift] = field(default_factory=list)

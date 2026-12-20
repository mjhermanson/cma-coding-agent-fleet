from datetime import date, time

import pytest

from roster import MAX_WEEKLY_HOURS, Roster, RosterError, Shift


def shift(day, start, end, post='Glacier Point'):
    return Shift(date(2027, 1, day), time(start), time(end), post)


@pytest.fixture
def roster():
    r = Roster('Yosemite National Park')
    r.add_ranger('Ana Diaz', 'YO-114')
    r.add_ranger('Lee Park', 'YO-130')
    r.assign('YO-114', shift(4, 7, 15))
    r.assign('YO-114', shift(5, 7, 15, 'Tuolumne Meadows'))
    r.assign('YO-130', shift(4, 6, 14))
    return r


def test_duplicate_badge_is_refused(roster):
    with pytest.raises(RosterError):
        roster.add_ranger('Someone Else', 'YO-114')


def test_one_shift_a_day(roster):
    with pytest.raises(RosterError):
        roster.assign('YO-114', shift(4, 16, 20))


def test_weekly_cap(roster):
    r = Roster('Yosemite National Park')
    r.add_ranger('Sam Okafor', 'YO-121')
    for day in range(4, 8):
        r.assign('YO-121', shift(day, 6, 18))
    assert r.hours_for('YO-121') == MAX_WEEKLY_HOURS
    with pytest.raises(RosterError):
        r.assign('YO-121', shift(8, 6, 8))


def test_unknown_badge(roster):
    with pytest.raises(RosterError):
        roster.hours_for('YO-999')


def test_find(roster):
    assert roster.find('Lee Park').badge == 'YO-130'
    assert roster.find('Nobody') is None


def test_coverage(roster):
    assert roster.coverage(date(2027, 1, 4)) == {'Glacier Point': 2}


def test_summary(roster):
    rows = roster.summary()
    assert [r['name'] for r in rows] == ['Ana Diaz', 'Lee Park']
    assert rows[0] == {'name': 'Ana Diaz', 'badge': 'YO-114', 'shifts': 2, 'hours': 16.0, 'average': 8.0,
                       'longest': 8.0}


def test_summary_ranger_without_shifts(roster):
    roster.add_ranger('Kai Moreno', 'YO-142')
    rows = roster.summary()
    assert rows[1] == {'name': 'Kai Moreno', 'badge': 'YO-142', 'shifts': 0, 'hours': 0, 'average': 0,
                       'longest': 0}

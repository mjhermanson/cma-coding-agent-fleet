from datetime import date, time

from roster import Shift


def test_day_shift_hours():
    assert Shift(date(2027, 1, 4), time(7), time(15), 'Glacier Point').hours == 8


def test_half_hours():
    assert Shift(date(2027, 1, 4), time(7, 30), time(12), 'Tioga Road').hours == 4.5


def test_overnight_shift_hours():
    assert Shift(date(2027, 1, 4), time(22), time(6), 'Tuolumne Meadows').hours == 8.0

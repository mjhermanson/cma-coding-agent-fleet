from pathlib import Path

from roster import io

DATA = Path(__file__).resolve().parents[1] / 'data' / 'roster.json'


def test_load_sample():
    r = io.load(DATA)
    assert r.park == 'Yosemite National Park'
    assert len(r.rangers) == 4


def test_round_trip(tmp_path):
    r = io.load(DATA)
    out = tmp_path / 'roster.json'
    out.write_text(io.dumps(r))
    again = io.load(out)
    assert [x.name for x in again.rangers] == [x.name for x in r.rangers]
    assert again.rangers[0].shifts == r.rangers[0].shifts


def test_export_rows_order_format_tie_break_and_skip():
    from datetime import date, time

    from roster.models import Ranger, Shift
    from roster.roster import Roster

    r = Roster('Park', [
        Ranger('Zoe', 'Z-1', [Shift(date(2027, 1, 2), time(8, 0), time(9, 30), 'B'),
                              Shift(date(2027, 1, 1), time(8, 0), time(16, 20), 'A')]),
        Ranger('Idle', 'I-1', []),
        Ranger('Abe', 'A-1', [Shift(date(2027, 1, 3), time(14, 0), time(18, 0), 'D'),
                              Shift(date(2027, 1, 3), time(7, 0), time(11, 0), 'C')]),
    ])
    assert io.export_rows(r) == [
        ['Abe', 'A-1', '2027-01-03', '07:00', '11:00', 'C', '4.0'],
        ['Abe', 'A-1', '2027-01-03', '14:00', '18:00', 'D', '4.0'],
        ['Zoe', 'Z-1', '2027-01-01', '08:00', '16:20', 'A', '8.3'],
        ['Zoe', 'Z-1', '2027-01-02', '08:00', '09:30', 'B', '1.5'],
    ]

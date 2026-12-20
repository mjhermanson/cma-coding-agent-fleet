import csv
import io
from pathlib import Path

from roster.cli import main

DATA = Path(__file__).resolve().parents[1] / 'data' / 'roster.json'


def test_coverage(capsys):
    assert main(['coverage', str(DATA), '2027-01-04']) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines == ['Glacier Point            1', 'Valley Visitor Center    1']


def test_export(capsys):
    assert main(['export', str(DATA)]) == 0
    rows = list(csv.reader(io.StringIO(capsys.readouterr().out)))
    assert rows[0] == ['ranger', 'badge', 'day', 'start', 'end', 'post', 'hours']
    assert rows[1] == ['Ana Diaz', 'YO-114', '2027-01-04', '07:00', '15:00', 'Glacier Point', '8.0']
    assert len(rows) == 1 + 10
    keys = [(r[0], r[2]) for r in rows[1:]]
    assert keys == sorted(keys)
    assert [r[0] for r in rows[1:]][4] == 'Lee Park'
    assert 'Jordan Reyes' not in [r[0] for r in rows]
    assert ['Sam Okafor', 'YO-121', '2027-01-06', '22:00', '06:00', 'Night patrol, Valley Loop', '8.0'] in rows

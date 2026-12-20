from pathlib import Path

from roster.cli import main

DATA = Path(__file__).resolve().parents[1] / 'data' / 'roster.json'


def test_coverage(capsys):
    assert main(['coverage', str(DATA), '2027-01-04']) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines == ['Glacier Point            1', 'Valley Visitor Center    1']

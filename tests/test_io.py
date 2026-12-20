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

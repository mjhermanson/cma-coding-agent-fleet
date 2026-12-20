import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / 'data' / 'sample-plan.json'


def run(*args, stdin=None):
    return subprocess.run([sys.executable, '-m', 'itinerary', *args], cwd=ROOT, input=stdin,
                          capture_output=True, text=True, timeout=30)


def test_text_from_a_file():
    r = run('text', str(SAMPLE))
    assert r.returncode == 0
    assert r.stdout.startswith('Las Vegas · 2027-01-06 to 2027-01-08 · 1 conference attendee\n')


def test_text_from_stdin():
    r = run('text', '-', stdin=SAMPLE.read_text(encoding='utf-8'))
    assert r.returncode == 0
    assert 'Friday, Jan 8 · Hoover Dam morning, flight home' in r.stdout


def test_a_bad_plan_is_an_error_not_a_traceback():
    r = run('text', '-', stdin='{"days": []}')
    assert r.returncode == 1
    assert r.stderr.startswith('itinerary: ')
    assert 'Traceback' not in r.stderr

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


def test_email_from_a_file():
    r = run('email', str(SAMPLE))
    assert r.returncode == 0
    assert r.stdout.startswith('mailto:?subject=Your%20Las%20Vegas%20trip%3A%202027-01-06%20to%202027-01-08&body=')
    assert len(r.stdout.strip()) <= 2000


def test_email_from_stdin():
    r = run('email', '-', stdin=SAMPLE.read_text(encoding='utf-8'))
    assert r.returncode == 0
    assert 'Friday%2C%20Jan%208%20%C2%B7%20Hoover%20Dam' in r.stdout
    assert r.stdout.count('\n') == 1


def test_email_to_a_recipient():
    r = run('email', '--to', 'traveller@example.com', str(SAMPLE))
    assert r.returncode == 0
    assert r.stdout.startswith('mailto:traveller@example.com?subject=')


def test_email_of_a_bad_plan_is_an_error_not_a_traceback():
    r = run('email', '-', stdin='not json')
    assert r.returncode == 1
    assert r.stderr.startswith('itinerary: ')
    assert 'Traceback' not in r.stderr

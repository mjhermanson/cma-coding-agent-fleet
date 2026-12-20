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
    link = r.stdout.strip()
    assert r.stdout == link + '\n'
    assert link.startswith('mailto:?subject=Your%20Las%20Vegas%20trip%3A%202027-01-06%20to%202027-01-08&body=')
    assert 'Hoover%20Dam%20morning%2C%20flight%20home' in link


def test_email_from_stdin():
    r = run('email', '-', stdin=SAMPLE.read_text(encoding='utf-8'))
    assert r.returncode == 0
    assert r.stdout == run('email', str(SAMPLE)).stdout
    assert len(r.stdout.strip()) <= 2000


def test_email_with_a_bad_plan_is_an_error_not_a_traceback():
    r = run('email', '-', stdin='{"days": []}')
    assert r.returncode == 1
    assert r.stderr.startswith('itinerary: ')
    assert 'Traceback' not in r.stderr


def test_email_that_cannot_be_made_is_an_error_not_a_traceback(monkeypatch, capsys):
    from itinerary import cli

    def too_long(plan):
        raise ValueError('the recipient is too long for a 2000-character mailto: link')

    monkeypatch.setattr(cli, 'email_link', too_long)
    assert cli.main(['email', str(SAMPLE)]) == 1
    out, err = capsys.readouterr()
    assert out == ''
    assert err == 'itinerary: the recipient is too long for a 2000-character mailto: link\n'


def test_email_with_a_malformed_date_is_an_error_not_a_traceback():
    plan = SAMPLE.read_text(encoding='utf-8').replace('"2027-01-07"', '"Jan 7"')
    r = run('email', '-', stdin=plan)
    assert r.returncode == 1
    assert r.stderr.startswith('itinerary: ')
    assert 'Traceback' not in r.stderr

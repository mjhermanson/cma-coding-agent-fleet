# ranger-roster

Shift roster for park rangers: who patrols where and when, and the weekly summary the duty officer prints.

```bash
python3 -m roster summary data/roster.json
python3 -m roster coverage data/roster.json 2027-01-06
python3 -m pytest
```

Python 3.11 or later, standard library only. Tests use pytest.

This is a demo repository for an agent fleet: an engineering lead and its specialists fix its issues and propose
pull requests. Changes to `main` arrive only through reviewed pull requests.

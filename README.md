# itinerary

The itinerary module of the Visit Las Vegas desk. The desk's agent fleet writes a trip plan (its `TRIP_PLAN_JSON`
line); this module turns that plan into something a traveller can take with them.

## How the desk uses it

The desk runs this module from this repository's `main` branch, with the plan on stdin:

    python3 -m itinerary text -

prints the itinerary as plain text, which the desk's **Copy itinerary** button puts on the clipboard. Each command
`main` gains can turn on a button: once `python3 -m itinerary email -` prints a `mailto:` link, the desk shows
**Email this itinerary**. A command that fails gives no button, so `main` must always pass its tests.

## Try it

    python3 -m itinerary text data/sample-plan.json

`data/sample-plan.json` is a plan in the desk's format. Only `trip`, `dates`, `party`, `summary`, `days` and
`watch_out` matter here; the map's `stops` and the rest are ignored.

## Develop

    python3 -m pytest -q

Python 3.10 or newer, standard library only. The tests need no network.

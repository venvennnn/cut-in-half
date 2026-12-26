# Cut in Half

When a highway splits a village, people walk across it to reach a high school. This project finds where that affects the most people, and which few crossings would reconnect them.

Live demo, video and deck: not yet published.

See `CURSOR_PROMPT.md` for the full brief and `outputs/` for every number used so far.

## Setup

```
python3 -m pip install -r requirements.txt
make download
make clean-places
make roads
make across
make planner
```

OpenStreetMap extracts are downloaded if Overpass fails. Distances use EPSG:32645.

## Credits

Road geometry © OpenStreetMap contributors, ODbL.
Settlements and rural places: PMGSY GeoSadak open data.
AI tools used: Cursor / Grok, for writing pipeline code from the project brief.

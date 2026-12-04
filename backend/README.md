# Monthly expense reporting API

One local FastAPI process serves the browser and the VoiceOS adapter. Use
synthetic expense data for the hackathon. The active batch is in memory and is
shared by every client connected to that process. The service defaults to
loopback and does not implement account isolation or durable storage.

From the repository root, using an active Python 3.11+ environment:

```sh
python -m pip install -r backend/requirements.txt
python -m uvicorn main:app --app-dir backend --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000/docs for interactive requests. The browser uploads
CSV files in the repeated multipart field named files. The VoiceOS adapter
calls GET /api/state and POST /api/report. The browser can then download
GET /api/report.csv. API shapes are defined in ../docs/CONTRACT.md.

A valid new upload replaces the entire previous batch and clears the previous
report. Invalid uploads leave the previous batch intact. Only non-personal
reporting fields are retained from source rows. Check the original files from
your local copies. The CSV export contains aggregate rows exclusively and
escapes spreadsheet formula prefixes in text cells.

## Verification

```sh
python -m pip install -r backend/requirements-dev.txt
python -m unittest discover -s backend -p "test_*.py" -v
```

The tests cover the published November example (EUR 240.00, three included
rows, one excluded draft), unknown months, malformed CSV, mixed currency,
batch replacement, decimal arithmetic, CSV privacy and local CORS. They run
without a network service or credentials once dependencies are installed.

## Team demo check

After the browser uploads the two files in data/ and VoiceOS builds November
2026, run this from the integrated checkout. It only reads state and export,
so it does not change the active batch or report.

```sh
python backend/verify_demo.py
```

Expected: EUR 500.00, 6 included rows, 2 November drafts excluded, and all
four aggregate rows match data/expected-november-2026.csv. The helper also
accepts --expected when that file lives in a separate checkout.

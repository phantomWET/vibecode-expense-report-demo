# Voice-controlled expense reporting

A finance operator uploads expense registers and asks VoiceOS to prepare a monthly report. The browser shows the total and generates a CSV grouped by department and category. The sample export excludes employee names and email addresses.

## Run the demo on a Mac

Use Python 3.11+ and Node.js 20.9+. Run the backend and frontend in separate terminals, from the repository root.

Backend:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements.txt
.venv/bin/python -m uvicorn main:app --app-dir backend --host 127.0.0.1 --port 8000
```

Frontend:

```sh
cd frontend
npm ci
USE_MOCKS=false NEXT_PUBLIC_API_URL=http://127.0.0.1:8000 npm run dev
```

1. Connect the [VoiceOS tool adapter](voiceos/README.md).
2. Open [the local report screen](http://localhost:3000) and upload both [demo inputs](data/README.md).
3. Ask «Какие реестры расходов загружены и сколько в них строк?». Expect two files and ten rows.
4. Ask «Собери отчёт за ноябрь 2026 года, только утверждённые расходы». Expect **EUR 500.00**, **6 included rows**, and **2 excluded November drafts**.
5. Download the CSV and compare with [the reference output](data/expected-november-2026.csv).

See [the product idea](PRODUCT-IDEA.md) and [the integration contract](docs/CONTRACT.md). Demo CSVs contain fictional people and example.test addresses.

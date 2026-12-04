# Contract — Voice-controlled finance reporting

Owner: lead. One workflow: a finance operations specialist turns uploaded expense registers into a monthly summary safe to share with management. Demo data is fictional.

## Runtime
- Browser at localhost:3000 and FastAPI at 127.0.0.1:8000. Browser uses NEXT_PUBLIC_API_URL and backend allows the frontend origin via CORS.
- One active batch on one local backend process. VoiceOS receives month, file identifiers and reporting instructions. Its local tool adapter calls the backend. No source rows or personal fields go into VoiceOS tool responses.

## Data

Inputs are UTF-8 comma-separated CSV files, with headers:
```csv
expense_date,department,category,amount,currency,status,employee_name,employee_email
2026-11-12,Operations,Travel,129.90,EUR,approved,Sample Employee,sample@example.test
```
Dates are YYYY-MM-DD. Amounts use decimal arithmetic, with up to two fractional digits. Demo currency is EUR. Status is approved or draft. For an eligible month reject mixed currencies instead of summing them. Preview counts rows across the whole batch. Reject invalid files with a useful message identifying the affected file.

## Endpoints

- `GET /api/health` → `{"status":"ok"}`.
- `POST /api/batch`: multipart repeated field `files`, one or more files. Success replaces the active batch and clears previous report. Return state below.
- `GET /api/state` → `{"files":[{"id":"f1","name":"sales.csv","row_count":8}],"report":null}`. When ready, report is `{"month":"2026-11","currency":"EUR","included_rows":6,"excluded_draft_rows":2,"total":"2370.00","groups":[{"department":"Sales","category":"Travel","total":"2370.00"}]}` with actual matching groups and counts. Return current state without browser caching.
- `POST /api/report` body `{"month":"2026-11","approved_only":true}`. Filter by calendar month, filter out drafts when requested, group by department and category. Store and return the report object. Number formats remain decimal strings. When no rows match, show a clear empty state.
- `GET /api/report.csv` downloads the current report with headers `department,category,total,currency`. The output contains aggregate rows exclusively. No employee columns. Protect text cells against spreadsheet formula interpretation.
- Errors use `{"error":{"code":"string","message":"human readable"}}`. Missing active batch/report → 409, invalid input → 400 or 422.

Browser polls state every 600 ms. The user uploads the batch and downloads the report in the browser. The agent can inspect the batch and create a report by voice. The uploaded originals are read-only.

## VoiceOS tools

| Tool | Backend call and expected behavior |
|---|---|
| `inspect_expense_files` | GET /api/state. Return only file identifiers/counts and total row count, without source rows or file names. |
| `build_monthly_expense_report` | POST /api/report. Required `month` in YYYY-MM; optional `approved_only` defaults to true. Return ready status, month, included count and excluded draft count. The browser displays the actual report and download. |

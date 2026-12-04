"""Read-only check of the November demo after the VoiceOS request."""

import argparse
import csv
import io
import json
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen


FIELDS = ("department", "category", "total", "currency")
DEMO_REPORT = {
    "month": "2026-11",
    "currency": "EUR",
    "included_rows": 6,
    "excluded_draft_rows": 2,
    "total": "500.00",
}
DEFAULT_EXPECTED = Path(__file__).resolve().parents[1] / "data/expected-november-2026.csv"


def fetch(base_url: str, path: str) -> bytes:
    with urlopen(f"{base_url.rstrip('/')}{path}", timeout=5) as response:
        return response.read()


def read_csv(raw: bytes) -> list[tuple[str, ...]]:
    reader = csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    if tuple(next(reader, [])) != FIELDS:
        raise ValueError(f"CSV headers must be exactly {','.join(FIELDS)}.")
    rows = [tuple(row) for row in reader]
    if any(len(row) != len(FIELDS) for row in rows):
        raise ValueError("CSV contains a row with an unexpected number of columns.")
    return sorted(rows)


def verify(base_url: str, expected: Path) -> None:
    state = json.loads(fetch(base_url, "/api/state"))
    files = state["files"]
    if len(files) != 2 or any(file["row_count"] != 5 for file in files):
        raise ValueError("Upload both team demo CSVs first (five rows in each).")

    report = state["report"]
    if report is None:
        raise ValueError("No report yet. Run the November command in VoiceOS first.")
    for field, value in DEMO_REPORT.items():
        if report.get(field) != value:
            raise ValueError(f"Report field {field} does not match the demo oracle.")

    expected_rows = read_csv(expected.read_bytes())
    display_rows = sorted(
        (group["department"], group["category"], group["total"], report["currency"])
        for group in report["groups"]
    )
    if display_rows != expected_rows:
        raise ValueError("Report groups do not match the team oracle.")
    if read_csv(fetch(base_url, "/api/report.csv")) != expected_rows:
        raise ValueError("Downloaded CSV does not match the team oracle.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api", default="http://127.0.0.1:8000")
    parser.add_argument("--expected", type=Path, default=DEFAULT_EXPECTED)
    args = parser.parse_args()
    try:
        verify(args.api, args.expected)
    except URLError:
        parser.exit(1, "FAIL: cannot read the demo state or export from the local API.\n")
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f"FAIL: {error}\n")
    print("PASS: EUR 500.00, 6 included, 2 drafts excluded, all four CSV rows match.")


if __name__ == "__main__":
    main()

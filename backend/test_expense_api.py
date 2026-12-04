import csv
import io
import unittest

from fastapi.testclient import TestClient

import main


HEADER = (
    "expense_date,department,category,amount,currency,status,"
    "employee_name,employee_email\n"
)


def row(day, department, category, amount, status="approved", currency="EUR"):
    return f"{day},{department},{category},{amount},{currency},{status},Fake Name,fake@example.test\n"


SALES = HEADER + "".join((
    row("2026-11-12", "Sales", "Travel", "120.00"),
    row("2026-11-19", "Sales", "Travel", "80.00"),
    row("2026-11-20", "Sales", "Travel", "50.00", "draft"),
))
OPERATIONS = "\ufeff" + HEADER + "".join((
    row("2026-11-25", "Operations", "Software", "40.00"),
    row("2026-12-01", "Operations", "Software", "30.00"),
))


class ExpenseApiTests(unittest.TestCase):
    def setUp(self):
        main.state = main.BatchState([], [])
        self.client = TestClient(main.app)
        self.addCleanup(self.client.close)

    def upload(self, *files):
        return self.client.post(
            "/api/batch",
            files=[("files", (name, body.encode("utf-8"), "text/csv")) for name, body in files],
        )

    def build(self, month="2026-11", approved_only=True):
        return self.client.post(
            "/api/report", json={"month": month, "approved_only": approved_only},
        )

    def test_published_demo_totals_download_and_privacy(self):
        self.assertEqual(self.client.get("/api/health").json(), {"status": "ok"})
        batch = self.upload(("sales.csv", SALES), ("operations.csv", OPERATIONS))
        self.assertEqual(batch.status_code, 200, batch.text)
        self.assertEqual(
            batch.json(),
            {"files": [
                {"id": "f1", "name": "sales.csv", "row_count": 3},
                {"id": "f2", "name": "operations.csv", "row_count": 2},
            ], "report": None},
        )

        expected = {
            "month": "2026-11",
            "currency": "EUR",
            "included_rows": 3,
            "excluded_draft_rows": 1,
            "total": "240.00",
            "groups": [
                {"department": "Operations", "category": "Software", "total": "40.00"},
                {"department": "Sales", "category": "Travel", "total": "200.00"},
            ],
        }
        result = self.build()
        self.assertEqual(result.status_code, 200, result.text)
        self.assertEqual(result.json(), expected)
        state = self.client.get("/api/state")
        self.assertEqual(state.json()["report"], expected)
        self.assertEqual(state.headers["cache-control"], "no-store")

        download = self.client.get("/api/report.csv")
        self.assertEqual(download.status_code, 200, download.text)
        self.assertIn("expense-report-2026-11.csv", download.headers["content-disposition"])
        content = download.content.decode("utf-8-sig")
        self.assertEqual(list(csv.reader(io.StringIO(content))), [
            ["department", "category", "total", "currency"],
            ["Operations", "Software", "40.00", "EUR"],
            ["Sales", "Travel", "200.00", "EUR"],
        ])
        self.assertNotIn("Fake Name", state.text + content)
        self.assertNotIn("fake@example.test", state.text + content)

    def test_repeat_empty_and_batch_replacement(self):
        self.assertEqual(self.build().status_code, 409)
        self.assertEqual(self.client.get("/api/report.csv").status_code, 409)
        self.assertEqual(self.upload(("sales.csv", SALES)).status_code, 200)
        self.assertEqual(self.build(approved_only=False).json()["total"], "250.00")
        self.assertEqual(self.build().json(), self.build().json())
        self.assertEqual(self.build("2026-10").json()["groups"], [])
        self.assertEqual(self.upload(("operations.csv", OPERATIONS)).status_code, 200)
        self.assertEqual(self.client.get("/api/report.csv").status_code, 409)
        self.assertEqual(self.build("2026-12").json()["total"], "30.00")

    def test_bad_rows_do_not_replace_previous_batch(self):
        self.assertEqual(self.upload(("sales.csv", SALES)).status_code, 200)
        self.assertEqual(self.build().json()["total"], "200.00")
        for invalid in (
            row("2026-11-31", "Sales", "Travel", "2.00"),
            row("2026-11-20", "Sales", "Travel", "1.234"),
            row("2026-11-20", "Sales", "Travel", "2.00", status="unknown"),
            '2026-11-20,"unclosed field',
        ):
            with self.subTest(invalid=invalid):
                response = self.upload(("sales.csv", SALES), ("invalid.csv", HEADER + invalid))
                self.assertEqual(response.status_code, 400, response.text)
                self.assertIn("invalid.csv", response.json()["error"]["message"])
                self.assertNotIn("fake@example.test", response.text)
                self.assertEqual(self.client.get("/api/state").json()["report"]["total"], "200.00")
        self.assertEqual(self.build("2026-13").status_code, 422)
        self.assertEqual(self.build(approved_only="false").status_code, 422)

    def test_exact_decimal_formula_protection_and_mixed_currencies(self):
        test_rows = HEADER + "".join((
            row("2026-11-01", "=1+1", "Travel", "0.10"),
            row("2026-11-02", "=1+1", "Travel", "0.20"),
            row("2026-11-03", "=1+1", "Travel", "-0.05"),
        ))
        self.assertEqual(self.upload(("decimal.csv", test_rows)).status_code, 200)
        self.assertEqual(self.build().json()["total"], "0.25")
        export = self.client.get("/api/report.csv").content.decode("utf-8-sig")
        self.assertIn("'=1+1", export)

        usd = HEADER + row("2026-11-01", "Operations", "Travel", "20.00", currency="USD")
        self.assertEqual(self.upload(("decimal.csv", test_rows), ("usd.csv", usd)).status_code, 200)
        result = self.build()
        self.assertEqual(result.status_code, 400)
        self.assertEqual(result.json()["error"]["code"], "MIXED_CURRENCIES")

    def test_cors_preflight_for_local_frontend(self):
        result = self.client.options("/api/batch", headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "POST",
        })
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.headers["access-control-allow-origin"], "http://localhost:3000")

    def test_bad_multipart_uses_the_contract_error_shape(self):
        response = self.client.post(
            "/api/batch", content=b"bad upload",
            headers={"Content-Type": "multipart/form-data"},
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["error"]["code"], "INVALID_BATCH")
        self.assertEqual(self.client.get("/api/state").json()["files"], [])


if __name__ == "__main__":
    unittest.main()

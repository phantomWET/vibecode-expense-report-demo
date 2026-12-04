import csv
import io
import os
import re
from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from pathlib import PurePosixPath
from typing import Annotated, Any

from fastapi import FastAPI, File, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, StrictBool, StringConstraints
from starlette.exceptions import HTTPException as StarletteHTTPException

app = FastAPI(title="Monthly Expense Reporting")
origins = {"http://localhost:3000", "http://127.0.0.1:3000"}
origins.update(
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "").split(",")
    if origin.strip()
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=sorted(origins),
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)

FIELDS = {
    "expense_date", "department", "category", "amount", "currency", "status",
    "employee_name", "employee_email",
}
MAX_FILE_BYTES = 2 * 1024 * 1024
MAX_FILES = 10
DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
AMOUNT = re.compile(r"[+-]?[0-9]{1,18}(?:\.[0-9]{1,2})?")
CURRENCY = re.compile(r"[A-Z]{3}")
NO_CACHE = {"Cache-Control": "no-store"}


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str):
        super().__init__(message)
        self.status = status
        self.code = code


@app.exception_handler(ApiError)
async def api_error(_request: Request, error: ApiError):
    return JSONResponse(
        status_code=error.status,
        content={"error": {"code": error.code, "message": str(error)}},
    )


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, _error: RequestValidationError):
    message = (
        "Provide a month in YYYY-MM and a boolean approved_only."
        if request.url.path == "/api/report"
        else "Upload one or more CSV files in the files field."
    )
    return JSONResponse(
        status_code=422,
        content={"error": {"code": "INVALID_REQUEST", "message": message}},
    )


@app.exception_handler(StarletteHTTPException)
async def http_error(request: Request, error: StarletteHTTPException):
    if request.url.path == "/api/batch" and error.status_code == 400:
        payload = {
            "code": "INVALID_BATCH",
            "message": "Send the CSV files as multipart form data in the files field.",
        }
    else:
        payload = {"code": f"HTTP_{error.status_code}", "message": str(error.detail)}
    return JSONResponse(
        status_code=error.status_code,
        content={"error": payload},
        headers=error.headers,
    )


@dataclass(frozen=True)
class Expense:
    month: str
    department: str
    category: str
    amount: Decimal
    currency: str
    status: str


@dataclass
class BatchState:
    files: list[dict[str, Any]]
    expenses: list[Expense]
    report: dict[str, Any] | None = None

    def summary(self):
        return {"files": self.files, "report": self.report}


state = BatchState([], [])


class ReportRequest(BaseModel):
    month: Annotated[
        str, StringConstraints(pattern=r"^[0-9]{4}-(0[1-9]|1[0-2])$")
    ]
    approved_only: StrictBool = True


def parse_csv(raw: bytes, filename: str) -> list[Expense]:
    try:
        stream = io.StringIO(raw.decode("utf-8-sig"), newline="")
    except UnicodeDecodeError as error:
        raise ApiError(400, "INVALID_CSV", f"{filename}: use UTF-8 encoding.") from error

    reader = csv.DictReader(stream, strict=True)
    expenses = []
    try:
        headers = reader.fieldnames or []
        if len(headers) != len(FIELDS) or set(headers) != FIELDS:
            raise ApiError(
                400, "INVALID_CSV",
                f"{filename}: CSV headers do not match the expense register format.",
            )
        for row in reader:
            def bad_row(reason: str):
                return ApiError(
                    400, "INVALID_CSV", f"{filename}, line {reader.line_num}: {reason}"
                )

            if None in row or any(value is None for value in row.values()):
                raise bad_row("expected one value for each column.")
            value = row["expense_date"].strip()
            if not DATE.fullmatch(value):
                raise bad_row("expense_date must be YYYY-MM-DD.")
            try:
                expense_date = date.fromisoformat(value)
            except ValueError as error:
                raise bad_row("expense_date is not a valid date.") from error
            department = row["department"].strip()
            category = row["category"].strip()
            if not department or not category:
                raise bad_row("department and category are required.")
            amount = row["amount"].strip()
            if not AMOUNT.fullmatch(amount):
                raise bad_row("amount must be a decimal with at most two fractional digits.")
            currency = row["currency"].strip()
            if not CURRENCY.fullmatch(currency):
                raise bad_row("currency must be a three-letter uppercase code.")
            status = row["status"].strip()
            if status not in {"approved", "draft"}:
                raise bad_row("status must be approved or draft.")
            expenses.append(
                Expense(expense_date.isoformat()[:7], department, category,
                        Decimal(amount), currency, status)
            )
    except csv.Error as error:
        raise ApiError(
            400, "INVALID_CSV",
            f"{filename}, line {reader.line_num}: invalid CSV syntax.",
        ) from error
    return expenses


@app.get("/api/health")
async def health():
    return {"status": "ok"}


@app.post("/api/batch")
async def upload_batch(files: Annotated[list[UploadFile], File()]):
    if not 1 <= len(files) <= MAX_FILES:
        raise ApiError(400, "INVALID_BATCH", f"Upload between 1 and {MAX_FILES} CSV files.")
    next_files = []
    next_expenses = []
    for index, file in enumerate(files, start=1):
        filename = PurePosixPath((file.filename or "").replace("\\", "/")).name or f"file {index}"
        if not filename.lower().endswith(".csv"):
            raise ApiError(400, "INVALID_CSV", f"{filename}: expected a .csv file.")
        raw = await file.read(MAX_FILE_BYTES + 1)
        if len(raw) > MAX_FILE_BYTES:
            raise ApiError(400, "INVALID_CSV", f"{filename}: exceeds the 2 MiB file limit.")
        expenses = parse_csv(raw, filename)
        next_expenses.extend(expenses)
        next_files.append({"id": f"f{index}", "name": filename, "row_count": len(expenses)})

    global state
    state = BatchState(next_files, next_expenses)
    return JSONResponse(state.summary(), headers=NO_CACHE)


@app.get("/api/state")
async def read_state():
    return JSONResponse(state.summary(), headers=NO_CACHE)


@app.post("/api/report")
async def build_report(request: ReportRequest):
    if not state.files:
        raise ApiError(409, "NO_ACTIVE_BATCH", "Upload expense files before creating a report.")
    if request.month.startswith("0000"):
        raise ApiError(400, "INVALID_MONTH", "The reporting year must be at least 0001.")
    matching = [expense for expense in state.expenses if expense.month == request.month]
    included = [
        expense for expense in matching
        if not request.approved_only or expense.status == "approved"
    ]
    currencies = {expense.currency for expense in included}
    if len(currencies) > 1:
        raise ApiError(
            400, "MIXED_CURRENCIES",
            "The selected expenses use multiple currencies. Upload a single-currency batch.",
        )

    totals: dict[tuple[str, str], Decimal] = defaultdict(Decimal)
    for expense in included:
        totals[expense.department, expense.category] += expense.amount
    report = {
        "month": request.month,
        "currency": next(iter(currencies), "EUR"),
        "included_rows": len(included),
        "excluded_draft_rows": len(matching) - len(included),
        "total": format(sum(totals.values(), Decimal(0)), ".2f"),
        "groups": [
            {"department": department, "category": category, "total": format(total, ".2f")}
            for (department, category), total in sorted(totals.items())
        ],
    }
    state.report = report
    return report


def safe_cell(value: str) -> str:
    if value[:1] in ("\t", "\r", "\n") or value.lstrip().startswith(
        ("=", "+", "-", "@", "＝", "＋", "－", "＠")
    ):
        return "'" + value
    return value


@app.get("/api/report.csv")
async def download_report():
    report = state.report
    if report is None:
        raise ApiError(409, "NO_REPORT", "Create a report before downloading it.")
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer)
    writer.writerow(("department", "category", "total", "currency"))
    for group in report["groups"]:
        writer.writerow((
            safe_cell(group["department"]), safe_cell(group["category"]),
            group["total"], report["currency"],
        ))
    return Response(
        content=buffer.getvalue().encode("utf-8-sig"),
        media_type="text/csv; charset=utf-8",
        headers={
            **NO_CACHE,
            "Content-Disposition": f'attachment; filename="expense-report-{report["month"]}.csv"',
        },
    )

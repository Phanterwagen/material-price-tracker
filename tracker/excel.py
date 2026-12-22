"""Build the Excel file from the stored data."""
from datetime import datetime
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

HEADER = ["Date", "Price", "Currency", "Change", "Change %", "Quote time (UTC)", "Fetched at (UTC)", "Source"]
WIDTHS = [13, 12, 10, 11, 11, 20, 20, 58]


def _time(value: str) -> datetime:
    # Excel cannot store time zones, so the header says UTC
    return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")


def _row(entry: dict, item: dict) -> list:
    return [
        datetime.strptime(item["date"], "%Y-%m-%d").date(),
        item["price"],
        entry["currency"],
        item["change"],
        item["change_percent"] / 100,
        _time(item["quoted_at"]),
        _time(item["fetched_at"]),
        entry["url"],
    ]


def _format(sheet, first_column: int) -> None:
    formats = ["yyyy-mm-dd", "#,##0.00", None, "+#,##0.00;-#,##0.00;0.00", "+0.00%;-0.00%;0.00%",
               "yyyy-mm-dd hh:mm", "yyyy-mm-dd hh:mm", None]
    for cell in sheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="1F3A5F")
    for offset, (width, number_format) in enumerate(zip(WIDTHS, formats)):
        column = first_column + offset
        sheet.column_dimensions[sheet.cell(1, column).column_letter].width = width
        if number_format:
            for row in range(2, sheet.max_row + 1):
                sheet.cell(row, column).number_format = number_format
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions


def build(data: dict, path: Path) -> None:
    """One 'Latest' sheet and one history sheet per material."""
    book = Workbook()
    latest = book.active
    latest.title = "Latest"
    latest.append(["Material"] + HEADER)
    latest.column_dimensions["A"].width = 28

    for key, entry in data["materials"].items():
        if entry["history"]:
            latest.append([entry["name"]] + _row(entry, entry["history"][-1]))
        sheet = book.create_sheet(key.upper() if len(key) <= 3 else key.capitalize())
        sheet.append(HEADER)
        for item in reversed(entry["history"]):  # newest first
            sheet.append(_row(entry, item))
        _format(sheet, 1)

    _format(latest, 2)
    path.parent.mkdir(parents=True, exist_ok=True)
    book.save(path)

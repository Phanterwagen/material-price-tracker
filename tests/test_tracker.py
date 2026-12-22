"""No internet needed: the HTML below repeats the markup of the real pages."""
from datetime import datetime, timezone

import pytest
from openpyxl import load_workbook

from tracker import __main__ as app
from tracker import excel, storage
from tracker.config import MATERIALS
from tracker.parser import ParseError, parse_quote, to_number

ALUMINIUM, PVC = MATERIALS
NOW = datetime(2026, 12, 21, 11, 0, tzinfo=timezone.utc)


def page(price="2,715.70", change="-28.50", percent="(-1.04%)", currency="USD", time="2026-12-21T10:45:26.000Z"):
    return f"""<html><body>
    <div data-test="currency-in-label">Currency in <!-- --> <span class="ml-1.5">{currency}</span></div>
    <div data-test="instrument-price-last">{price}</div>
    <span data-test="instrument-price-change">{change}</span>
    <span data-test="instrument-price-change-percent">{percent}</span>
    <time datetime="{time}" data-test="trading-time-label">15:45:26</time>
    <span data-test="instrument-price-last">1.00</span>
    </body></html>"""


@pytest.fixture
def data(tmp_path):
    return storage.load(tmp_path / "missing.json")


def test_numbers():
    assert to_number("2,715.70") == 2715.70
    assert to_number("(+0.21%)") == 0.21
    with pytest.raises(ParseError):
        to_number("-")


def test_parse_quote():
    quote = parse_quote(page())
    assert (quote.price, quote.change, quote.change_percent) == (2715.70, -28.50, -1.04)
    assert quote.currency == "USD"
    assert quote.quoted_at == datetime(2026, 12, 21, 10, 45, 26, tzinfo=timezone.utc)


@pytest.mark.parametrize("html", ["<html>Just a moment...</html>", page(price="0"), page(time="")])
def test_bad_page_is_an_error(html):
    with pytest.raises(ParseError):
        parse_quote(html)


def test_same_day_is_updated_and_new_day_is_added(data):
    storage.add_quote(data, ALUMINIUM, parse_quote(page(price="2,700.00")), NOW)
    storage.add_quote(data, ALUMINIUM, parse_quote(page(price="2,715.70")), NOW)
    storage.add_quote(data, ALUMINIUM, parse_quote(page(price="2,650.00", time="2026-12-22T10:00:00Z")), NOW)
    history = data["materials"]["aluminium"]["history"]
    assert [(row["date"], row["price"]) for row in history] == [("2026-12-21", 2715.70), ("2026-12-22", 2650.0)]


def test_one_failure_keeps_old_price_and_other_material(data, monkeypatch):
    storage.add_quote(data, PVC, parse_quote(page(price="4,809.00", currency="CNY")), NOW)

    def fake_fetch(url):
        if url == PVC.url:
            raise TimeoutError("no price")
        return parse_quote(page())

    monkeypatch.setattr(app, "fetch_quote", fake_fetch)
    assert app.update(data) is False
    assert data["materials"]["aluminium"]["history"][-1]["price"] == 2715.70
    assert data["materials"]["pvc"]["history"][-1]["price"] == 4809.0
    assert "no price" in data["materials"]["pvc"]["error"]


def test_save_and_load(data, tmp_path):
    storage.add_quote(data, ALUMINIUM, parse_quote(page()), NOW)
    storage.save(tmp_path / "prices.json", data)
    assert storage.load(tmp_path / "prices.json") == data


def test_excel(data, tmp_path):
    storage.add_quote(data, ALUMINIUM, parse_quote(page()), NOW)
    excel.build(data, tmp_path / "prices.xlsx")
    book = load_workbook(tmp_path / "prices.xlsx")
    assert book.sheetnames == ["Latest", "Aluminium", "PVC"]
    assert book["Latest"]["A2"].value == "Aluminium"
    assert book["Latest"]["C2"].value == 2715.70
    assert book["Aluminium"]["E2"].value == pytest.approx(-0.0104)

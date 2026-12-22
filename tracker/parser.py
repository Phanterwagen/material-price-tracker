"""Turn the HTML of an Investing.com instrument page into a Quote.

There is no browser code here, so it can be tested without the internet.
The `data-test` attributes are used because the CSS class names on the site
are generated and change often.
"""
from dataclasses import dataclass
from datetime import datetime, timezone

from bs4 import BeautifulSoup


class ParseError(ValueError):
    """The page does not contain the data we need."""


@dataclass(frozen=True)
class Quote:
    price: float
    change: float
    change_percent: float
    currency: str
    quoted_at: datetime  # when the source says this price is from, in UTC


def to_number(text: str) -> float:
    """'2,715.70' -> 2715.7, '(-1.04%)' -> -1.04"""
    cleaned = text.strip().strip("()").replace(",", "").replace("%", "").replace("+", "")
    try:
        return float(cleaned)
    except ValueError:
        raise ParseError(f"not a number: {text!r}") from None


def parse_quote(html: str) -> Quote:
    soup = BeautifulSoup(html, "html.parser")

    def find(name: str):
        element = soup.select_one(f'[data-test="{name}"]')
        if element is None:
            raise ParseError(f"'{name}' was not found on the page")
        return element

    price = to_number(find("instrument-price-last").get_text())
    if price <= 0:
        raise ParseError(f"price must be positive, got {price}")

    currency = find("currency-in-label").select_one("span")
    if currency is None:
        raise ParseError("currency was not found on the page")

    raw_time = find("trading-time-label").get("datetime", "")
    try:
        quoted_at = datetime.fromisoformat(raw_time.replace("Z", "+00:00")).astimezone(timezone.utc)
    except ValueError:
        raise ParseError(f"bad quote time: {raw_time!r}") from None

    return Quote(
        price=price,
        change=to_number(find("instrument-price-change").get_text()),
        change_percent=to_number(find("instrument-price-change-percent").get_text()),
        currency=currency.get_text(strip=True),
        quoted_at=quoted_at,
    )

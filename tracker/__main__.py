"""Command line entry point.

python -m tracker          fetch prices, then rebuild the Excel file
python -m tracker excel    only rebuild the Excel file
"""
import logging
import sys
import time
from datetime import datetime, timezone

from . import browser, excel, storage
from .config import DATA_FILE, EXCEL_FILE, MATERIALS
from .parser import parse_quote

ATTEMPTS = 2
PAUSE_SECONDS = 10
log = logging.getLogger("tracker")


def fetch_quote(url: str):
    """Use a fresh browser for each attempt, so one crash does not affect the next."""
    for attempt in range(1, ATTEMPTS + 1):
        driver = None
        try:
            driver = browser.create_driver()
            return parse_quote(browser.load_page(driver, url))
        except Exception as error:
            log.warning("attempt %s of %s failed for %s: %s", attempt, ATTEMPTS, url, error)
            if attempt == ATTEMPTS:
                raise
            time.sleep(PAUSE_SECONDS)
        finally:
            if driver is not None:
                driver.quit()


def update(data: dict) -> bool:
    """Fetch every material. One failure does not stop the others."""
    all_ok = True
    for material in MATERIALS:
        try:
            quote = fetch_quote(material.url)
        except Exception as error:
            all_ok = False
            lines = str(error).splitlines() or [""]
            storage.add_error(data, material, f"{type(error).__name__}: {lines[0]}")
            log.error("%s: failed", material.name)
        else:
            storage.add_quote(data, material, quote, datetime.now(timezone.utc))
            log.info("%s: %s %s (quote from %s)", material.name, quote.price, quote.currency, quote.quoted_at)
    return all_ok


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    data = storage.load(DATA_FILE)
    all_ok = True
    if sys.argv[1:] != ["excel"]:
        all_ok = update(data)
        storage.save(DATA_FILE, data)
    excel.build(data, EXCEL_FILE)
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())

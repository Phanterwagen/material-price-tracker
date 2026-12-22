# Material price tracker

A web page that tracks daily prices of two materials from Investing.com:

- [Aluminium](https://www.investing.com/commodities/aluminum)
- [Polyvinyl Chloride Futures (DPVc1)](https://www.investing.com/commodities/pvc-com-futures)

**Live page: https://phanterwagen.github.io/material-price-tracker/**

The page shows the current price, the last fetch time, the price history, and a **Download as Excel** button.

## How it works

```
GitHub Actions (4 times a day)
  -> Selenium opens both pages
  -> BeautifulSoup reads the price from the HTML
  -> docs/data/prices.json is updated and committed
  -> the Excel file is built from the JSON
  -> GitHub Pages publishes the page
```

| File | Purpose |
|---|---|
| `tracker/browser.py` | Opens a page with Selenium and waits for the price |
| `tracker/parser.py` | Reads price, change, currency and quote time from the HTML |
| `tracker/storage.py` | Reads and writes the JSON file with the history |
| `tracker/excel.py` | Builds the Excel file |
| `tracker/__main__.py` | Runs all steps, retries a failed page |
| `docs/index.html` | The web page |
| `.github/workflows/update.yml` | Schedule, tests and deployment |

## Decisions

- **The PVC page is not updated by the source.** When I checked it on 21 December 2026, its last price was from 7 March 2025. The page marks a price older than 5 days as old instead of showing it as today's price.
- **One row per trading day.** The date comes from Investing.com, not from the server clock, so an old price never creates new daily rows.
- **One failure does not break everything.** If one material fails, the other is still updated, the last good price stays on the page with a warning, and the workflow run is marked as failed.
- **Chrome with a window, not headless.** Investing.com blocks headless Chrome even with a normal user agent, so the scraper runs a normal Chrome window. On GitHub Actions the window is drawn on a virtual display (Xvfb).
- **A static page instead of a server.** The data changes a few times a day, so no backend or database is needed.

## Run locally

Python 3.10+ and Google Chrome are required. Selenium downloads the driver itself.

```
python -m venv .venv
.venv\Scripts\activate          # Linux/macOS: source .venv/bin/activate
pip install -r requirements-dev.txt
python -m pytest
python -m tracker
python -m http.server 8000 --directory docs
```

Then open http://localhost:8000.

Chrome opens with a visible window, because Investing.com blocks headless Chrome. On GitHub Actions it runs on a virtual display (`xvfb-run`). To try headless mode anyway, set `HEADLESS=1`.

## Deploy

1. Push the code to the `main` branch.
2. In **Settings → Pages**, set **Source** to **GitHub Actions**.
3. In **Actions → Update prices and deploy**, press **Run workflow**.

### If Investing.com does not open from GitHub servers

1. In **Settings → Secrets and variables → Actions → Variables**, add `SCRAPE_ON_GITHUB` = `false`.
2. Run `scripts/update_local.bat` with Windows Task Scheduler. It fetches the prices on your computer and pushes them, and GitHub publishes the page.

## Limitations

- Investing.com is protected by Cloudflare. It sometimes shows a "Just a moment..." check to GitHub servers, so some scheduled runs get no price. Then the page keeps the last good price, shows a warning, and the run is marked as failed. Runs from a normal computer were not blocked in my tests. For steady collection, use `scripts/update_local.bat` as described above.
- Prices are not real-time, and GitHub can start scheduled runs late.
- If Investing.com changes its markup, `tracker/parser.py` must be updated.

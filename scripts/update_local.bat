@echo off
rem Fetch prices on this computer and publish them.
rem Use it with Windows Task Scheduler if Investing.com does not open on GitHub servers.
cd /d "%~dp0.."
git pull --rebase || exit /b 1
.venv\Scripts\python -m tracker
git add docs/data/prices.json
git diff --cached --quiet && exit /b 0
git commit -m "Update prices"
git push

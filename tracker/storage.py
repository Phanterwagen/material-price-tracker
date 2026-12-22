"""Keep all prices in one JSON file, which the web page reads directly."""
import json
from datetime import datetime
from pathlib import Path

from .config import MATERIALS, Material
from .parser import Quote


def iso(moment: datetime) -> str:
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def load(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    saved = data.get("materials", {})
    data["materials"] = {}
    for material in MATERIALS:
        entry = saved.get(material.key, {"currency": None, "last_fetch": None, "error": None, "history": []})
        entry.update(name=material.name, url=material.url)
        data["materials"][material.key] = entry
    return data


def save(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temp.replace(path)  # a crash in the middle never leaves a half-written file


def add_quote(data: dict, material: Material, quote: Quote, fetched_at: datetime) -> None:
    """Store one row per material per trading day.

    The day comes from the source, not from our clock. If the source stops
    updating, we do not invent new daily rows with an old price.
    """
    entry = data["materials"][material.key]
    row = {
        "date": quote.quoted_at.strftime("%Y-%m-%d"),
        "price": quote.price,
        "change": quote.change,
        "change_percent": quote.change_percent,
        "quoted_at": iso(quote.quoted_at),
        "fetched_at": iso(fetched_at),
    }
    others = [old for old in entry["history"] if old["date"] != row["date"]]
    entry["history"] = sorted(others + [row], key=lambda item: item["date"])
    entry["currency"] = quote.currency
    entry["last_fetch"] = iso(fetched_at)
    entry["error"] = None


def add_error(data: dict, material: Material, message: str) -> None:
    """Remember the failure, but keep the last good price."""
    data["materials"][material.key]["error"] = message

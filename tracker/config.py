"""What we track and where files live."""
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT / "docs" / "data" / "prices.json"
EXCEL_FILE = ROOT / "docs" / "data" / "prices.xlsx"


@dataclass(frozen=True)
class Material:
    key: str
    name: str
    url: str


MATERIALS = [
    Material("aluminium", "Aluminium", "https://www.investing.com/commodities/aluminum"),
    Material("pvc", "Polyvinyl Chloride (DPVc1)", "https://www.investing.com/commodities/pvc-com-futures"),
]

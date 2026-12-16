"""Descriptive summary of the real slalom anthropometric table.

Reads data/anthropometrics.csv (height only; weight is unavailable by design)
and prints count, mean, SD and range by sex. No modelling, no imputation of
missing weight. Run from the repo root with the project venv:

    .venv/bin/python research/slalom-optimization/scripts/anthro_summary.py
"""

from __future__ import annotations

import csv
import statistics as st
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data" / "anthropometrics.csv"


def load() -> list[dict]:
    # Skip the leading comment lines; the first real line is the CSV header.
    with DATA.open() as f:
        data_lines = [ln for ln in f if not ln.startswith("#") and ln.strip()]
    rows = []
    for r in csv.DictReader(data_lines):
        r["height_m"] = float(r["height_m"]) if r["height_m"] else None
        rows.append(r)
    return rows


def summarise(rows: list[dict], sex: str) -> None:
    hs = [r["height_m"] for r in rows if r["sex"] == sex and r["height_m"]]
    if not hs:
        print(f"  {sex}: no height data")
        return
    print(
        f"  {sex}: n={len(hs)}  "
        f"mean={st.mean(hs):.3f} m  "
        f"sd={st.pstdev(hs):.3f} m  "
        f"min={min(hs):.2f}  max={max(hs):.2f}  "
        f"range={max(hs) - min(hs):.2f} m"
    )


def main() -> int:
    rows = load()
    n_weight = sum(1 for r in rows if r.get("weight_kg"))
    print(f"loaded {len(rows)} athletes from {DATA.name}")
    print(f"rows with a reported weight: {n_weight}  (BMI computable for {n_weight})\n")
    print("Height by sex (SD = population SD over this convenience sample):")
    summarise(rows, "M")
    summarise(rows, "F")
    print(
        "\nNOTE: n is tiny and this is a convenience sample of elite specialists "
        "only;\nthese numbers describe the sample, they are NOT a performance model."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

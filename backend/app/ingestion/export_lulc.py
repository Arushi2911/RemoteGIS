
from pathlib import Path
import csv

from .chart_parser import parse_chart

ROOT = Path(__file__).resolve().parents[3]

STATES_DIR = ROOT / "collection" / "raw" / "states"
OUTPUT_DIR = ROOT / "collection" / "processed" / "tables"
OUTPUT_FILE = OUTPUT_DIR / "lulc_class_areas.csv"


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    rows = []

    for pdf_path in sorted(STATES_DIR.glob("*/20*/LULC/chart.pdf")):
        year = pdf_path.parent.parent.name
        state = pdf_path.parent.parent.parent.name.replace("_", " ")

        records = parse_chart(pdf_path)

        for record in records:
            rows.append({
                "state": state,
                "year": year,
                "theme": "LULC",
                "class_name": record["class_name"],
                "area_sq_km": record["area_sq_km"],
                "source_pdf": str(pdf_path.relative_to(ROOT)),
            })

    with OUTPUT_FILE.open(
        "w", encoding="utf-8", newline=""
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "state",
                "year",
                "theme",
                "class_name",
                "area_sq_km",
                "source_pdf",
            ],
        )

        writer.writeheader()
        writer.writerows(rows)

    print(f"Exported records: {len(rows)}")
    print(f"Output file: {OUTPUT_FILE}")
    print(f"States: {len(set(r['state'] for r in rows))}")
    print(f"Years: {len(set(r['year'] for r in rows))}")


if __name__ == "__main__":
    main()

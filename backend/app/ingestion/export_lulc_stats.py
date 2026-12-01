
import csv

from .stat_parser import ROOT, parse_stat


STATES_DIR = ROOT / "collection" / "raw" / "states"

OUTPUT_PATH = (
    ROOT / "collection" / "processed"
    / "tables" / "lulc_district_areas.csv"
)


def main():
    pdf_files = sorted(
        STATES_DIR.glob("*/20*/LULC/stat.pdf")
    )

    rows = []
    source_count = 0

    for pdf_path in pdf_files:
        state = pdf_path.parents[2].name.replace("_", " ")
        year = pdf_path.parents[1].name

        records = parse_stat(pdf_path)
        source_count += 1

        for record in records:
            for district, area in record["districts"].items():
                normalized_district = district.strip().replace("_", " ")
                rows.append({
                    "state": state,
                    "year": year,
                    "theme": "LULC",
                    "l1_category": record["l1_category"],
                    "l2_category": record["l2_category"],
                    "district": normalized_district,
                    "area_sq_km": area if area is not None else "",
                    "source_pdf": pdf_path.relative_to(ROOT).as_posix(),
                })

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    fieldnames = [
        "state",
        "year",
        "theme",
        "l1_category",
        "l2_category",
        "district",
        "area_sq_km",
        "source_pdf",
    ]

    with OUTPUT_PATH.open(
        "w",
        newline="",
        encoding="utf-8"
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames
        )

        writer.writeheader()
        writer.writerows(rows)

    print("LULC DISTRICT DATA EXPORT")
    print("=" * 65)
    print(f"PDFs processed: {source_count}")
    print(f"Rows exported: {len(rows)}")
    print(f"Output: {OUTPUT_PATH}")

    unique_districts = {
        (row["state"], row["district"])
        for row in rows
    }

    print(
        f"Unique state-district combinations: "
        f"{len(unique_districts)}"
    )

    blank_count = sum(
        1 for row in rows
        if row["area_sq_km"] == ""
    )

    print(f"Blank area values preserved: {blank_count}")

    duplicates = len(rows) - len({
        (
            row["state"],
            row["year"],
            row["theme"],
            row["l1_category"],
            row["l2_category"],
            row["district"],
        )
        for row in rows
    })

    print(f"Duplicate records: {duplicates}")

    print("\nROWS PER STATE AND YEAR")

    combinations = sorted({
        (row["state"], row["year"])
        for row in rows
    })

    for state, year in combinations:
        count = sum(
            1 for row in rows
            if row["state"] == state
            and row["year"] == year
        )

        print(f"{state:<20} {year}: {count}")


if __name__ == "__main__":
    main()

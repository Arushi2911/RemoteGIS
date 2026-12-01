
import sqlite3
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
DB_PATH = ROOT / "backend" / "gis.db"


def compare_district_class(
    state,
    district,
    l1_category,
    l2_category,
    start_year,
    end_year,
):
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row

    try:
        rows = connection.execute(
            """
            SELECT year, area_sq_km, source_pdf
            FROM lulc_district_areas
            WHERE LOWER(state) = LOWER(?)
              AND LOWER(district) = LOWER(?)
              AND LOWER(l1_category) = LOWER(?)
              AND LOWER(l2_category) = LOWER(?)
              AND year IN (?, ?)
              AND theme = 'LULC'
            """,
            (
                state,
                district,
                l1_category,
                l2_category,
                start_year,
                end_year,
            ),
        ).fetchall()
    finally:
        connection.close()

    measurements = {
        row["year"]: dict(row)
        for row in rows
    }

    # Check whether both years have records.
    for year in (start_year, end_year):

        if year not in measurements:
            return {
                "error": (
                    f"No district data available for {year}."
                )
            }

        # Missing measurements must not be treated as zero.
        if measurements[year]["area_sq_km"] is None:
            return {
                "error": (
                    f"Area is missing for {year}. "
                    "Missing values cannot be treated as zero."
                )
            }

    start = measurements[start_year]["area_sq_km"]
    end = measurements[end_year]["area_sq_km"]

    # Calculate absolute change.
    change = end - start

    # Calculate percentage change.
    percentage = (
        (change / start) * 100
        if start != 0
        else None
    )

    return {
        "state": state,
        "district": district,
        "class_name": f"{l1_category},{l2_category}",
        "start_year": start_year,
        "end_year": end_year,
        "start_area_sq_km": round(start, 2),
        "end_area_sq_km": round(end, 2),
        "change_sq_km": round(change, 2),
        "percentage_change": (
            round(percentage, 2)
            if percentage is not None
            else None
        ),
        "sources": [
            measurements[start_year]["source_pdf"],
            measurements[end_year]["source_pdf"],
        ],
    }

if __name__ == "__main__":

    result = compare_district_class(
        state="Himachal Pradesh",
        district="Kangra",
        l1_category="Agriculture",
        l2_category="Crop land",
        start_year="2005-2006",
        end_year="2015-2016",
    )

    for key, value in result.items():
        print(f"{key}: {value}")


import sqlite3
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
DB_PATH = ROOT / "backend" / "gis.db"


def compare_state_class(
    state: str,
    class_name: str,
    start_year: str,
    end_year: str,
):
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row

    try:
        rows = connection.execute(
            """
            SELECT year, area_sq_km, source_pdf
            FROM lulc_class_areas
            WHERE LOWER(state) = LOWER(?)
              AND LOWER(class_name) = LOWER(?)
              AND year IN (?, ?)
            """,
            (
                state,
                class_name,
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

    if start_year not in measurements:
        return {
            "error": f"No data for {start_year}"
        }

    if end_year not in measurements:
        return {
            "error": f"No data for {end_year}"
        }

    start = measurements[start_year]["area_sq_km"]
    end = measurements[end_year]["area_sq_km"]

    if start is None or end is None:
        return {
            "error": "One or more measurements are missing."
        }

    change = end - start

    percentage = (
        (change / start) * 100
        if start != 0
        else None
    )

    return {
        "state": state,
        "class_name": class_name,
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
    result = compare_state_class(
    state="Gujarat",
    class_name="Builtup,Urban",
    start_year="2005-2006",
    end_year="2015-2016",
    )

    for key, value in result.items():
        print(f"{key}: {value}")

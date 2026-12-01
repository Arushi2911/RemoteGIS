
import csv
import sqlite3

from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]

DB_PATH = ROOT / "backend" / "gis.db"

CSV_PATH = (
    ROOT / "collection" / "processed"
    / "tables" / "lulc_district_areas.csv"
)


def main():
    if not CSV_PATH.exists():
        raise FileNotFoundError(CSV_PATH)

    connection = sqlite3.connect(DB_PATH)

    try:
        cursor = connection.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS lulc_district_areas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                state TEXT NOT NULL,
                year TEXT NOT NULL,
                theme TEXT NOT NULL,
                l1_category TEXT NOT NULL,
                l2_category TEXT NOT NULL,
                district TEXT NOT NULL,
                area_sq_km REAL,
                source_pdf TEXT NOT NULL,

                UNIQUE (
                    state,
                    year,
                    theme,
                    l1_category,
                    l2_category,
                    district
                )
            )
        """)

        # Clear only this table so the import can
        # be safely rerun without duplicate records.
        cursor.execute("DELETE FROM lulc_district_areas")

        rows = []

        with CSV_PATH.open(
            "r",
            encoding="utf-8",
            newline=""
        ) as file:
            reader = csv.DictReader(file)

            for row in reader:
                area = (
                    float(row["area_sq_km"])
                    if row["area_sq_km"].strip()
                    else None
                )

                rows.append((
                    row["state"],
                    row["year"],
                    row["theme"],
                    row["l1_category"],
                    row["l2_category"],
                    row["district"],
                    area,
                    row["source_pdf"],
                ))

        cursor.executemany("""
            INSERT INTO lulc_district_areas (
                state,
                year,
                theme,
                l1_category,
                l2_category,
                district,
                area_sq_km,
                source_pdf
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, rows)

        connection.commit()

        cursor.execute(
            "SELECT COUNT(*) FROM lulc_district_areas"
        )
        total = cursor.fetchone()[0]

        cursor.execute("""
            SELECT COUNT(*)
            FROM lulc_district_areas
            WHERE area_sq_km IS NULL
        """)
        blanks = cursor.fetchone()[0]

        cursor.execute(
            "SELECT COUNT(*) FROM lulc_class_areas"
        )
        state_records = cursor.fetchone()[0]

        print("DATABASE IMPORT COMPLETE")
        print("=" * 60)
        print(f"District-level records: {total}")
        print(f"NULL area values: {blanks}")
        print(f"State-level records preserved: {state_records}")
        print(f"Database: {DB_PATH}")

    finally:
        connection.close()


if __name__ == "__main__":
    main()


from pathlib import Path
import csv
import sqlite3

ROOT = Path(__file__).resolve().parents[3]

CSV_PATH = (
    ROOT / "collection" / "processed"
    / "tables" / "lulc_class_areas.csv"
)

DB_PATH = ROOT / "backend" / "gis.db"


def main():
    with CSV_PATH.open("r", encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))

    with sqlite3.connect(DB_PATH) as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS lulc_class_areas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                state TEXT NOT NULL,
                year TEXT NOT NULL,
                theme TEXT NOT NULL,
                class_name TEXT NOT NULL,
                area_sq_km REAL NOT NULL,
                source_pdf TEXT NOT NULL,
                UNIQUE(state, year, theme, class_name)
            )
        """)

        # Safe to rerun: replace previously imported LULC records.
        connection.execute(
            "DELETE FROM lulc_class_areas WHERE theme = ?",
            ("LULC",)
        )

        connection.executemany("""
            INSERT INTO lulc_class_areas (
                state,
                year,
                theme,
                class_name,
                area_sq_km,
                source_pdf
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, [
            (
                row["state"],
                row["year"],
                row["theme"],
                row["class_name"],
                float(row["area_sq_km"]),
                row["source_pdf"],
            )
            for row in rows
        ])

        count = connection.execute(
            "SELECT COUNT(*) FROM lulc_class_areas"
        ).fetchone()[0]

    print(f"Database created: {DB_PATH}")
    print(f"CSV records imported: {len(rows)}")
    print(f"Total database records: {count}")


if __name__ == "__main__":
    main()


from pathlib import Path
import re
import pymupdf
import argparse

ROOT = Path(__file__).resolve().parents[3]

PDF_PATH = (
    ROOT / "collection" / "raw" / "states"
    / "Goa" / "2005-2006" / "LULC" / "chart.pdf"
)

def group_lines(words, tolerance=3):
    """Group words by their vertical positions."""
    lines = []

    for word in sorted(words, key=lambda w: (w[1], w[0])):
        y = word[1]

        matching = next(
            (line for line in lines if abs(line["y"] - y) <= tolerance),
            None,
        )

        if matching is None:
            matching = {"y": y, "words": []}
            lines.append(matching)

        matching["words"].append(word)

    for line in lines:
        line["words"].sort(key=lambda w: w[0])
        line["text"] = " ".join(w[4] for w in line["words"])

    return sorted(lines, key=lambda line: line["y"])



def get_table_bounds(words):
    """Find table boundaries, including charts without a Total row."""

    table_start = 285

    total_words = [
        w for w in words
        if w[4].strip().lower() == "total"
        and w[1] > table_start
    ]

    if total_words:
        table_end = min(w[1] for w in total_words)
    else:
        table_end = max(w[3] for w in words) + 1

    return table_start, table_end



def get_column_words(page):
    """Separate class names and areas into four columns."""
    words = page.get_text("words", sort=True)
    table_start, table_end = get_table_bounds(words)

    columns = {
        "left_class": [],
        "left_area": [],
        "right_class": [],
        "right_area": [],
    }

    for word in words:
        x0, y0, x1, y1, text, *_ = word

        if not table_start <= y0 < table_end:
            continue

        if 80 <= x0 < 220:
            columns["left_class"].append(word)
        elif 240 <= x0 < 295:
            columns["left_area"].append(word)
        elif 340 <= x0 < 480:
            columns["right_class"].append(word)
        elif 495 <= x0 < 565:
            columns["right_area"].append(word)

    return columns


def extract_column_records(class_words, area_words):
    """Match class labels to area values using vertical intervals."""
    class_lines = group_lines(class_words)
    area_lines = group_lines(area_words)

    records = []
    previous_boundary = float("-inf")

    for index, area in enumerate(area_lines):
        area_y = area["y"]

        try:
            value = float(area["text"].strip())
        except ValueError:
            continue

        # Midpoint between consecutive area values separates records.
        if index + 1 < len(area_lines):
            next_y = area_lines[index + 1]["y"]
            upper_boundary = (area_y + next_y) / 2
        else:
            upper_boundary = float("inf")

        label_lines = [
            line for line in class_lines
            if previous_boundary < line["y"] < upper_boundary
        ]

        class_name = " ".join(
            line["text"] for line in label_lines
        ).strip()

        if class_name:
            records.append({
                "class_name": class_name,
                "area_sq_km": value,
            })

        previous_boundary = upper_boundary

    return records


def parse_chart(pdf_path):
    with pymupdf.open(pdf_path) as document:
        page = document[0]
        columns = get_column_words(page)

        left = extract_column_records(
            columns["left_class"],
            columns["left_area"],
        )

        right = extract_column_records(
            columns["right_class"],
            columns["right_area"],
        )

        return left + right



if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Extract LULC class areas from a chart PDF."
    )

    parser.add_argument(
        "pdf_path",
        type=Path,
        help="Path to the chart PDF"
    )

    args = parser.parse_args()

    pdf_path = args.pdf_path

    if not pdf_path.is_absolute():
        pdf_path = ROOT / pdf_path

    if not pdf_path.is_file():
        parser.error(f"PDF not found: {pdf_path}")

    records = parse_chart(pdf_path)

    print(f"File: {pdf_path.name}")
    print(f"Extracted records: {len(records)}\n")

    for record in records:
        print(
            f"{record['class_name']:<65}"
            f"{record['area_sq_km']:>12.2f}"
        )

    total = round(
        sum(record["area_sq_km"] for record in records),
        2,
    )

    print(f"\nExtracted area total: {total}")

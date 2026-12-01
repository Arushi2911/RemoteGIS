from pathlib import Path
import pymupdf

ROOT = Path(__file__).resolve().parents[3]

PDF_PATH = (
    ROOT / "collection" / "raw" / "states"
    / "Goa" / "2005-2006" / "LULC" / "stat.pdf"
)
def extract_cell_text(page, rect):
    """Extract original PDF words inside a table cell."""
    words = page.get_text("words")

    selected = [
        word for word in words
        if rect.x0 <= (word[0] + word[2]) / 2 < rect.x1
        and rect.y0 <= (word[1] + word[3]) / 2 < rect.y1
    ]

    selected.sort(key=lambda w: (round(w[1], 1), w[0]))

    return " ".join(word[4] for word in selected).strip()




def parse_stat(pdf_path):
    records = []
    base_records = None

    def to_number(value):
        value = value.strip()
        return float(value.replace(",", "")) if value else None

    with pymupdf.open(pdf_path) as document:
        for page_number, page in enumerate(document, start=1):
            tables = page.find_tables()

            for table in tables.tables:
                if not table.rows:
                    continue

                extracted_rows = []

                for row in table.rows:
                    cells = [
                        extract_cell_text(page, pymupdf.Rect(cell))
                        if cell is not None else ""
                        for cell in row.cells
                    ]
                    extracted_rows.append(cells)

                header = extracted_rows[0]

                normalized = [
                    name.replace(" ", "").lower()
                    for name in header
                ]

                has_categories = (
                    len(normalized) >= 2
                    and normalized[0] == "l1"
                    and normalized[1] == "l2"
                )

                has_grand_total = (
                    normalized[-1] == "grandtotal"
                )

                start_column = 2 if has_categories else 0

                district_names = (
                    header[start_column:-1]
                    if has_grand_total
                    else header[start_column:]
                )

                data_rows = extracted_rows[1:]

                if has_categories:
                    current_l1 = None
                    page_records = []

                    for row in data_rows:
                        if len(row) != len(header):
                            raise ValueError(
                                f"Column mismatch on page {page_number}"
                            )

                        l1, l2 = row[:2]

                        if l1:
                            current_l1 = l1

                        if not l2:
                            raise ValueError(
                                f"Missing L2 category on page "
                                f"{page_number}"
                            )

                        district_values = {
                            district: to_number(value)
                            for district, value in zip(
                                district_names,
                                row[
                                    start_column:
                                    start_column + len(district_names)
                                ]
                            )
                        }

                        page_records.append({
                            "page": page_number,
                            "l1_category": current_l1,
                            "l2_category": l2,
                            "districts": district_values,
                            "grand_total": (
                                to_number(row[-1])
                                if has_grand_total else None
                            ),
                        })

                    if base_records is None:
                        base_records = page_records
                        records = base_records
                    else:
                        if len(page_records) != len(base_records):
                            raise ValueError(
                                f"Category row count mismatch "
                                f"on page {page_number}"
                            )

                        for index, new_record in enumerate(page_records):
                            original = base_records[index]

                            if (
                                original["l2_category"]
                                != new_record["l2_category"]
                            ):
                                raise ValueError(
                                    f"Category mismatch at row "
                                    f"{index + 1}, page {page_number}"
                                )

                            overlap = (
                                original["districts"].keys()
                                & new_record["districts"].keys()
                            )

                            if overlap:
                                raise ValueError(
                                    f"Duplicate districts: {overlap}"
                                )

                            original["districts"].update(
                                new_record["districts"]
                            )

                            if new_record["grand_total"] is not None:
                                if original["grand_total"] is not None:
                                    raise ValueError(
                                        "Duplicate Grand Total"
                                    )
                                original["grand_total"] = (
                                    new_record["grand_total"]
                                )

                else:
                    if base_records is None:
                        raise ValueError(
                            f"Continuation page {page_number} "
                            f"appeared before category definitions"
                        )

                    if len(data_rows) != len(base_records):
                        raise ValueError(
                            f"Continuation page {page_number}: "
                            f"expected {len(base_records)} rows, "
                            f"found {len(data_rows)}"
                        )

                    for index, row in enumerate(data_rows):
                        if len(row) != len(header):
                            raise ValueError(
                                f"Column mismatch on page {page_number}"
                            )

                        original = base_records[index]

                        district_values = {
                            district: to_number(value)
                            for district, value in zip(
                                district_names,
                                row[:len(district_names)]
                            )
                        }

                        overlap = (
                            original["districts"].keys()
                            & district_values.keys()
                        )

                        if overlap:
                            raise ValueError(
                                f"Duplicate districts: {overlap}"
                            )

                        original["districts"].update(
                            district_values
                        )

                        if has_grand_total:
                            if original["grand_total"] is not None:
                                raise ValueError(
                                    "Duplicate Grand Total"
                                )

                            original["grand_total"] = (
                                to_number(row[-1])
                            )

    return records


if __name__ == "__main__":
    records = parse_stat(PDF_PATH)

    print(f"Extracted categories: {len(records)}")

    for record in records:
        print(record)

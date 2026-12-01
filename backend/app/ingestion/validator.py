
from collections import defaultdict

from .stat_parser import parse_stat, ROOT


STATES_DIR = ROOT / "collection" / "raw" / "states"

TOLERANCE = 0.30


def validate_pdf(pdf_path):
    records = parse_stat(pdf_path)

    categories = defaultdict(
        lambda: {
            "districts": {},
            "grand_total": None,
            "total_count": 0,
            "duplicates": [],
        }
    )

    for record in records:
        key = (
            record["l1_category"],
            record["l2_category"],
        )

        entry = categories[key]

        for district, area in record["districts"].items():
            if district in entry["districts"]:
                entry["duplicates"].append(district)
            else:
                entry["districts"][district] = area

        if record["grand_total"] is not None:
            entry["total_count"] += 1
            entry["grand_total"] = record["grand_total"]

    passed = 0
    failed = 0
    skipped = 0
    issues = []

    for (l1, l2), entry in categories.items():
        if entry["duplicates"]:
            failed += 1
            issues.append(
                f"{l2}: duplicate districts "
                f"{sorted(set(entry['duplicates']))}"
            )
            continue

        if entry["total_count"] > 1:
            failed += 1
            issues.append(
                f"{l2}: multiple statewide totals"
            )
            continue

        values = list(entry["districts"].values())
        total = entry["grand_total"]

        if total is None and all(
            value is None for value in values
        ):
            skipped += 1
            continue

        if total is None:
            failed += 1
            issues.append(
                f"{l2}: statewide total missing"
            )
            continue

        district_sum = sum(
            value for value in values
            if value is not None
        )

        difference = district_sum - total

        if abs(difference) <= TOLERANCE:
            passed += 1
        else:
            failed += 1
            issues.append(
                f"{l2}: district sum={district_sum:.2f}, "
                f"total={total:.2f}, "
                f"diff={difference:+.2f}"
            )

    all_districts = set()

    for entry in categories.values():
        all_districts.update(entry["districts"])

    return {
        "categories": len(categories),
        "districts": len(all_districts),
        "passed": passed,
        "failed": failed,
        "skipped": skipped,
        "issues": issues,
    }


def main():
    pdf_files = sorted(
        STATES_DIR.glob("*/20*/LULC/stat.pdf")
    )

    print(f"LULC statistical PDFs found: {len(pdf_files)}")
    print("=" * 85)

    total_passed = 0
    total_failed = 0

    for pdf_path in pdf_files:
        state = pdf_path.parents[2].name
        year = pdf_path.parents[1].name

        print(f"\n{state} | {year}")

        try:
            result = validate_pdf(pdf_path)

            print(f"Districts: {result['districts']}")
            print(f"Categories: {result['categories']}")
            print(
                f"PASS: {result['passed']} | "
                f"FAIL: {result['failed']} | "
                f"SKIP: {result['skipped']}"
            )

            for issue in result["issues"]:
                print(f"  ISSUE: {issue}")

            total_passed += result["passed"]
            total_failed += result["failed"]

        except Exception as error:
            total_failed += 1
            print(
                f"ERROR: {type(error).__name__}: {error}"
            )

    print("\n" + "=" * 85)
    print("OVERALL SUMMARY")
    print(f"PDFs inspected: {len(pdf_files)}")
    print(f"Categories passed: {total_passed}")
    print(f"Failures/issues: {total_failed}")


if __name__ == "__main__":
    main()

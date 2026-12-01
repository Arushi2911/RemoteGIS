
import json
import re
import sqlite3
from pathlib import Path

from backend.app.generation.groq_client import generate_answer
from backend.app.database.numeric_queries import compare_state_class


ROOT = Path(__file__).resolve().parents[3]
DB_PATH = ROOT / "backend" / "gis.db"


def get_database_options():
    connection = sqlite3.connect(DB_PATH)

    try:
        states = [
            row[0]
            for row in connection.execute(
                "SELECT DISTINCT state FROM lulc_class_areas"
            )
        ]

        classes = [
            row[0]
            for row in connection.execute(
                "SELECT DISTINCT class_name FROM lulc_class_areas"
            )
        ]

        years = [
            row[0]
            for row in connection.execute(
                "SELECT DISTINCT year FROM lulc_class_areas"
            )
        ]
    finally:
        connection.close()

    return states, classes, years


def get_district_options():
    connection = sqlite3.connect(DB_PATH)

    try:
        rows = connection.execute(
            """
            SELECT DISTINCT
                state,
                district,
                l1_category,
                l2_category,
                year
            FROM lulc_district_areas
            WHERE theme = 'LULC'
            ORDER BY state, district
            """
        ).fetchall()
    finally:
        connection.close()

    states = sorted(set(row[0] for row in rows))

    districts = sorted(set(
        (row[0], row[1])
        for row in rows
    ))

    categories = sorted(set(
        (row[2], row[3])
        for row in rows
    ))

    years = sorted(set(row[4] for row in rows))

    return {
        "states": states,
        "districts": [
            {"state": state, "district": district}
            for state, district in districts
        ],
        "categories": [
            {
                "l1_category": l1,
                "l2_category": l2,
            }
            for l1, l2 in categories
        ],
        "years": years,
    }



def parse_numeric_question(question):
    states, classes, years = get_database_options()

    prompt = f"""
You are a GIS database query parser.

Determine whether the user's question requests a
numerical comparison between two years.

Only the following structured dataset is available:
Theme: LULC
Scope: State-level class areas

Available states:
{json.dumps(states)}

Available class names:
{json.dumps(classes)}

Available years:
{json.dumps(years)}

Rules:
- Return ONLY a valid JSON object.
- Do not add markdown formatting.
- If this is not a two-year numerical comparison,
  return {{"is_comparison": false}}.
- Select a class_name EXACTLY from the available list.
- Do not invent unavailable states, classes, or years.
- "urban built-up" corresponds to "Builtup,Urban".
- "rural built-up" corresponds to "Builtup,Rural".
- Do not treat total built-up as urban built-up.
- Interpret 2005 as 2005-2006, 2011 as 2011-2012,
  and 2015 as 2015-2016.
- If any required parameter is ambiguous or missing,
  return {{"is_comparison": false}}.

Required JSON format:
{{
  "is_comparison": true,
  "state": "Gujarat",
  "class_name": "Builtup,Urban",
  "start_year": "2005-2006",
  "end_year": "2015-2016"
}}

Question:
{question}
"""

    response = generate_answer(prompt).strip()

    # Allow JSON wrapped in a markdown code fence.
    response = re.sub(
        r"^```(?:json)?\s*|\s*```$",
        "",
        response,
        flags=re.IGNORECASE,
    ).strip()

    try:
        data = json.loads(response)
    except json.JSONDecodeError:
        return {"is_comparison": False}

    if data.get("is_comparison") is not True:
        return {"is_comparison": False}

    if (
        data.get("state") not in states
        or data.get("class_name") not in classes
        or data.get("start_year") not in years
        or data.get("end_year") not in years
        or data.get("start_year") == data.get("end_year")
    ):
        return {"is_comparison": False}

    return data


def answer_numeric_question(question):
    parsed = parse_numeric_question(question)

    if not parsed.get("is_comparison"):
        return None

    return compare_state_class(
        state=parsed["state"],
        class_name=parsed["class_name"],
        start_year=parsed["start_year"],
        end_year=parsed["end_year"],
    )

if __name__ == "__main__":
    options = get_district_options()

    print("DISTRICT STATES:")
    print(options["states"])

    print("\nNUMBER OF DISTRICTS:")
    print(len(options["districts"]))

    print("\nKANGRA:")
    for item in options["districts"]:
        if item["district"].lower() == "kangra":
            print(item)

    print("\nCROP LAND CATEGORIES:")
    for item in options["categories"]:
        if item["l2_category"].lower() == "crop land":
            print(item)

    print("\nAVAILABLE YEARS:")
    print(options["years"])


import json
import re

from backend.app.database.query_router import (
    get_database_options,
    get_district_options,
)
from backend.app.generation.groq_client import generate_answer


def route_question(question):
    state_names, state_classes, state_years = get_database_options()
    district_options = get_district_options()
    # Only include districts relevant to the question.
    question_lower = question.lower()

    matching_districts = [
        item
        for item in district_options["districts"]
        if item["district"].lower() in question_lower
    ]

    # Preserve all districts when no exact match is found.
    # This allows the LLM to handle alternate wording.
    districts_for_prompt = (
        matching_districts
        if matching_districts
        else district_options["districts"]
    )
    prompt = f"""
You are the query router for RemoteGIS.

Choose exactly one route:
- state_sql: a two-year, single-class, state-level LULC comparison
- district_sql: a two-year, single-class, district-level LULC comparison
- document_rag: all other questions

STATE DATA:
States: {json.dumps(state_names)}
Classes: {json.dumps(state_classes)}
Years: {json.dumps(state_years)}

DISTRICT DATA:
Districts: {json.dumps(districts_for_prompt)}
Categories: {json.dumps(district_options["categories"])}
Years: {json.dumps(district_options["years"])}

RULES:
1. Return ONLY a valid JSON object.
2. Use exact database names.
3. Map 2005 to 2005-2006, 2011 to 2011-2012,
   and 2015 to 2015-2016.
4. Do not invent missing state, district, category or year.
5. Never interpret missing data as zero.
6. A district question must use district_sql, not state_sql.
7. Do not treat total built-up land as urban built-up land.
8. Wasteland and Degradation questions use document_rag.
9. Questions requiring multiple categories or unsupported
   calculations use document_rag.
10. If uncertain, choose document_rag.

For state_sql return:
{{
  "route": "state_sql",
  "state": "Gujarat",
  "class_name": "Builtup,Urban",
  "start_year": "2005-2006",
  "end_year": "2015-2016"
}}

For district_sql return:
{{
  "route": "district_sql",
  "state": "Himachal Pradesh",
  "district": "Kangra",
  "l1_category": "Agriculture",
  "l2_category": "Crop land",
  "start_year": "2005-2006",
  "end_year": "2015-2016"
}}

For document_rag return:
{{"route": "document_rag"}}

QUESTION:
{question}
"""

    response = generate_answer(prompt).strip()

    response = re.sub(
        r"^```(?:json)?\s*|\s*```$",
        "",
        response,
        flags=re.IGNORECASE,
    ).strip()

    try:
        data = json.loads(response)
    except (json.JSONDecodeError, TypeError):
        return {"route": "document_rag"}

    if not isinstance(data, dict):
        return {"route": "document_rag"}

    route = data.get("route")

    if route == "state_sql":
        if (
            data.get("state") in state_names
            and data.get("class_name") in state_classes
            and data.get("start_year") in state_years
            and data.get("end_year") in state_years
            and data.get("start_year") != data.get("end_year")
        ):
            return data

    elif route == "district_sql":
        valid_districts = {
            (item["state"], item["district"])
            for item in district_options["districts"]
        }

        valid_categories = {
            (item["l1_category"], item["l2_category"])
            for item in district_options["categories"]
        }

        if (
            (data.get("state"), data.get("district"))
            in valid_districts
            and (
                data.get("l1_category"),
                data.get("l2_category"),
            ) in valid_categories
            and data.get("start_year") in district_options["years"]
            and data.get("end_year") in district_options["years"]
            and data.get("start_year") != data.get("end_year")
        ):
            return data

    return {"route": "document_rag"}


if __name__ == "__main__":
    questions = [
        "How much did urban built-up land increase in Gujarat between 2005 and 2015?",
        "How much did crop land change in Kangra district between 2005 and 2015?",
        "What are the major types of wasteland in Gujarat?",
    ]

    for question in questions:
        print("\nQUESTION:", question)
        print("ROUTE:", json.dumps(route_question(question), indent=2))

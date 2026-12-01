
import csv
import json
import time
import re
from pathlib import Path

import requests


BASE_DIR = Path(__file__).resolve().parent
INPUT_FILE = BASE_DIR / "baseline_questions.json"
OUTPUT_DIR = BASE_DIR / "results"
API_URL = "http://127.0.0.1:8000/ask"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

def send_request_with_retry(question, max_retries=3):
    for attempt in range(max_retries + 1):
        response = requests.post(
            API_URL,
            json={"question": question},
            timeout=120,
        )

        if response.status_code != 500:
            return response

        if attempt == max_retries:
            return response

        wait_seconds = 30 * (attempt + 1)

        print(
            f"HTTP 500 received. Waiting {wait_seconds}s "
            f"before retry {attempt + 1}/{max_retries}..."
        )

        time.sleep(wait_seconds)

    return response

def run_evaluation():
    with open(INPUT_FILE, "r", encoding="utf-8") as file:
        questions = json.load(file)

    results = []

    for item in questions:
        print(f"\nTesting {item['id']}: {item['question']}")

        start_time = time.perf_counter()

        try:
            response = send_request_with_retry(item["question"])

            elapsed = round(time.perf_counter() - start_time, 2)
            response.raise_for_status()

            output = response.json()
            actual_route = output.get("method", "unknown")

            route_correct = (
                actual_route == item["expected_route"]
            )

            record = {
                "id": item["id"],
                "theme": item["theme"],
                "question": item["question"],
                "expected_route": item["expected_route"],
                "actual_route": actual_route,
                "route_correct": route_correct,
                "response_time_seconds": elapsed,
                "api_success": True,
                "reference_status": item["reference_status"],
                "expected_change_sq_km": item.get(
                    "expected_change_sq_km"
                ),
                "expected_percentage_change": item.get(
                    "expected_percentage_change"
                ),
                "answer": output.get("answer", ""),
                "sources": json.dumps(
                    output.get("sources", []),
                    ensure_ascii=False,
                ),
                "warnings": json.dumps(
                    output.get("warnings", []),
                    ensure_ascii=False,
                ),
            }

            print(f"Route: {actual_route}")
            print(f"Route correct: {route_correct}")
            print(f"Response time: {elapsed}s")

        except (requests.RequestException, ValueError) as error:
            elapsed = round(time.perf_counter() - start_time, 2)

            record = {
                "id": item["id"],
                "theme": item["theme"],
                "question": item["question"],
                "expected_route": item["expected_route"],
                "actual_route": "ERROR",
                "route_correct": False,
                "response_time_seconds": elapsed,
                "api_success": False,
                "reference_status": item["reference_status"],
                "expected_change_sq_km": item.get(
                    "expected_change_sq_km"
                ),
                "expected_percentage_change": item.get(
                    "expected_percentage_change"
                ),
                "answer": str(error),
                "sources": "[]",
                "warnings": "[]",
            }

            print(f"Error: {error}")

        results.append(record)

    csv_path = OUTPUT_DIR / "baseline_results.csv"
    json_path = OUTPUT_DIR / "baseline_results.json"

    with open(csv_path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=results[0].keys(),
        )
        writer.writeheader()
        writer.writerows(results)

    with open(json_path, "w", encoding="utf-8") as file:
        json.dump(results, file, indent=2, ensure_ascii=False)

    total = len(results)
    successful = sum(r["api_success"] for r in results)
    correct_routes = sum(r["route_correct"] for r in results)

    print("\n" + "=" * 50)
    print("REMOTE GIS BASELINE EVALUATION")
    print("=" * 50)

    print(f"Total questions: {total}")
    print(f"API success rate: {successful / total * 100:.2f}%")
    print(
        f"Routing accuracy: "
        f"{correct_routes / total * 100:.2f}%"
    )

    successful_times = [
        r["response_time_seconds"]
        for r in results
        if r["api_success"]
    ]

    if successful_times:
        average_time = sum(successful_times) / len(successful_times)
        print(f"Average response time: {average_time:.2f}s")

    print(f"\nCSV saved to: {csv_path}")
    print(f"JSON saved to: {json_path}")


if __name__ == "__main__":
    run_evaluation()

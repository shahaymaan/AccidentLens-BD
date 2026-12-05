import json
import hashlib
from pathlib import Path

from scripts.extract_llm import (
    extract_accident,
    test_reports,
    MODEL_NAME,
    EXTRACTION_PROMPT,
    AccidentMention
)

# Define project paths
PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data" / "raw"

OUTPUT_FILE = DATA_DIR / "batch_test_extractions.jsonl"


# Generate a fingerprint for each extraction input
def generate_fingerprint(report):

    configuration = {
        "article_text": report["article_text"],
        "model": MODEL_NAME,
        "prompt": EXTRACTION_PROMPT,
        "schema": AccidentMention.model_json_schema()
    }

    content = json.dumps(
        configuration,
        ensure_ascii=False,
        sort_keys=True
    )

    return hashlib.sha256(
        content.encode("utf-8")
    ).hexdigest()


# Load previously successful extractions
def load_existing_results():

    results = {}

    if OUTPUT_FILE.exists():

        with open(OUTPUT_FILE, encoding="utf-8") as file:

            for line in file:

                if line.strip():

                    record = json.loads(line)
                    results[record["report_id"]] = record

    return results


# Save results safely
def save_results(results):

    temporary_file = OUTPUT_FILE.with_suffix(".tmp")

    with open(temporary_file, "w", encoding="utf-8") as file:

        for record in results.values():

            file.write(
                json.dumps(record, ensure_ascii=False) + "\n"
            )

    temporary_file.replace(OUTPUT_FILE)


# Main batch processing workflow
def main():

    results = load_existing_results()

    successful = 0
    skipped = 0
    failed = 0

    print("AccidentLens BD - Persistent Batch Extraction")
    print("-" * 50)

    print(f"Model: {MODEL_NAME}")
    print(f"Input reports: {len(test_reports)}")
    print(f"Previously saved records: {len(results)}")

    for report in test_reports:

        report_id = report["report_id"]
        fingerprint = generate_fingerprint(report)

        existing = results.get(report_id)

        # Skip unchanged, previously successful reports
        if (
            existing
            and existing.get("input_fingerprint") == fingerprint
        ):

            print(f"\n{report_id}: Already extracted. Skipped.")

            skipped += 1
            continue

        print(f"\n{report_id}: Processing...")

        try:

            extracted = extract_accident(
                report["article_text"]
            )

            record = {
                "report_id": report_id,
                "language": report["language"],
                "data_origin": "synthetic",
                "model": MODEL_NAME,
                "input_fingerprint": fingerprint,
                **extracted,
                "annotation_status": "pending"
            }

            # Save immediately after successful extraction
            updated_results = dict(results)
            updated_results[report_id] = record

            save_results(updated_results)

            results = updated_results
            successful += 1

            print(f"{report_id}: Extracted and saved.")

        except Exception as error:

            failed += 1

            print(f"{report_id}: Extraction or save failed.")
            print(f"Error type: {type(error).__name__}")
            print(f"Error code: {getattr(error, 'code', 'N/A')}")

    # Display batch processing summary
    print("\nBatch extraction summary")
    print("-" * 50)

    print(f"New successful extractions: {successful}")
    print(f"Previously completed reports skipped: {skipped}")
    print(f"Failed reports: {failed}")
    print(f"Total saved records: {len(results)}")

    print(f"\nOutput file: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
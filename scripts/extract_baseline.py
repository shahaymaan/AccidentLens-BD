import json
import re
import unicodedata
from pathlib import Path

# Define project paths
PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data" / "raw"

INPUT_FILE = DATA_DIR / "ingested_reports.jsonl"
OUTPUT_FILE = DATA_DIR / "baseline_extractions.jsonl"


# Normalize Unicode text
def normalize(text):
    return unicodedata.normalize("NFC", text)


# English and Bengali number vocabulary
number_words = {
    "zero": 0, "one": 1, "two": 2,
    "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8,
    "nine": 9, "ten": 10,
    "শূন্য": 0, "এক": 1, "দুই": 2,
    "তিন": 3, "চার": 4, "পাঁচ": 5,
    "ছয়": 6, "সাত": 7, "আট": 8,
    "নয়": 9, "দশ": 10
}

number_words = {
    normalize(key): value
    for key, value in number_words.items()
}

# Match numerical digits or written numbers
number_pattern = (
    r"(?:\d+|"
    + "|".join(sorted(number_words, key=len, reverse=True))
    + ")"
)


# Extract casualty counts
def extract_count(text, language, outcome):

    if language == "bn":

        status = {
            "fatalities": "নিহত",
            "injuries": "আহত"
        }[outcome]

        pattern = (
            rf"(?P<minimum>অন্তত|কমপক্ষে)?\s*"
            rf"(?P<number>{number_pattern})\s*"
            rf"(?:জন|যুবক|মানুষ|যাত্রী)?\s*"
            rf"{status}"
        )

    else:

        status = {
            "fatalities": "killed|dead",
            "injuries": "injured"
        }[outcome]

        pattern = (
            rf"\b(?:(?P<minimum>at least)\s+)?"
            rf"(?P<number>{number_pattern})\s*"
            rf"(?:(?:people|persons|passengers|others|men|women|children)\s+)?"
            rf"(?:(?:were|are|have been)\s+)?"
            rf"(?:{status})\b"
        )

    match = re.search(
        normalize(pattern),
        normalize(text).casefold()
    )

    if not match:
        return None, None

    raw_number = match.group("number")

    if raw_number.isdecimal():
        count = int(raw_number)
    else:
        count = number_words[raw_number]

    qualifier = (
        "minimum" if match.group("minimum")
        else "reported"
    )

    return count, qualifier


# Load ingested articles
with open(INPUT_FILE, encoding="utf-8") as file:
    reports = [
        json.loads(line)
        for line in file
        if line.strip()
    ]

# Extract accident information
results = []

for report in reports:

    text = report["article_text"]
    language = report["language"]

    fatalities, fatality_qualifier = extract_count(
        text, language, "fatalities"
    )

    injuries, injury_qualifier = extract_count(
        text, language, "injuries"
    )

    result = {
        "report_id": report["report_id"],
        "language": language,
        "fatalities": fatalities,
        "fatality_qualifier": fatality_qualifier,
        "injuries": injuries,
        "injury_qualifier": injury_qualifier,
        "annotation_status": "pending"
    }

    results.append(result)

# Save extraction results
with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
    for result in results:
        file.write(
            json.dumps(result, ensure_ascii=False) + "\n"
        )

# Display extraction results
print("AccidentLens BD - Baseline Information Extraction")
print("-" * 50)

print(f"Processed reports: {len(results)}")

for result in results:
    print()
    for key, value in result.items():
        print(f"{key}: {value}")

print(f"\nResults saved to: {OUTPUT_FILE}")
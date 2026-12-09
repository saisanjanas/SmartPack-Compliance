
import json
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[3]
JSON_FILE = BASE_DIR / "Regulatory_Knowledge" / "rule_6.json"


def load_research_records():
    """Load preliminary regulatory research records."""

    if not JSON_FILE.exists():
        raise FileNotFoundError(
            f"Regulatory knowledge file not found: {JSON_FILE}"
        )

    with open(JSON_FILE, "r", encoding="utf-8") as file:
        data = json.load(file)

    if "requirements" not in data:
        raise ValueError("JSON must contain a requirements field.")

    if not isinstance(data["requirements"], list):
        raise ValueError("Requirements must be stored as a list.")

    return data


def get_all_rules():
    """Return all research records, including pending records."""

    data = load_research_records()
    return data["requirements"]


def get_verified_rules():
    """Return only legally verified rules."""

    return [
        rule for rule in get_all_rules()
        if rule.get("verification_status") == "VERIFIED"
    ]


if __name__ == "__main__":

    try:
        all_rules = get_all_rules()
        verified_rules = get_verified_rules()

        print("REGULATORY KNOWLEDGE BASE")
        print("=========================")
        print("Total research records:", len(all_rules))
        print("Verified rules:", len(verified_rules))
        print("Pending rules:", len(all_rules) - len(verified_rules))

        for rule in all_rules:
            print(
                rule["rule_id"],
                "-",
                rule["verification_status"]
            )

    except (FileNotFoundError, ValueError, json.JSONDecodeError) as error:
        print("Error:", error)

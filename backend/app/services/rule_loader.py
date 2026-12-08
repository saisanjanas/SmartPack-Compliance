
import json
from pathlib import Path


# Locate the main SmartPack project directory
BASE_DIR = Path(__file__).resolve().parents[3]

# Regulatory JSON file
JSON_FILE = BASE_DIR / "Regulatory_Knowledge" / "rule_6.json"


def load_research_records():
    """
    Load preliminary regulatory research records.
    These records are not automatically treated as verified law.
    """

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


def get_verified_rules():
    """
    Return only records explicitly marked as legally verified.
    """

    data = load_research_records()

    verified_rules = [
        rule
        for rule in data["requirements"]
        if rule.get("verification_status") == "VERIFIED"
    ]

    return verified_rules


if __name__ == "__main__":

    try:
        knowledge_base = load_research_records()

        print("Regulatory knowledge base loaded successfully!")

        print(
            "Total research records:",
            len(knowledge_base["requirements"])
        )

        print(
            "Verified rules:",
            len(get_verified_rules())
        )

        print("\nResearch requirements:")

        for rule in knowledge_base["requirements"]:
            print(
                rule["rule_id"],
                "-",
                rule["requirement"],
                "-",
                rule["verification_status"]
            )

    except (FileNotFoundError, ValueError, json.JSONDecodeError) as error:
        print("Error loading regulatory records:", error)

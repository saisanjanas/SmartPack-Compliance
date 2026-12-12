
import json
from datetime import date
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[3]
CATALOGUE_FILE = (
    BASE_DIR
    / "Regulatory_Knowledge"
    / "regulatory_rule_catalogue.json"
)


def load_catalogue():
    if not CATALOGUE_FILE.exists():
        raise FileNotFoundError(
            f"Regulatory catalogue not found: {CATALOGUE_FILE}"
        )

    with open(CATALOGUE_FILE, "r", encoding="utf-8") as file:
        catalogue = json.load(file)

    catalogue.setdefault("rules", [])
    catalogue.setdefault("evidence_records", [])
    catalogue.setdefault("amendments", [])

    return catalogue


def get_all_rules():
    return load_catalogue()["rules"]


def get_all_evidence():
    return load_catalogue()["evidence_records"]


def parse_date(value):
    if not value:
        return None

    try:
        return date.fromisoformat(str(value)[:10])
    except (ValueError, TypeError):
        return None


def validate_rule(rule):
    """Validate a rule using its existing nested JSON structure."""
    errors = []

    required_fields = [
        "rule_id",
        "version_id",
        "framework",
        "requirement",
    ]

    for field in required_fields:
        if not rule.get(field):
            errors.append(f"Missing required field: {field}")

    legal_reference = rule.get("legal_reference", {})
    applicability = rule.get("applicability", {})
    effective_period = rule.get("effective_period", {})
    source_evidence = rule.get("source_evidence", {})

    if not legal_reference.get("sub_clause"):
        errors.append("Exact legal sub-clause is missing.")

    if not effective_period.get("effective_from"):
        errors.append("Effective date is missing.")

    if effective_period.get("effective_from"):
        if not parse_date(effective_period["effective_from"]):
            errors.append("Invalid effective date.")

    if not effective_period.get("legal_status"):
        errors.append("Legal status is missing.")

    allowed_statuses = {
        "IN_FORCE",
        "SCHEDULED",
        "REPEALED",
        "SUPERSEDED",
        "DRAFT",
    }

    if effective_period.get("legal_status") not in allowed_statuses:
        errors.append("Unknown legal status.")

    if not source_evidence.get("official_source"):
        errors.append("Official source URL is missing.")

    if not applicability.get("conditions") and not applicability.get(
        "product_categories"
    ):
        errors.append("Applicability conditions are missing.")

    if rule.get("verification_status") != "VERIFIED":
        errors.append("Rule has not passed legal verification.")

    if rule.get("automation_status") != "ENABLED":
        errors.append(
            "Automation is not enabled: "
            + str(rule.get("automation_status"))
        )

    return {
        "valid": len(errors) == 0,
        "errors": errors,
    }


def is_rule_effective(rule, on_date=None):
    """Check legal effectiveness and automation readiness."""
    on_date = on_date or date.today()

    if isinstance(on_date, str):
        on_date = parse_date(on_date)

    if not on_date:
        return False

    validation = validate_rule(rule)

    if not validation["valid"]:
        return False

    period = rule.get("effective_period", {})
    status = period.get("legal_status")

    if status not in {"IN_FORCE", "SCHEDULED"}:
        return False

    start = parse_date(period.get("effective_from"))
    end = parse_date(period.get("effective_until"))

    if not start or on_date < start:
        return False

    if end and on_date > end:
        return False

    return True


def get_verified_rules(on_date=None):
    return [
        rule
        for rule in get_all_rules()
        if is_rule_effective(rule, on_date)
    ]


def get_rules_by_framework(framework, on_date=None):
    return [
        rule
        for rule in get_verified_rules(on_date)
        if rule.get("framework") == framework
    ]


def get_rules_by_topic(topic, on_date=None):
    topic = topic.strip().lower()

    return [
        rule
        for rule in get_verified_rules(on_date)
        if topic in str(rule.get("topic", "")).lower()
        or topic in str(rule.get("requirement", "")).lower()
    ]


def get_rule_by_id(rule_id):
    return [
        rule
        for rule in get_all_rules()
        if rule.get("rule_id") == rule_id
    ]


def get_catalogue_statistics():
    catalogue = load_catalogue()
    rules = catalogue["rules"]

    verified = sum(
        rule.get("verification_status") == "VERIFIED"
        for rule in rules
    )

    scheduled = sum(
        rule.get("effective_period", {}).get("legal_status")
        == "SCHEDULED"
        for rule in rules
    )

    disabled = sum(
        rule.get("automation_status") != "ENABLED"
        for rule in rules
    )

    return {
        "catalogue_version": catalogue.get("catalogue_version"),
        "total_rules": len(rules),
        "verified_rules": verified,
        "pending_rules": len(rules) - verified,
        "currently_usable_rules": len(get_verified_rules()),
        "scheduled_rules": scheduled,
        "automation_not_enabled": disabled,
        "evidence_records": len(catalogue["evidence_records"]),
        "amendments": len(catalogue["amendments"]),
    }


if __name__ == "__main__":
    print("SMARTPACK REGULATORY RULE MANAGER")
    print("-" * 45)

    for key, value in get_catalogue_statistics().items():
        print(f"{key}: {value}")

    print("\nIndividual rule validation:")

    for rule in get_all_rules():
        print(f"\n{rule['rule_id']}")
        result = validate_rule(rule)
        print("Valid:", result["valid"])

        for error in result["errors"]:
            print(" -", error)

    print("\nCurrently usable rules:")

    for rule in get_verified_rules():
        print(rule["rule_id"])

    print("\nRule manager test completed.")

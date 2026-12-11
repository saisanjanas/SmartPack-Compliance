
import copy
import json
import os
import tempfile

from datetime import date, timedelta
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[3]

CATALOGUE_FILE = (
    BASE_DIR
    / "Regulatory_Knowledge"
    / "regulatory_rule_catalogue.json"
)


class VersionManagementError(Exception):
    pass


def load_catalogue():
    with CATALOGUE_FILE.open("r", encoding="utf-8") as file:
        catalogue = json.load(file)

    if not isinstance(catalogue.get("rules"), list):
        raise VersionManagementError(
            "Invalid catalogue: expected a rules list."
        )

    if not isinstance(catalogue.get("amendments"), list):
        raise VersionManagementError(
            "Invalid catalogue: expected an amendments list."
        )

    return catalogue


def update_statistics(catalogue):
    """Update rule statistics without altering evidence counts."""

    rules = catalogue["rules"]
    amendments = catalogue["amendments"]

    statistics = catalogue.setdefault("statistics", {})

    statistics["total_rules"] = len(rules)
    statistics["verified_rules"] = sum(
        rule.get("verification_status") == "VERIFIED"
        for rule in rules
    )
    statistics["pending_rules"] = sum(
        rule.get("verification_status") != "VERIFIED"
        for rule in rules
    )
    statistics["total_amendments"] = len(amendments)

    # Evidence records are maintained independently.
    statistics.setdefault("evidence_records", 0)


def save_catalogue_atomically(catalogue):
    """Save through a temporary file to reduce corruption risk."""

    CATALOGUE_FILE.parent.mkdir(parents=True, exist_ok=True)

    fd, temp_path = tempfile.mkstemp(
        dir=CATALOGUE_FILE.parent,
        suffix=".tmp"
    )

    try:
        with os.fdopen(fd, "w", encoding="utf-8") as file:
            json.dump(
                catalogue,
                file,
                indent=2,
                ensure_ascii=False
            )

        os.replace(temp_path, CATALOGUE_FILE)

    except Exception:
        if os.path.exists(temp_path):
            os.remove(temp_path)
        raise


def validate_amendment(amendment):
    required = [
        "amendment_id",
        "notification_title",
        "notification_number",
        "notification_date",
        "effective_date",
        "official_source"
    ]

    for field in required:
        if not amendment.get(field):
            raise VersionManagementError(
                f"Missing amendment field: {field}"
            )

    try:
        notification_date = date.fromisoformat(
            amendment["notification_date"]
        )
        effective_date = date.fromisoformat(
            amendment["effective_date"]
        )
    except ValueError as error:
        raise VersionManagementError(
            "Amendment dates must use YYYY-MM-DD."
        ) from error

    if effective_date < notification_date:
        raise VersionManagementError(
            "Effective date cannot precede notification date."
        )


def create_rule_version(rule_id, new_rule, amendment, reviewer):
    """
    Register a replacement rule version.

    This function:
    - Preserves previous versions.
    - Closes the previous version's effective period.
    - Registers the replacement version.
    - Keeps automation disabled pending separate approval.

    It does NOT independently verify legislation or enable automation.
    """

    if not reviewer:
        raise VersionManagementError(
            "A reviewer identifier is required."
        )

    validate_amendment(amendment)

    if new_rule.get("rule_id") != rule_id:
        raise VersionManagementError(
            "The new rule must retain the original logical rule ID."
        )

    if not new_rule.get("version_id"):
        raise VersionManagementError(
            "A unique version_id is required."
        )

    if new_rule.get("verification_status") not in (
        "VERIFIED",
        "PENDING_LEGAL_REVIEW"
    ):
        raise VersionManagementError(
            "Replacement version must have an explicit review status."
        )

    if not isinstance(new_rule.get("effective_period"), dict):
        raise VersionManagementError(
            "The replacement rule needs an effective_period object."
        )

    catalogue = load_catalogue()
    rules = catalogue["rules"]

    existing_versions = [
        rule for rule in rules
        if rule.get("rule_id") == rule_id
    ]

    if not existing_versions:
        raise VersionManagementError(
            f"No existing rule found for {rule_id}."
        )

    if any(
        rule.get("version_id") == new_rule["version_id"]
        for rule in rules
    ):
        raise VersionManagementError(
            "This version ID already exists."
        )

    existing_framework = existing_versions[0].get("framework")

    if new_rule.get("framework") != existing_framework:
        raise VersionManagementError(
            "A rule cannot change its regulatory framework."
        )

    stored_amendment = next(
        (
            item for item in catalogue["amendments"]
            if item.get("amendment_id")
            == amendment["amendment_id"]
        ),
        None
    )

    if stored_amendment is None:
        raise VersionManagementError(
            "Amendment must already exist in the catalogue."
        )

    if stored_amendment.get("verification_status") != "SOURCE_VERIFIED":
        raise VersionManagementError(
            "Amendment source has not been verified."
        )

    if stored_amendment.get("affected_rule") != rule_id:
        raise VersionManagementError(
            "Amendment does not identify this rule as affected."
        )

    effective_date = date.fromisoformat(
        amendment["effective_date"]
    )

    current_versions = [
        rule for rule in existing_versions
        if rule.get("effective_period", {}).get("legal_status")
        == "IN_FORCE"
    ]

    for old_rule in current_versions:
        old_start = date.fromisoformat(
            old_rule["effective_period"]["effective_from"]
        )

        if effective_date <= old_start:
            raise VersionManagementError(
                "Replacement must take effect after the existing version."
            )

    # Work on a copy so failed operations cannot partially modify the catalogue.
    updated_catalogue = copy.deepcopy(catalogue)

    updated_rules = updated_catalogue["rules"]

    for old_rule in updated_rules:
        if (
            old_rule.get("rule_id") == rule_id
            and old_rule.get("effective_period", {}).get("legal_status")
            == "IN_FORCE"
        ):
            old_rule["effective_period"]["effective_until"] = (
                effective_date - timedelta(days=1)
            ).isoformat()

            old_rule["effective_period"]["legal_status"] = "SUPERSEDED"
            old_rule["automation_status"] = "DISABLED"

    replacement = copy.deepcopy(new_rule)

    replacement["effective_period"]["effective_from"] = (
        effective_date.isoformat()
    )
    replacement["effective_period"]["effective_until"] = None

    replacement["effective_period"]["legal_status"] = (
        "IN_FORCE"
        if effective_date <= date.today()
        else "SCHEDULED"
    )

    # Never activate a rule merely because its effective date has arrived.
    replacement["automation_status"] = "DISABLED"

    history = replacement.get("amendment_history", [])

    history.append({
        "amendment_id": amendment["amendment_id"],
        "notification_number": amendment["notification_number"],
        "notification_date": amendment["notification_date"],
        "effective_date": amendment["effective_date"],
        "official_source": amendment["official_source"],
        "registered_by": reviewer,
        "registered_on": date.today().isoformat()
    })

    replacement["amendment_history"] = history

    updated_rules.append(replacement)

    stored_amendment = next(
        item for item in updated_catalogue["amendments"]
        if item.get("amendment_id") == amendment["amendment_id"]
    )
    stored_amendment["implementation_status"] = "VERSION_REGISTERED"

    update_statistics(updated_catalogue)
    save_catalogue_atomically(updated_catalogue)

    return {
        "success": True,
        "rule_id": rule_id,
        "new_version": replacement["version_id"],
        "effective_date": effective_date.isoformat(),
        "legal_status": replacement["effective_period"]["legal_status"],
        "verification_status": replacement["verification_status"],
        "automation_status": replacement["automation_status"]
    }


def get_rule_history(rule_id):
    catalogue = load_catalogue()

    history = [
        rule for rule in catalogue["rules"]
        if rule.get("rule_id") == rule_id
    ]

    return sorted(
        history,
        key=lambda rule: (
            rule.get("effective_period", {}).get(
                "effective_from"
            ) or ""
        )
    )


if __name__ == "__main__":
    catalogue = load_catalogue()

    print("SMARTPACK REGULATORY VERSION MANAGER")
    print("=" * 42)
    print("Catalogue version:", catalogue.get("catalogue_version"))
    print("Total rules:", len(catalogue["rules"]))
    print("Total amendments:", len(catalogue["amendments"]))
    print(
        "Evidence records:",
        catalogue.get("statistics", {}).get("evidence_records")
    )
    print("Version history: READY")
    print("Future-effective versions: SUPPORTED")
    print("Automatic legal verification: NOT PERFORMED")
    print("Automatic rule activation: DISABLED")

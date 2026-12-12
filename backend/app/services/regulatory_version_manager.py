import copy
import json
import os
import tempfile

from datetime import date, timedelta
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[3]
CATALOGUE_FILE = (
    BASE_DIR / "Regulatory_Knowledge" / "regulatory_rule_catalogue.json"
)


class VersionManagementError(Exception):
    pass


def load_catalogue():
    with CATALOGUE_FILE.open("r", encoding="utf-8") as file:
        catalogue = json.load(file)

    if not isinstance(catalogue.get("rules"), list):
        raise VersionManagementError("Invalid catalogue: expected a rules list.")
    if not isinstance(catalogue.get("amendments"), list):
        raise VersionManagementError("Invalid catalogue: expected an amendments list.")
    return catalogue


def update_statistics(catalogue):
    rules = catalogue["rules"]
    amendments = catalogue["amendments"]
    statistics = catalogue.setdefault("statistics", {})
    statistics["total_rules"] = len(rules)
    statistics["verified_rules"] = sum(
        rule.get("verification_status") == "VERIFIED" for rule in rules
    )
    statistics["pending_rules"] = sum(
        rule.get("verification_status") != "VERIFIED" for rule in rules
    )
    statistics["total_amendments"] = len(amendments)
    statistics.setdefault("evidence_records", 0)


def save_catalogue_atomically(catalogue):
    CATALOGUE_FILE.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_path = tempfile.mkstemp(dir=CATALOGUE_FILE.parent, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as file:
            json.dump(catalogue, file, indent=2, ensure_ascii=False)
        os.replace(temp_path, CATALOGUE_FILE)
    except Exception:
        if os.path.exists(temp_path):
            os.remove(temp_path)
        raise


def validate_amendment(amendment):
    required = [
        "amendment_id", "notification_title", "notification_number",
        "notification_date", "effective_date", "official_source"
    ]
    for field in required:
        if not amendment.get(field):
            raise VersionManagementError(f"Missing amendment field: {field}")
    try:
        notification_date = date.fromisoformat(amendment["notification_date"])
        effective_date = date.fromisoformat(amendment["effective_date"])
    except (TypeError, ValueError) as error:
        raise VersionManagementError("Amendment dates must use YYYY-MM-DD.") from error
    if effective_date < notification_date:
        raise VersionManagementError("Effective date cannot precede notification date.")


def create_rule_version(rule_id, new_rule, amendment, reviewer):
    """
    Register a replacement version without ending the old version early.

    A future replacement closes the old version's date range but leaves its
    legal_status IN_FORCE until the effective date arrives. The old version's
    automation status is preserved; the new version is always DISABLED.
    """
    if not reviewer or not str(reviewer).strip():
        raise VersionManagementError("A reviewer identifier is required.")
    validate_amendment(amendment)

    if new_rule.get("rule_id") != rule_id:
        raise VersionManagementError("The new rule must retain the original logical rule ID.")
    if not new_rule.get("version_id"):
        raise VersionManagementError("A unique version_id is required.")
    if new_rule.get("verification_status") not in ("VERIFIED", "PENDING_LEGAL_REVIEW"):
        raise VersionManagementError("Replacement version must have an explicit review status.")
    if not isinstance(new_rule.get("effective_period"), dict):
        raise VersionManagementError("The replacement rule needs an effective_period object.")

    catalogue = load_catalogue()
    existing_versions = [r for r in catalogue["rules"] if r.get("rule_id") == rule_id]
    if not existing_versions:
        raise VersionManagementError(f"No existing rule found for {rule_id}.")
    if any(r.get("version_id") == new_rule["version_id"] for r in catalogue["rules"]):
        raise VersionManagementError("This version ID already exists.")
    if new_rule.get("framework") != existing_versions[0].get("framework"):
        raise VersionManagementError("A rule cannot change its regulatory framework.")

    stored_amendment = next(
        (a for a in catalogue["amendments"]
         if a.get("amendment_id") == amendment["amendment_id"]),
        None
    )
    if stored_amendment is None:
        raise VersionManagementError("Amendment must already exist in the catalogue.")
    if stored_amendment.get("verification_status") != "SOURCE_VERIFIED":
        raise VersionManagementError("Amendment source has not been verified.")
    if stored_amendment.get("affected_rule") != rule_id:
        raise VersionManagementError("Amendment does not identify this rule as affected.")

    effective_date = date.fromisoformat(amendment["effective_date"])
    old_versions_to_close = [
        r for r in existing_versions
        if r.get("effective_period", {}).get("legal_status") == "IN_FORCE"
        and not r.get("effective_period", {}).get("effective_until")
    ]
    for old_rule in old_versions_to_close:
        old_start = date.fromisoformat(old_rule["effective_period"]["effective_from"])
        if effective_date <= old_start:
            raise VersionManagementError(
                "Replacement must take effect after the existing version."
            )

    updated = copy.deepcopy(catalogue)
    for old_rule in updated["rules"]:
        if (old_rule.get("rule_id") == rule_id
                and old_rule.get("effective_period", {}).get("legal_status") == "IN_FORCE"
                and not old_rule.get("effective_period", {}).get("effective_until")):
            old_rule["effective_period"]["effective_until"] = (
                effective_date - timedelta(days=1)
            ).isoformat()
            # Keep the old version IN_FORCE through its final lawful day.
            # Preserve PENDING_ENGINE_SUPPORT / ENABLED exactly as recorded.
            if effective_date <= date.today():
                old_rule["effective_period"]["legal_status"] = "SUPERSEDED"

    replacement = copy.deepcopy(new_rule)
    replacement["effective_period"]["effective_from"] = effective_date.isoformat()
    replacement["effective_period"]["effective_until"] = None
    replacement["effective_period"]["legal_status"] = (
        "IN_FORCE" if effective_date <= date.today() else "SCHEDULED"
    )
    replacement["automation_status"] = "DISABLED"

    history = replacement.get("amendment_history", [])
    history.append({
        "amendment_id": amendment["amendment_id"],
        "notification_number": amendment["notification_number"],
        "notification_date": amendment["notification_date"],
        "effective_date": amendment["effective_date"],
        "official_source": amendment["official_source"],
        "registered_by": str(reviewer).strip(),
        "registered_on": date.today().isoformat()
    })
    replacement["amendment_history"] = history
    updated["rules"].append(replacement)

    stored = next(
        a for a in updated["amendments"]
        if a.get("amendment_id") == amendment["amendment_id"]
    )
    stored["implementation_status"] = "VERSION_REGISTERED"
    update_statistics(updated)
    save_catalogue_atomically(updated)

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
    history = [r for r in catalogue["rules"] if r.get("rule_id") == rule_id]
    return sorted(
        history,
        key=lambda rule: rule.get("effective_period", {}).get("effective_from") or ""
    )

# Batch 21 governed APIs. Existing compatibility functions above remain intact.
def audit_rule_lifecycle(as_of=None):
    """Audit the persisted catalogue's version chronology without mutation."""
    from .regulatory_lifecycle_governance import audit_rule_lifecycle as _audit
    return _audit(load_catalogue(), as_of=as_of)


def validate_amendment_registration(amendment):
    """Strict Batch 21 amendment registration validation."""
    from .regulatory_lifecycle_governance import validate_amendment_registration as _validate
    catalogue = load_catalogue()
    return _validate(amendment, catalogue.get("amendments", []))


def register_amendment_record(amendment, registered_by):
    """Register source-identified amendment metadata; never legally verifies it."""
    if not isinstance(registered_by, str) or not registered_by.strip():
        raise VersionManagementError("registered_by must be a non-empty reviewer identifier.")
    validation = validate_amendment_registration(amendment)
    if not validation["valid"]:
        raise VersionManagementError("Invalid amendment registration: " + "; ".join(validation["errors"]))
    catalogue = load_catalogue()
    stored = copy.deepcopy(amendment)
    stored["verification_status"] = "PENDING_LEGAL_REVIEW"
    stored["review_stage"] = "SOURCE_IDENTIFIED"
    stored["registered_by"] = registered_by.strip()
    stored["implementation_status"] = "NOT_IMPLEMENTED"
    stored["automation_authorized"] = False
    catalogue["amendments"].append(stored)
    update_statistics(catalogue)
    save_catalogue_atomically(catalogue)
    return {"success": True, "amendment_id": stored["amendment_id"],
            "verification_status": stored["verification_status"],
            "review_stage": stored["review_stage"], "automation_authorized": False}


def preview_governed_rule_version(rule_id, new_rule, amendment_id, reviewer, as_of=None):
    """Strict non-mutating preview before a version registration operation."""
    from .regulatory_lifecycle_governance import preview_rule_version_transition
    return preview_rule_version_transition(load_catalogue(), rule_id, new_rule,
                                           amendment_id, reviewer, as_of=as_of)


def create_governed_rule_version(rule_id, new_rule, amendment, reviewer, as_of=None):
    """Create a replacement only after strict transition preview passes.

    The existing create_rule_version remains the persistence implementation;
    this wrapper adds chronology, source registration and transition checks.
    Replacement automation remains disabled by design.
    """
    amendment_id = amendment.get("amendment_id") if isinstance(amendment, dict) else None
    preview = preview_governed_rule_version(rule_id, new_rule, amendment_id,
                                            reviewer, as_of=as_of)
    if not preview.get("valid"):
        raise VersionManagementError("Governed version transition rejected: " + "; ".join(preview.get("errors", [])))
    # Use the persisted, source-reviewed amendment record, never caller-supplied
    # date/source fields, as the authority for the version transition.
    catalogue = load_catalogue()
    stored_amendment = next((item for item in catalogue["amendments"]
                             if item.get("amendment_id") == amendment_id), None)
    if stored_amendment is None:
        raise VersionManagementError("Registered amendment disappeared before version creation.")
    return create_rule_version(rule_id, new_rule, stored_amendment, reviewer)

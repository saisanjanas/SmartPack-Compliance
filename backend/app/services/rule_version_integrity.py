import copy
import json
import shutil
from datetime import datetime
from pathlib import Path

from app.services import regulatory_version_manager as version_manager


RULE_ID = "LM_PCR_6_10A"
V1_ID = "LM_PCR_6_10A_2026_V1"
V2_ID = "LM_PCR_6_10A_2027_V2"
AMENDMENT_ID = "LM_GSR_312_E_2026"
V1_END = "2027-06-30"
V2_START = "2027-07-01"


class RuleVersionIntegrityError(Exception):
    pass


def repair_rule_6_10a_v1_continuity():
    """
    Repair Batch 4's premature SUPERSEDED status.
    The V1 automation status is preserved as PENDING_ENGINE_SUPPORT.
    """
    path = version_manager.CATALOGUE_FILE
    catalogue = version_manager.load_catalogue()
    rules = catalogue["rules"]

    v1_matches = [
        r for r in rules
        if r.get("rule_id") == RULE_ID and r.get("version_id") == V1_ID
    ]
    v2_matches = [
        r for r in rules
        if r.get("rule_id") == RULE_ID and r.get("version_id") == V2_ID
    ]
    amendments = [
        a for a in catalogue["amendments"]
        if a.get("amendment_id") == AMENDMENT_ID
    ]

    if len(v1_matches) != 1 or len(v2_matches) != 1:
        raise RuleVersionIntegrityError(
            "Expected exactly one Rule 6(10A) V1 and one V2; no changes made."
        )
    if len(amendments) != 1:
        raise RuleVersionIntegrityError(
            "Expected exactly one G.S.R. 312(E) amendment record; no changes made."
        )

    v1, v2, amendment = v1_matches[0], v2_matches[0], amendments[0]
    v1_period = v1.get("effective_period", {})
    v2_period = v2.get("effective_period", {})

    if v1_period.get("effective_from") != "2026-07-01":
        raise RuleVersionIntegrityError("Unexpected V1 start date; no changes made.")
    if v2_period.get("effective_from") != V2_START:
        raise RuleVersionIntegrityError("Unexpected V2 start date; no changes made.")
    if v2_period.get("legal_status") != "SCHEDULED":
        raise RuleVersionIntegrityError("V2 is not SCHEDULED; no changes made.")
    if v2.get("automation_status") != "DISABLED":
        raise RuleVersionIntegrityError("V2 automation is not DISABLED; no changes made.")
    if v2.get("verification_status") != "VERIFIED":
        raise RuleVersionIntegrityError("V2 verification status differs from expected; no changes made.")
    if amendment.get("effective_date") != V2_START:
        raise RuleVersionIntegrityError("Amendment effective date mismatch; no changes made.")

    if (v1_period.get("effective_until") == V1_END
            and v1_period.get("legal_status") == "IN_FORCE"):
        return {
            "success": True,
            "already_correct": True,
            "v1_version": V1_ID,
            "v1_legal_status": "IN_FORCE",
            "v1_automation_status": v1.get("automation_status"),
            "v2_version": V2_ID,
            "v2_legal_status": "SCHEDULED",
            "v2_automation_status": "DISABLED",
        }

    if v1.get("automation_status") not in ("DISABLED", "PENDING_ENGINE_SUPPORT"):
        raise RuleVersionIntegrityError(
            "Unexpected V1 automation status; refusing to alter it."
        )

    updated = copy.deepcopy(catalogue)
    updated_v1 = next(
        r for r in updated["rules"]
        if r.get("rule_id") == RULE_ID and r.get("version_id") == V1_ID
    )
    updated_v1["effective_period"]["effective_until"] = V1_END
    updated_v1["effective_period"]["legal_status"] = "IN_FORCE"
    # The original catalogue had PENDING_ENGINE_SUPPORT. Restore that known
    # blocked state rather than enabling the evaluator.
    updated_v1["automation_status"] = "PENDING_ENGINE_SUPPORT"

    version_manager.update_statistics(updated)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup = path.with_name(path.name + f".bak_batch5_{timestamp}")
    shutil.copy2(path, backup)
    version_manager.save_catalogue_atomically(updated)

    return {
        "success": True,
        "already_correct": False,
        "backup": str(backup),
        "v1_version": V1_ID,
        "v1_legal_status": "IN_FORCE",
        "v1_effective_until": V1_END,
        "v1_automation_status": "PENDING_ENGINE_SUPPORT",
        "v2_version": V2_ID,
        "v2_legal_status": "SCHEDULED",
        "v2_effective_date": V2_START,
        "v2_automation_status": "DISABLED",
    }

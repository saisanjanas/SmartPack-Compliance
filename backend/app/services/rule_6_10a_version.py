"""
Controlled version transition for Legal Metrology Rule 6(10A).

Registers the G.S.R. 312(E) replacement as a scheduled V2.
It deliberately leaves automation DISABLED. Registration does not
authorize production evaluation or activate the replacement rule.
"""
import copy

from app.services import regulatory_version_manager as version_manager


RULE_ID = "LM_PCR_6_10A"
OLD_VERSION_ID = "LM_PCR_6_10A_2026_V1"
NEW_VERSION_ID = "LM_PCR_6_10A_2027_V2"
AMENDMENT_ID = "LM_GSR_312_E_2026"
EFFECTIVE_DATE = "2027-07-01"
OFFICIAL_SOURCE = (
    "https://consumeraffairs.gov.in/public/upload/files/"
    "2026.4.27%20PCR%202nd%20COO%20from%201.7.2027_1777348681.pdf"
)


class RuleTransitionError(Exception):
    pass


def build_replacement_rule(current_rule):
    """Build V2 from V1 while preserving unrelated rule metadata."""
    if not isinstance(current_rule, dict):
        raise RuleTransitionError("Current rule must be an object.")

    if current_rule.get("rule_id") != RULE_ID:
        raise RuleTransitionError("Unexpected logical rule ID.")

    if current_rule.get("version_id") != OLD_VERSION_ID:
        raise RuleTransitionError("Expected the known V1 rule version.")

    replacement = copy.deepcopy(current_rule)
    replacement["version_id"] = NEW_VERSION_ID
    replacement["requirement"] = (
        "Every e-commerce entity offering for sale any imported product "
        "shall ensure that the product listing of such imported product "
        "contains a searchable and sortable filter specifying the country "
        "of origin."
    )
    replacement["legal_reference"] = {
        "act_or_regulation": "Legal Metrology (Packaged Commodities) Rules, 2011",
        "chapter": None,
        "regulation_or_rule": "Rule 6",
        "sub_clause": "Rule 6(10A)",
        "amending_notification": "G.S.R. 312(E), 27 April 2026",
    }
    replacement["effective_period"] = {
        "effective_from": EFFECTIVE_DATE,
        "effective_until": None,
        "legal_status": "SCHEDULED",
    }
    replacement["source_evidence"] = {
        "document": (
            "Legal Metrology (Packaged Commodities) Second Amendment Rules, 2026"
        ),
        "notification_number": "G.S.R. 312(E)",
        "notification_date": "2026-04-27",
        "official_source": OFFICIAL_SOURCE,
        "page": 2,
        "source_wording": (
            "Every e-commerce entity offering for sale any imported product "
            "shall, with effect from the 1st day of July, 2027, ensure that "
            "the product listing of such imported product contains a "
            "searchable and sortable filter specifying the country of origin."
        ),
    }
    replacement["validation"] = {
        "method": "CONDITIONAL_METADATA_CHECK",
        "required_fields": [
            "is_ecommerce_listing",
            "is_imported",
            "country_of_origin",
            "country_of_origin_filter_searchable",
            "country_of_origin_filter_sortable",
        ],
        "expected_condition": (
            "For an imported product offered for sale by an e-commerce entity, "
            "the product listing must contain a searchable and sortable "
            "country-of-origin filter."
        ),
    }
    replacement["verification_status"] = "VERIFIED"
    replacement["automation_status"] = "DISABLED"
    replacement["amendment_history"] = []
    return replacement


def register_rule_6_10a_v2(reviewer):
    """
    Register the future legal wording as V2.

    Safe to rerun: an existing V2 is reported without creating a duplicate.
    """
    if not reviewer or not str(reviewer).strip():
        raise RuleTransitionError("A reviewer identifier is required.")

    catalogue = version_manager.load_catalogue()
    rules = catalogue.get("rules", [])
    versions = [
        rule for rule in rules
        if rule.get("rule_id") == RULE_ID
    ]

    existing_v2 = next(
        (rule for rule in versions if rule.get("version_id") == NEW_VERSION_ID),
        None,
    )
    if existing_v2:
        return {
            "success": True,
            "already_registered": True,
            "rule_id": RULE_ID,
            "version_id": NEW_VERSION_ID,
            "effective_date": EFFECTIVE_DATE,
            "legal_status": existing_v2.get("effective_period", {}).get("legal_status"),
            "automation_status": existing_v2.get("automation_status"),
        }

    current_v1 = next(
        (rule for rule in versions if rule.get("version_id") == OLD_VERSION_ID),
        None,
    )
    if current_v1 is None:
        raise RuleTransitionError(
            "The expected V1 rule was not found; catalogue was not changed."
        )

    amendment = next(
        (
            item for item in catalogue.get("amendments", [])
            if item.get("amendment_id") == AMENDMENT_ID
        ),
        None,
    )
    if amendment is None:
        raise RuleTransitionError(
            "The source-verified G.S.R. 312(E) amendment is missing."
        )

    replacement = build_replacement_rule(current_v1)
    return version_manager.create_governed_rule_version(
        RULE_ID,
        replacement,
        amendment,
        str(reviewer).strip(),
    )

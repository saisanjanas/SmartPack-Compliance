
import re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation


PASS = "pass"
FAIL = "fail"
WARNING = "warning"
NEEDS_REVIEW = "needs_review"
NOT_APPLICABLE = "not_applicable"


# ---------------------------------------------------------
# 1. GENERAL FIELD UTILITIES
# ---------------------------------------------------------

def has_value(value):
    return value is not None and str(value).strip() != ""


def get_nested_value(data, path):
    """Read nested structured product data using dot notation."""
    current = data

    for part in path.split("."):
        if not isinstance(current, dict):
            return None

        current = current.get(part)

    return current


def parse_decimal(value):
    """Convert a numeric value or numeric string into Decimal."""
    if isinstance(value, bool) or value is None:
        return None

    if isinstance(value, (int, float, Decimal)):
        try:
            return Decimal(str(value))
        except InvalidOperation:
            return None

    # Remove common currency symbols and grouping commas.
    cleaned = str(value).strip()
    cleaned = cleaned.replace(",", "")
    cleaned = re.sub(r"^[₹$€£]\s*", "", cleaned)

    match = re.search(r"-?\d+(?:\.\d+)?", cleaned)

    if not match:
        return None

    try:
        return Decimal(match.group())
    except InvalidOperation:
        return None


def parse_date(value):
    """Parse only explicitly supported date formats."""
    if isinstance(value, datetime):
        return value.date()

    if isinstance(value, date):
        return value

    if not has_value(value):
        return None

    text = str(value).strip()

    formats = (
        "%Y-%m-%d",
        "%d-%m-%Y",
        "%d/%m/%Y",
        "%d.%m.%Y",
        "%m/%Y",
        "%m-%Y",
        "%b %Y",
        "%B %Y",
    )

    for date_format in formats:
        try:
            parsed = datetime.strptime(text, date_format)
            return parsed.date()
        except ValueError:
            continue

    return None


# ---------------------------------------------------------
# 2. STRUCTURED FINDINGS
# ---------------------------------------------------------

def make_finding(
    rule,
    result,
    field=None,
    value=None,
    explanation="",
    expected=None,
    check_type=None,
):
    return {
        "rule_id": rule.get("rule_id", "UNKNOWN"),
        "version_id": rule.get("version_id"),
        "framework": rule.get("framework"),
        "field_checked": field,
        "extracted_value": value,
        "expected_requirement": (
            expected if expected is not None
            else rule.get("requirement")
        ),
        "check_type": check_type,
        "result": result,
        "explanation": explanation,
        "legal_reference": rule.get("legal_reference"),
        "source_evidence": rule.get("source_evidence"),
        "verification_status": rule.get("verification_status"),
        "confidence": None,
    }


# ---------------------------------------------------------
# 3. APPLICABILITY CONDITIONS
# ---------------------------------------------------------

def check_conditions(conditions, product_data):
    """
    Evaluate machine-readable applicability conditions.

    Supported operators:
    equals, not_equals, in, exists, is_true, is_false.

    Missing information or unsupported operators require review.
    """
    if not conditions:
        return NEEDS_REVIEW

    for condition in conditions:
        if not isinstance(condition, dict):
            return NEEDS_REVIEW

        field = condition.get("field")
        operator = condition.get("operator")
        expected = condition.get("value")

        if not field or not operator:
            return NEEDS_REVIEW

        actual = get_nested_value(product_data, field)

        if operator == "exists":
            matched = has_value(actual)

        elif actual is None:
            return NEEDS_REVIEW

        elif operator == "equals":
            matched = actual == expected

        elif operator == "not_equals":
            matched = actual != expected

        elif operator == "in":
            if not isinstance(expected, list):
                return NEEDS_REVIEW
            matched = actual in expected

        elif operator == "is_true":
            matched = actual is True

        elif operator == "is_false":
            matched = actual is False

        else:
            return NEEDS_REVIEW

        if not matched:
            return NOT_APPLICABLE

    return PASS


# ---------------------------------------------------------
# 4. INDIVIDUAL DETERMINISTIC VALIDATORS
# ---------------------------------------------------------

def validate_presence(value, check):
    """Presence alone is not proof of legal compliance."""
    if not has_value(value):
        return NEEDS_REVIEW, "The field is missing or was not detected."

    return (
        WARNING,
        "The field is present, but its legal correctness has not "
        "been established by a substantive validation check."
    )


def validate_allowed_values(value, check):
    allowed = check.get("allowed_values")

    if not isinstance(allowed, list) or not allowed:
        return NEEDS_REVIEW, "No verified allowed-value list is configured."

    if not has_value(value):
        return NEEDS_REVIEW, "The field is missing or unreadable."

    if value in allowed:
        return PASS, "The value matches the configured allowed values."

    return FAIL, "The value does not match the configured allowed values."


def validate_regex(value, check):
    pattern = check.get("pattern")

    if not pattern:
        return NEEDS_REVIEW, "No validation pattern is configured."

    if not has_value(value):
        return NEEDS_REVIEW, "The field is missing or unreadable."

    try:
        matched = re.fullmatch(pattern, str(value).strip()) is not None
    except re.error:
        return NEEDS_REVIEW, "The configured validation pattern is invalid."

    if matched:
        return PASS, "The value matches the configured pattern."

    return FAIL, "The value does not match the configured pattern."


def validate_numeric_range(value, check):
    number = parse_decimal(value)

    if number is None:
        return NEEDS_REVIEW, "A reliable numeric value could not be read."

    minimum = check.get("minimum")
    maximum = check.get("maximum")

    if minimum is None and maximum is None:
        return NEEDS_REVIEW, "No verified numeric boundary is configured."

    if minimum is not None:
        try:
            if number < Decimal(str(minimum)):
                return FAIL, "The value is below the configured minimum."
        except InvalidOperation:
            return NEEDS_REVIEW, "The configured minimum is invalid."

    if maximum is not None:
        try:
            if number > Decimal(str(maximum)):
                return FAIL, "The value exceeds the configured maximum."
        except InvalidOperation:
            return NEEDS_REVIEW, "The configured maximum is invalid."

    return PASS, "The value is within the configured numeric boundaries."


def validate_date_format(value, check):
    parsed = parse_date(value)

    if parsed is None:
        return NEEDS_REVIEW, (
            "The date is missing, unreadable, or uses an unsupported format."
        )

    return PASS, "The date could be parsed successfully."


def validate_date_order(value, check, product_data):
    other_field = check.get("compare_field")

    if not other_field:
        return NEEDS_REVIEW, "No comparison date field is configured."

    other_value = get_nested_value(product_data, other_field)

    first_date = parse_date(value)
    second_date = parse_date(other_value)

    if first_date is None or second_date is None:
        return NEEDS_REVIEW, "Both dates must be available and readable."

    operator = check.get("operator")

    if operator == "before":
        matched = first_date < second_date
    elif operator == "before_or_equal":
        matched = first_date <= second_date
    elif operator == "after":
        matched = first_date > second_date
    elif operator == "after_or_equal":
        matched = first_date >= second_date
    else:
        return NEEDS_REVIEW, "Unsupported date comparison operator."

    if matched:
        return PASS, "The date relationship satisfies the configured check."

    return FAIL, "The date relationship does not satisfy the configured check."



# ---------------------------------------------------------
# REGULATORY-SPECIFIC VALIDATORS
# ---------------------------------------------------------

def _invalid_result_for_ocr(value, check, message):
    """
    A malformed or missing OCR value is a definite failure only
    when the configured OCR confidence meets the threshold.
    Otherwise, require manual review.
    """
    raw_confidence = check.get("_ocr_confidence")
    raw_threshold = check.get("minimum_confidence", 0.90)

    # Booleans must not be accepted as numeric confidence values.
    if isinstance(raw_confidence, bool) or isinstance(raw_threshold, bool):
        return NEEDS_REVIEW, (
            message + " OCR confidence configuration is invalid; manual review is required."
        )

    try:
        confidence = Decimal(str(raw_confidence).strip())
        threshold = Decimal(str(raw_threshold).strip())
    except (InvalidOperation, TypeError, ValueError, AttributeError):
        return NEEDS_REVIEW, (
            message + " OCR confidence is unavailable; manual review is required."
        )

    if not confidence.is_finite() or not threshold.is_finite():
        return NEEDS_REVIEW, (
            message + " OCR confidence configuration is not finite; manual review is required."
        )

    # Accept OCR confidence as either a fraction (0..1) or percentage (0..100).
    if confidence > 1:
        if confidence > 100:
            return NEEDS_REVIEW, (
                message + " OCR confidence is outside the supported 0–100 range."
            )
        confidence = confidence / Decimal("100")

    # Thresholds are configuration values and must always be fractions.
    if confidence < 0 or confidence > 1 or threshold < 0 or threshold > 1:
        return NEEDS_REVIEW, (
            message + " OCR confidence or minimum-confidence threshold is out of range."
        )

    if confidence < threshold:
        return NEEDS_REVIEW, (
            message + " OCR confidence is insufficient to establish a violation."
        )

    return FAIL, message


def validate_lm_mrp_format(value, check):
    """Check MRP text structure, not the correctness of the declared price."""

    if not has_value(value):
        return _invalid_result_for_ocr(
            value, check, "MRP declaration was not detected."
        )

    text = str(value).strip()

    text = re.sub(r"(?i)^MRP\s*[:\-]?\s*", "", text)
    text = re.sub(
        r"(?i)\s*\(?inclusive\s+of\s+all\s+taxes\)?\.?$",
        "",
        text,
    )

    text = re.sub(r"^(₹|Rs\.?|INR)\s*", "", text, flags=re.IGNORECASE)

    if not re.fullmatch(
        r"(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d{1,2})?",
        text.strip(),
    ):
        return _invalid_result_for_ocr(
            value, check, "MRP does not have a recognizable price format."
        )

    try:
        amount = Decimal(text.replace(",", "").strip())
    except InvalidOperation:
        return NEEDS_REVIEW, "MRP could not be parsed reliably."

    if amount <= 0:
        return _invalid_result_for_ocr(
            value, check, "MRP must be a positive amount."
        )

    return WARNING, (
        "MRP has a recognizable positive price format. "
        "Tax inclusion and legal price correctness still require verification."
    )


def validate_lm_net_quantity_format(value, check):
    """Check that net quantity contains a positive number and unit."""

    if not has_value(value):
        return _invalid_result_for_ocr(
            value, check, "Net quantity was not detected."
        )

    text = str(value).strip()
    text = re.sub(
        r"(?i)^(net\s+quantity|net\s+weight|quantity)\s*[:\-]?\s*",
        "",
        text,
    )

    pattern = (
        r"^\s*(\d+(?:\.\d+)?)\s*"
        r"(kg|g|mg|l|ml|m|cm|mm|number|nos?\.?|"
        r"pcs?\.?|pieces?)\s*$"
    )

    match = re.fullmatch(pattern, text, flags=re.IGNORECASE)

    if not match:
        return _invalid_result_for_ocr(
            value, check, "Net quantity does not have a recognizable number and unit."
        )

    try:
        quantity = Decimal(match.group(1))
    except InvalidOperation:
        return NEEDS_REVIEW, "Net quantity could not be parsed reliably."

    if quantity <= 0:
        return _invalid_result_for_ocr(
            value, check, "Net quantity must be positive."
        )

    return WARNING, (
        "Net quantity has a recognizable positive number and unit. "
        "Unit suitability and quantity accuracy still require verification."
    )


def validate_fssai_license_format(value, check):
    """
    FSSAI licence number format check.
    Fourteen digits is a format check, not proof of an active licence.
    """

    if not has_value(value):
        return _invalid_result_for_ocr(
            value, check, "FSSAI licence number was not detected."
        )

    text = re.sub(r"(?i)^lic(?:ence|ense)?\.?\s*(?:no\.?)?\s*[:\-]?\s*", "", str(value).strip())

    if not re.fullmatch(r"\d{14}", text):
        return _invalid_result_for_ocr(
            value, check, "FSSAI licence number must contain 14 digits."
        )

    return WARNING, (
        "The licence number has the expected 14-digit format. "
        "Its authenticity, holder and current validity have not been verified."
    )


def validate_fssai_nutrition_panel(value, check):
    """
    Check structural completeness of configured nutrition fields.
    The rule configuration supplies the required nutrient keys.
    """

    required = check.get("required_nutrients")

    if not isinstance(required, list) or not required:
        return NEEDS_REVIEW, (
            "No legally reviewed required-nutrient list is configured."
        )

    if not isinstance(value, dict):
        return _invalid_result_for_ocr(
            value, check, "Nutrition information was not detected as structured data."
        )

    missing = [
        nutrient for nutrient in required
        if nutrient not in value or not has_value(value.get(nutrient))
    ]

    if missing:
        return _invalid_result_for_ocr(
            value,
            check,
            "Required nutrition entries are missing: " + ", ".join(missing)
        )

    invalid = []

    for nutrient in required:
        try:
            number = Decimal(str(value[nutrient]))
            if number < 0:
                invalid.append(nutrient)
        except (InvalidOperation, TypeError, ValueError):
            invalid.append(nutrient)

    if invalid:
        return _invalid_result_for_ocr(
            value,
            check,
            "Nutrition entries are not valid non-negative numbers: "
            + ", ".join(invalid)
        )

    return WARNING, (
        "Configured nutrition entries are structurally present and numeric. "
        "Nutrient accuracy, units, exemptions and RDA calculations "
        "have not been verified."
    )



# ---------------------------------------------------------
# 5. VALIDATION DISPATCH
# ---------------------------------------------------------


VALIDATORS = {
    "PRESENT": validate_presence,
    "ALLOWED_VALUES": validate_allowed_values,
    "REGEX": validate_regex,
    "NUMERIC_RANGE": validate_numeric_range,
    "DATE_FORMAT": validate_date_format,

    "LM_MRP_FORMAT": validate_lm_mrp_format,
    "LM_NET_QUANTITY_FORMAT": validate_lm_net_quantity_format,

    "FSSAI_LICENSE_FORMAT": validate_fssai_license_format,
    "FSSAI_NUTRITION_PANEL": validate_fssai_nutrition_panel,
}



def evaluate_check(rule, check, product_data):
    if not isinstance(check, dict):
        return make_finding(
            rule,
            NEEDS_REVIEW,
            field="validation.checks",
            explanation=(
                "The validation check record is malformed. "
                "The configured legal check was not executed."
            ),
        )

    field = check.get("field")
    check_type = check.get("type")

    if not field or not check_type:
        return make_finding(
            rule,
            NEEDS_REVIEW,
            explanation="The validation check is missing its field or type.",
        )

    value = get_nested_value(product_data, field)

    confidence_field = check.get("confidence_field")

    if confidence_field:
        check = dict(check)
        check["_ocr_confidence"] = get_nested_value(
            product_data, confidence_field
        )

    if check_type == "DATE_ORDER":
        result, explanation = validate_date_order(
            value, check, product_data
        )
    else:
        validator = VALIDATORS.get(check_type)

        if validator is None:
            result = NEEDS_REVIEW
            explanation = f"Unsupported validation type: {check_type}."
        else:
            result, explanation = validator(value, check)

    return make_finding(
        rule,
        result,
        field=field,
        value=value,
        explanation=explanation,
        expected=check.get("expected"),
        check_type=check_type,
    )


# ---------------------------------------------------------
# 6. RULE EVALUATION
# ---------------------------------------------------------

def evaluate_required_fields(rule, product_data):
    """
    Legacy compatibility method.

    Presence checks produce warnings, not legal passes.
    """
    validation = rule.get("validation", {})
    required_fields = (
        validation.get("required_fields")
        if isinstance(validation, dict) else None
    )

    if (
        not isinstance(required_fields, list)
        or not required_fields
        or any(not isinstance(field, str) or not field.strip() for field in required_fields)
    ):
        return [
            make_finding(
                rule,
                NEEDS_REVIEW,
                explanation="No required-field definitions are configured.",
            )
        ]

    findings = []

    for field in required_fields:
        findings.append(
            evaluate_check(
                rule,
                {"field": field, "type": "PRESENT"},
                product_data,
            )
        )

    return findings


def evaluate_rule(rule, product_data):
    """Evaluate a rule using its configured deterministic checks."""

    if not isinstance(product_data, dict):
        return [
            make_finding(
                rule,
                NEEDS_REVIEW,
                explanation="Product data must be a structured object.",
            )
        ]

    applicability = rule.get("applicability", {})
    if not isinstance(applicability, dict):
        return [
            make_finding(
                rule,
                NEEDS_REVIEW,
                field="applicability",
                explanation=(
                    "The rule applicability configuration is malformed. "
                    "The validator was not run; manual review is required."
                ),
            )
        ]
    conditions = applicability.get("conditions", [])

    # Catalogue rules that declare a scope status are production-governed
    # rules. They may not proceed on descriptive-only or missing applicability.
    # Older isolated unit fixtures without scope_status retain legacy behaviour.
    if "scope_status" in applicability:
        if applicability.get("scope_status") != "VERIFIED":
            return [
                make_finding(
                    rule,
                    NEEDS_REVIEW,
                    field="applicability",
                    explanation=(
                        "The rule's applicability scope is not verified. "
                        "The validator was not run; manual legal review is required."
                    ),
                )
            ]

        if (
            not isinstance(conditions, list)
            or not conditions
            or any(not isinstance(item, dict) for item in conditions)
        ):
            return [
                make_finding(
                    rule,
                    NEEDS_REVIEW,
                    field="applicability",
                    explanation=(
                        "The rule has no complete machine-readable applicability "
                        "conditions. Descriptive text cannot establish that the "
                        "requirement applies; the validator was not run."
                    ),
                )
            ]

    if conditions:
        machine_conditions = [
            item for item in conditions if isinstance(item, dict)
        ]

        if len(machine_conditions) != len(conditions):
            return [
                make_finding(
                    rule,
                    NEEDS_REVIEW,
                    explanation=(
                        "Applicability contains descriptive or unsupported "
                        "conditions that need machine-readable definitions."
                    ),
                )
            ]

        condition_result = check_conditions(
            machine_conditions, product_data
        )

        if condition_result == NOT_APPLICABLE:
            return [
                make_finding(
                    rule,
                    NOT_APPLICABLE,
                    explanation="The configured applicability conditions are not met.",
                )
            ]

        if condition_result == NEEDS_REVIEW:
            return [
                make_finding(
                    rule,
                    NEEDS_REVIEW,
                    explanation="The rule's applicability cannot be established.",
                )
            ]

    validation = rule.get("validation", {})
    if not isinstance(validation, dict):
        return [
            make_finding(
                rule,
                NEEDS_REVIEW,
                explanation="The rule validation configuration is malformed.",
            )
        ]
    method = validation.get("method")

    if method == "REQUIRED_FIELDS":
        return evaluate_required_fields(rule, product_data)

    checks = validation.get("checks", [])

    if method == "CHECKS":
        if not isinstance(checks, list) or not checks:
            return [
                make_finding(
                    rule,
                    NEEDS_REVIEW,
                    field="validation.checks",
                    explanation=(
                        "The rule has no valid non-empty list of validation "
                        "checks. No legal conclusion can be made."
                    ),
                )
            ]
        return [
            evaluate_check(rule, check, product_data)
            for check in checks
        ]

    return [
        make_finding(
            rule,
            NEEDS_REVIEW,
            explanation=(
                f"No supported substantive validation is configured "
                f"for method: {method}."
            ),
        )
    ]


# ---------------------------------------------------------
# 7. OVERALL COMPLIANCE STATUS
# ---------------------------------------------------------

def aggregate_findings(findings):
    if not findings:
        return NEEDS_REVIEW

    results = [item.get("result") for item in findings]

    if FAIL in results:
        return "non_compliant"

    if NEEDS_REVIEW in results:
        return NEEDS_REVIEW

    applicable = [
        result for result in results
        if result != NOT_APPLICABLE
    ]

    if not applicable:
        return NEEDS_REVIEW

    # The project API contract has exactly three overall states:
    # compliant, non_compliant, and needs_review. A WARNING finding is not
    # a confirmed pass; it means the configured structural check could not
    # establish full legal correctness. Preserve WARNING at finding level,
    # but aggregate it to needs_review at report level.
    if WARNING in applicable:
        return NEEDS_REVIEW

    if all(result == PASS for result in applicable):
        return "compliant"

    return NEEDS_REVIEW

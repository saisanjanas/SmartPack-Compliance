
# SMARTPACK COMPLIANCE — REGULATORY FRAMEWORK MATRIX

Last reviewed: 10 December 2026
Jurisdiction: India
Status: Research and implementation planning
Authority: Human legal review required before production activation

## 1. Legal Metrology

Primary legislation:
Legal Metrology Act, 2009

Applicable subordinate legislation:
Legal Metrology (Packaged Commodities) Rules, 2011
Including applicable amendments and notifications.

Official authority:
Department of Consumer Affairs
https://consumeraffairs.gov.in/pages/legal-metrology-act/

Research and implementation areas:

- Applicability and package classification
- Manufacturer, packer and importer declarations
- Generic commodity identification
- Net quantity and units of measurement
- Maximum Retail Price
- Consumer complaint information
- Date declarations where applicable
- Package-specific exemptions
- E-commerce declarations
- Standard quantity and category-specific requirements

Every requirement must record:
- Exact rule and sub-rule
- Applicable package and commodity type
- Exemptions and exceptions
- Original Gazette notification
- Amendment history
- Effective dates
- Verification status
- Automation support status

## 2. FSSAI Labelling and Display

Primary legislation:
Food Safety and Standards Act, 2006

Applicable regulation:
Food Safety and Standards (Labelling and Display) Regulations, 2020

Official authority:
Food Safety and Standards Authority of India
https://fssai.gov.in/food-law/regulations

Official amendment register:
https://fssai.gov.in/food-law/regulations/amendments/labelling-display

Research and implementation areas:

- Name and true nature of food
- Ingredients and ingredient ordering
- Nutrition information
- Allergen declarations
- Vegetarian and non-vegetarian declarations
- Food additives and specific declarations
- FSSAI logo and licence number
- Manufacturer, brand owner and importer details
- Batch, lot and code identification
- Date marking and storage instructions
- Country of origin
- Claims, warnings and special declarations
- Category-specific food requirements
- Exemptions and special packaging situations
- E-commerce information

Every requirement must record:
- Exact regulation and clause
- Applicable food category
- Package and sale conditions
- Exemptions and provisos
- Original Gazette notification
- Amendment history
- Effective dates and transition periods
- Verification status
- Automation support status

## 3. Effective-date controls

Never assume that a published amendment is already effective.

Each rule version must have:
- effective_from
- effective_until
- publication_date
- notification_number
- legal_status
- transition_period, if applicable

Rules must be evaluated against the legally relevant date.

Future-effective provisions must remain scheduled until their effective date.

Superseded provisions must not remain active after their replacement takes effect.

## 4. Automation safety

The compliance engine must distinguish:

- PASS: a verified, applicable legal criterion was tested and passed.
- FAIL: a verified, applicable legal criterion was tested and failed.
- WARNING: information is present but requires further examination.
- NEEDS_REVIEW: evidence, applicability or OCR confidence is insufficient.
- NOT_APPLICABLE: verified conditions establish that the rule does not apply.

Missing OCR data must never automatically become a legal violation.

Descriptive legal conditions must never be interpreted as machine-readable
conditions without explicit review.

Gemini may explain findings but may not determine or change their results.

## 5. Current implementation status

Legal Metrology:
Research collected; comprehensive rule verification pending.

FSSAI:
Research collected; comprehensive rule verification pending.

Automated legal rules:
Only rules with verified legal wording, applicability, effective dates,
evidence and supported validation logic may be enabled.

Production activation:
Blocked until the relevant verification and implementation requirements pass.


import unittest
from unittest.mock import patch

from app.services import compliance_engine as ce


def make_lm_rule():
    return {
        "rule_id": "LM_PCR_6_10A",
        "version_id": "LM_PCR_6_10A_TEST_V1",
        "framework": "LEGAL_METROLOGY",
        "requirement": (
            "Country-of-origin filter for applicable "
            "e-commerce listings."
        ),
        "legal_reference": {
            "sub_clause": "Rule 6(10A)"
        },
        "applicability": {
            "conditions": [
                "E-commerce listing of an imported product"
            ]
        },
        "source_evidence": {
            "official_source": "https://example.com/test.pdf"
        },
    }


def make_imported_listing():
    return {
        "is_ecommerce_listing": True,
        "is_imported": True,
        "country_of_origin": "Thailand",
        "country_of_origin_filter_searchable": True,
        "country_of_origin_filter_sortable": True,
    }


class TestComplianceEngineIntegration(unittest.TestCase):

    @patch.object(ce, "get_verified_rules")
    def test_valid_imported_listing_passes(self, mock_rules):
        mock_rules.return_value = [make_lm_rule()]

        result = ce.check_compliance(make_imported_listing())

        self.assertEqual(result["compliance_status"], "compliant")
        self.assertEqual(result["total_rules_checked"], 1)
        self.assertEqual(result["total_findings"], 1)
        self.assertEqual(result["results"][0]["result"], "pass")
        self.assertEqual(
            result["results"][0]["rule_id"],
            "LM_PCR_6_10A"
        )
        self.assertEqual(
            result["results"][0]["framework"],
            "LEGAL_METROLOGY"
        )

    @patch.object(ce, "get_verified_rules")
    def test_non_searchable_filter_fails(self, mock_rules):
        mock_rules.return_value = [make_lm_rule()]

        product = make_imported_listing()
        product["country_of_origin_filter_searchable"] = False

        result = ce.check_compliance(product)

        self.assertEqual(
            result["compliance_status"],
            "non_compliant"
        )
        self.assertEqual(result["results"][0]["result"], "fail")
        self.assertIn(
            "searchable",
            result["results"][0]["failed_checks"]
        )

    @patch.object(ce, "get_verified_rules")
    def test_missing_listing_metadata_requires_review(self, mock_rules):
        mock_rules.return_value = [make_lm_rule()]

        product = {
            "is_ecommerce_listing": True,
            "is_imported": True,
        }

        result = ce.check_compliance(product)

        self.assertEqual(
            result["compliance_status"],
            "needs_review"
        )
        self.assertEqual(
            result["results"][0]["result"],
            "needs_review"
        )

    @patch.object(ce, "get_verified_rules")
    def test_non_imported_product_is_not_applicable(self, mock_rules):
        mock_rules.return_value = [make_lm_rule()]

        product = {
            "is_ecommerce_listing": True,
            "is_imported": False,
        }

        result = ce.check_compliance(product)

        self.assertEqual(
            result["results"][0]["result"],
            "not_applicable"
        )
        self.assertEqual(
            result["compliance_status"],
            "needs_review"
        )

    @patch.object(ce, "get_verified_rules")
    def test_explicit_non_listing_disproves_scope_even_if_import_status_missing(self, mock_rules):
        mock_rules.return_value = [make_lm_rule()]
        result = ce.check_compliance({"is_ecommerce_listing": False})
        self.assertEqual(result["results"][0]["result"], "not_applicable")
        self.assertEqual(result["compliance_status"], "needs_review")

    @patch.object(ce, "get_verified_rules")
    def test_unknown_listing_applicability_requires_review(
        self,
        mock_rules
    ):
        mock_rules.return_value = [make_lm_rule()]

        product = {
            "is_imported": True,
        }

        result = ce.check_compliance(product)

        self.assertEqual(
            result["compliance_status"],
            "needs_review"
        )
        self.assertEqual(
            result["results"][0]["result"],
            "needs_review"
        )


if __name__ == "__main__":
    unittest.main()

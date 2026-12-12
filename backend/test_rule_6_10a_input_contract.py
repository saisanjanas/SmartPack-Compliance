import unittest
from unittest.mock import patch

from app.services import compliance_engine as ce


def make_rule():
    return {
        "rule_id": "LM_PCR_6_10A",
        "version_id": "LM_PCR_6_10A_TEST",
        "framework": "LEGAL_METROLOGY",
        "requirement": "Test country-of-origin filter requirement.",
        "legal_reference": {"sub_clause": "Rule 6(10A)"},
        "applicability": {"conditions": ["E-commerce listing of imported product"]},
        "source_evidence": {"official_source": "https://example.com/test.pdf"},
    }


def valid_listing():
    return {
        "is_ecommerce_listing": True,
        "is_imported": True,
        "country_of_origin": "Thailand",
        "country_of_origin_filter_searchable": True,
        "country_of_origin_filter_sortable": True,
    }


class TestRule610AInputContract(unittest.TestCase):

    def test_valid_boolean_contract_passes(self):
        finding = ce.evaluate_country_of_origin_filter(make_rule(), valid_listing())
        self.assertEqual(finding["result"], "pass")

    def test_explicit_non_imported_is_not_applicable(self):
        product = valid_listing()
        product["is_imported"] = False
        finding = ce.evaluate_country_of_origin_filter(make_rule(), product)
        self.assertEqual(finding["result"], "not_applicable")

    def test_explicit_non_listing_is_not_applicable(self):
        product = valid_listing()
        product["is_ecommerce_listing"] = False
        finding = ce.evaluate_country_of_origin_filter(make_rule(), product)
        self.assertEqual(finding["result"], "not_applicable")

    def test_string_false_imported_requires_review(self):
        product = valid_listing()
        product["is_imported"] = "false"
        finding = ce.evaluate_country_of_origin_filter(make_rule(), product)
        self.assertEqual(finding["result"], "needs_review")

    def test_numeric_applicability_requires_review(self):
        product = valid_listing()
        product["is_ecommerce_listing"] = 1
        finding = ce.evaluate_country_of_origin_filter(make_rule(), product)
        self.assertEqual(finding["result"], "needs_review")

    def test_missing_applicability_requires_review(self):
        product = valid_listing()
        del product["is_imported"]
        finding = ce.evaluate_country_of_origin_filter(make_rule(), product)
        self.assertEqual(finding["result"], "needs_review")

    def test_string_false_searchability_requires_review(self):
        product = valid_listing()
        product["country_of_origin_filter_searchable"] = "false"
        finding = ce.evaluate_country_of_origin_filter(make_rule(), product)
        self.assertEqual(finding["result"], "needs_review")

    def test_false_searchability_fails(self):
        product = valid_listing()
        product["country_of_origin_filter_searchable"] = False
        finding = ce.evaluate_country_of_origin_filter(make_rule(), product)
        self.assertEqual(finding["result"], "fail")
        self.assertEqual(finding["failed_checks"], ["searchable"])

    def test_false_sortability_fails(self):
        product = valid_listing()
        product["country_of_origin_filter_sortable"] = False
        finding = ce.evaluate_country_of_origin_filter(make_rule(), product)
        self.assertEqual(finding["result"], "fail")
        self.assertEqual(finding["failed_checks"], ["sortable"])

    def test_missing_capability_requires_review(self):
        product = valid_listing()
        del product["country_of_origin_filter_sortable"]
        finding = ce.evaluate_country_of_origin_filter(make_rule(), product)
        self.assertEqual(finding["result"], "needs_review")

    def test_blank_country_origin_requires_review(self):
        product = valid_listing()
        product["country_of_origin"] = "   "
        finding = ce.evaluate_country_of_origin_filter(make_rule(), product)
        self.assertEqual(finding["result"], "needs_review")

    def test_non_text_country_origin_requires_review(self):
        product = valid_listing()
        product["country_of_origin"] = {"name": "Thailand"}
        finding = ce.evaluate_country_of_origin_filter(make_rule(), product)
        self.assertEqual(finding["result"], "needs_review")

    @patch.object(ce, "get_verified_rules")
    def test_pipeline_preserves_review_for_malformed_boolean(self, mock_rules):
        mock_rules.return_value = [make_rule()]
        product = valid_listing()
        product["country_of_origin_filter_sortable"] = "yes"
        report = ce.check_compliance(product)
        self.assertEqual(report["compliance_status"], "needs_review")
        self.assertEqual(report["results"][0]["result"], "needs_review")


if __name__ == "__main__":
    unittest.main()

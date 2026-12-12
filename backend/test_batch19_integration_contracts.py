import unittest
from app.services.member3_integration_contracts import (
    normalize_ocr_payload, derive_overall_status,
    serialize_inspection_result, serialize_frontend_response,
)

class IntegrationContractTests(unittest.TestCase):
    def test_normalizes_extracted_data_envelope(self):
        got = normalize_ocr_payload({"inspection_id":"i1", "extracted_data":{"mrp":"₹20", "expiry_date":"2027-01-01"}})
        self.assertEqual(got["mrp"], "₹20")
        self.assertEqual(got["source_metadata"]["inspection_id"], "i1")

    def test_normalizes_data_envelope(self):
        self.assertEqual(normalize_ocr_payload({"data":{"product_name":"Rice"}})["product_name"], "Rice")

    def test_direct_payload_supported(self):
        self.assertEqual(normalize_ocr_payload({"mrp":10})["mrp"], 10)

    def test_unknown_ocr_fields_not_promoted(self):
        got = normalize_ocr_payload({"data":{"new_field":"x"}})
        self.assertNotIn("new_field", got)
        self.assertEqual(got["source_metadata"]["unknown_fields"], ["new_field"])

    def test_non_mapping_ocr_rejected(self):
        with self.assertRaises(TypeError): normalize_ocr_payload([])

    def test_empty_findings_needs_review(self): self.assertEqual(derive_overall_status([]), "needs_review")
    def test_fail_means_non_compliant(self): self.assertEqual(derive_overall_status([{"result":"fail"}]), "non_compliant")
    def test_review_overrides_fail(self): self.assertEqual(derive_overall_status([{"result":"fail"},{"result":"needs_review"}]), "needs_review")
    def test_warning_needs_review(self): self.assertEqual(derive_overall_status([{"result":"warning"}]), "needs_review")
    def test_all_pass_compliant(self): self.assertEqual(derive_overall_status([{"result":"pass"}]), "compliant")
    def test_unknown_status_needs_review(self): self.assertEqual(derive_overall_status([{"result":"maybe"}]), "needs_review")

    def test_inspection_id_required(self):
        with self.assertRaises(ValueError): serialize_inspection_result(inspection_id="", findings=[])

    def test_serializes_logical_db_fields(self):
        out = serialize_inspection_result(inspection_id="i2", product_id="p2", findings=[{"rule_id":"R1","field":"mrp","value":"10","expected":"10","result":"pass","confidence":0.9}])
        row = out["findings"][0]
        self.assertEqual(row["legal_rule_id"], "R1")
        self.assertEqual(row["extracted_value"], "10")
        self.assertEqual(row["result"], "pass")

    def test_invalid_finding_status_degrades_to_review(self):
        out = serialize_inspection_result(inspection_id="i", findings=[{"result":"approved"}])
        self.assertEqual(out["status"], "needs_review")
        self.assertEqual(out["findings"][0]["result"], "needs_review")

    def test_invalid_confidence_removed(self):
        out = serialize_inspection_result(inspection_id="i", findings=[{"result":"pass","confidence":4}])
        self.assertIsNone(out["findings"][0]["confidence"])

    def test_prepared_not_persisted_marker(self):
        self.assertEqual(serialize_inspection_result(inspection_id="i", findings=[])["integration_state"], "prepared_not_persisted")

    def test_frontend_response_keeps_status(self):
        out = serialize_frontend_response({"inspection_id":"i","status":"non_compliant","findings":[]})
        self.assertEqual(out["status"], "non_compliant")

    def test_frontend_unknown_overall_status_review(self):
        self.assertEqual(serialize_frontend_response({"status":"ok"})["status"], "needs_review")

    def test_frontend_unknown_finding_status_review(self):
        out = serialize_frontend_response({"status":"compliant","findings":[{"result":"ok"}]})
        self.assertEqual(out["findings"][0]["status"], "needs_review")

    def test_frontend_ignores_non_mapping_findings(self):
        out = serialize_frontend_response({"findings":[None, "bad", {"result":"pass"}]})
        self.assertEqual(len(out["findings"]), 1)

    def test_frontend_does_not_expose_internal_integration_state(self):
        out = serialize_frontend_response({"integration_state":"prepared_not_persisted", "findings":[]})
        self.assertNotIn("integration_state", out)

    def test_input_findings_not_mutated(self):
        source = [{"result":"pass","evidence":{"page":2}}]
        serialize_inspection_result(inspection_id="i", findings=source)
        self.assertEqual(source[0]["evidence"], {"page":2})

    def test_nested_ocr_data_is_copied(self):
        source = {"data":{"ingredients":["rice"]}}
        got = normalize_ocr_payload(source)
        got["ingredients"].append("salt")
        self.assertEqual(source["data"]["ingredients"], ["rice"])

    def test_limits_text_length(self):
        out = serialize_inspection_result(inspection_id="i", findings=[{"explanation":"x"*5000}])
        self.assertEqual(len(out["findings"][0]["explanation"]), 4000)

    def test_finding_without_rule_id_is_preserved_as_reviewable(self):
        out = serialize_inspection_result(inspection_id="i", findings=[{"field":"mrp","result":"pass"}])
        self.assertIsNone(out["findings"][0]["legal_rule_id"])

if __name__ == "__main__": unittest.main()

import copy
import json
import tempfile
import unittest
from pathlib import Path
from app.services.regulatory_knowledge_governance import (
    audit_regulatory_knowledge, build_local_source_manifest,
    is_official_https_url, strict_iso_date,
)


class KnowledgeGovernanceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "sources").mkdir()
        (self.root / "sources" / "law.pdf").write_bytes(b"test legal source bytes")
        self.catalogue = {
            "catalogue_version": "test",
            "rules": [{"rule_id": "R1", "version_id": "R1_V1",
                       "source_evidence": {"official_source": "https://fssai.gov.in/law.pdf", "page": 1},
                       "effective_period": {"effective_from": "2020-01-01", "effective_until": None, "legal_status": "IN_FORCE"},
                       "verification_status": "PENDING_LEGAL_REVIEW", "automation_status": "DISABLED"}],
            "evidence_records": [{"evidence_id": "E1", "rule_id": "R1",
                                  "source_evidence": {"document": "law.pdf", "page": 1, "excerpt": "Relevant provision text"}}],
            "amendments": [{"amendment_id": "A1", "notification_number": "G.S.R. 1(E)",
                            "notification_date": "2024-01-01", "effective_date": "2024-02-01",
                            "official_source": "https://consumeraffairs.gov.in/a.pdf", "source_page": 1,
                            "affected_rule": "R1"}],
        }

    def tearDown(self): self.tmp.cleanup()

    def test_complete_provenance_passes_structural_audit_without_legal_approval(self):
        result = audit_regulatory_knowledge(self.catalogue, self.root, as_of="2026-12-12")
        self.assertEqual(result["summary"]["error_count"], 0)
        self.assertIn("RULE_REVIEW_NOT_VERIFIED", [x["code"] for x in result["findings"]])
        self.assertIn("RULE_AUTOMATION_BLOCKED", [x["code"] for x in result["findings"]])

    def test_audit_does_not_mutate_catalogue(self):
        before = copy.deepcopy(self.catalogue)
        audit_regulatory_knowledge(self.catalogue, self.root)
        self.assertEqual(self.catalogue, before)

    def test_missing_local_source_is_error(self):
        self.catalogue["evidence_records"][0]["source_evidence"]["document"] = "missing.pdf"
        result = audit_regulatory_knowledge(self.catalogue, self.root)
        self.assertIn("EVIDENCE_LOCAL_SOURCE_MISSING", [x["code"] for x in result["findings"]])

    def test_path_traversal_is_rejected(self):
        self.catalogue["evidence_records"][0]["source_evidence"]["document"] = "../secret.pdf"
        result = audit_regulatory_knowledge(self.catalogue, self.root)
        self.assertIn("EVIDENCE_LOCAL_SOURCE_MISSING", [x["code"] for x in result["findings"]])

    def test_invalid_page_and_excerpt_are_reported(self):
        src = self.catalogue["evidence_records"][0]["source_evidence"]
        src["page"] = 0; src["excerpt"] = " "
        result = audit_regulatory_knowledge(self.catalogue, self.root)
        codes = [x["code"] for x in result["findings"]]
        self.assertIn("EVIDENCE_PAGE_INVALID", codes)
        self.assertIn("EVIDENCE_EXCERPT_MISSING", codes)

    def test_duplicate_evidence_id_is_reported(self):
        self.catalogue["evidence_records"].append(copy.deepcopy(self.catalogue["evidence_records"][0]))
        result = audit_regulatory_knowledge(self.catalogue, self.root)
        self.assertIn("DUPLICATE_EVIDENCE_ID", [x["code"] for x in result["findings"]])

    def test_unapproved_or_http_source_is_rejected(self):
        self.assertFalse(is_official_https_url("http://fssai.gov.in/x"))
        self.assertFalse(is_official_https_url("https://fssai.gov.in.example.com/x"))
        self.assertFalse(is_official_https_url("https://user@fssai.gov.in/x"))

    def test_official_https_host_is_accepted(self):
        self.assertTrue(is_official_https_url("https://fssai.gov.in/x"))

    def test_strict_iso_date_rejects_noncanonical(self):
        self.assertIsNone(strict_iso_date("2026-2-01"))
        self.assertIsNone(strict_iso_date("01/02/2026"))
        self.assertEqual(strict_iso_date("2026-02-01").isoformat(), "2026-02-01")

    def test_manifest_hashes_files_deterministically(self):
        a = build_local_source_manifest(self.root)
        b = build_local_source_manifest(self.root)
        self.assertEqual(a, b)
        self.assertEqual(len(a["files"]), 1)
        self.assertEqual(len(a["files"][0]["sha256"]), 64)

    def test_missing_official_rule_source_is_not_silently_replaced(self):
        self.catalogue["rules"][0]["source_evidence"].pop("official_source")
        result = audit_regulatory_knowledge(self.catalogue, self.root)
        self.assertIn("RULE_OFFICIAL_SOURCE_INVALID", [x["code"] for x in result["findings"]])

    def test_invalid_catalogue_fails_closed(self):
        self.assertEqual(audit_regulatory_knowledge(None, self.root)["audit_status"], "INVALID_CATALOGUE")


if __name__ == "__main__": unittest.main()

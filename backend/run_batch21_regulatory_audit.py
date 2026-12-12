"""Run Batch 21 source-evidence and rule-lifecycle audits (read-only)."""
from __future__ import annotations
import json
from pathlib import Path
from app.services.regulatory_knowledge_governance import build_regulatory_knowledge_audit, build_local_source_manifest
from app.services.regulatory_lifecycle_governance import audit_rule_lifecycle, build_fssai_amendment_register_audit
from app.services.regulatory_rule_manager import load_catalogue


def main():
    project_root = Path(__file__).resolve().parents[1]
    knowledge_root = project_root / "Regulatory_Knowledge"
    catalogue = load_catalogue()
    report = {
        "report_version": 1,
        "as_of": __import__("datetime").date.today().isoformat(),
        "knowledge_evidence_audit": build_regulatory_knowledge_audit(),
        "rule_lifecycle_audit": audit_rule_lifecycle(catalogue),
        "fssai_amendment_register_audit": build_fssai_amendment_register_audit(),
        "local_source_manifest": build_local_source_manifest(knowledge_root),
    }
    output = project_root / "Member3_Docs" / "Batch21_Runtime_Audit_Report.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("BATCH 21 REGULATORY GOVERNANCE AUDIT")
    print("====================================")
    for key in ("knowledge_evidence_audit", "rule_lifecycle_audit", "fssai_amendment_register_audit"):
        item = report[key]
        print(f"{key}: {item.get('audit_status', item.get('status'))}")
        print(f"summary: {item.get('summary')}")
    print(f"local source files hashed: {len(report['local_source_manifest']['files'])}")
    print(f"report: {output}")
    print("NOTE: audit output is not legal approval and never enables automation.")


if __name__ == "__main__":
    main()

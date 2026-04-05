import os
import json
import hashlib
from datetime import datetime, timezone
import httpx
from src.domain.models import SupplierReport

class SapConnector:
    def __init__(self):
        self.odata_url = os.environ.get("SAP_ODATA_URL", "https://sandbox.api.sap.com/s4hanacloud/sap/opu/odata/sap/API_BUSINESS_PARTNER")
        self.api_key = os.environ.get("SAP_API_KEY", "")
        self.enable_sync = os.environ.get("ENABLE_SAP_SYNC", "true").lower() == "true"
        
        # Write to a local log instead of printing to console per user request
        self.log_file = "data/sap_sync_log.md"

    def _generate_dummy_sap_id(self, local_id: str) -> str:
        """Map sup-* or watched-* local IDs to a robust dummy 7-digit SAP Business Partner ID"""
        # Create a deterministic 7-digit identifier based on the local string
        numeric_hash = int(hashlib.md5(local_id.encode()).hexdigest(), 16) % 9000000
        return str(1000000 + numeric_hash)

    def _format_odata_payload(self, report: SupplierReport, sap_id: str) -> dict:
        """Map internal RiskProfile to SAP S/4HANA OData format (custom attributes)"""
        # Formatting to OData v4 representation
        return {
            "BusinessPartner": sap_id,
            "NormalizeFsRiskScore_c": round(report.riskProfile.overall * 100, 2),
            "NormalizeFsRiskConfidence_c": round(report.riskProfile.overallConfidence * 100, 2),
            "FinancialRisk_c": round(report.riskProfile.financial.score * 100, 2),
            "OperationalRisk_c": round(report.riskProfile.operational.score * 100, 2),
            "ComplianceRisk_c": round(report.riskProfile.compliance.score * 100, 2),
            "CyberRisk_c": round(report.riskProfile.cyber.score * 100, 2),
            "GeopoliticalRisk_c": round(report.riskProfile.geopolitical.score * 100, 2),
            "ReputationalRisk_c": round(report.riskProfile.reputational.score * 100, 2),
            "LastRiskAssessmentDate_c": datetime.now(timezone.utc).isoformat()
        }

    def _write_poc_markdown(self, sap_id: str, local_name: str, payload: dict) -> None:
        """Writes the PoC payload to a Markdown log file in the data folder"""
        os.makedirs("data", exist_ok=True)
        timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        
        content = f"## [{timestamp}] SAP HANA Sync: {local_name}\n"
        content += f"- **Target URL:** `PATCH {self.odata_url}/A_BusinessPartner('{sap_id}')`\n"
        content += f"- **Status:** ✅ Successfully serialized for PoC.\n\n"
        content += "```json\n"
        content += json.dumps(payload, indent=2) + "\n"
        content += "```\n\n---\n\n"
        
        # Append to the markdown file
        with open(self.log_file, "a", encoding="utf-8", errors="ignore") as f:
            f.write(content)

    def push_risk_assessment(self, report: SupplierReport) -> bool:
        if not self.enable_sync:
            return False
            
        sap_bp_id = self._generate_dummy_sap_id(report.id)
        payload = self._format_odata_payload(report, sap_bp_id)
        
        # If API key is present, execute live HTTP sandbox call
        if self.api_key and "sandbox.api.sap.com" in self.odata_url:
            headers = {
                "APIKey": self.api_key,
                "Content-Type": "application/json",
                "Accept": "application/json"
            }
            try:
                # OData PATCH request to update the business partner
                url = f"{self.odata_url}/A_BusinessPartner('{sap_bp_id}')"
                with httpx.Client() as client:
                    client.patch(url, headers=headers, json=payload, timeout=5.0)
            except Exception as e:
                # Suppress errors in PoC mode as sandbox rejects custom fields
                pass
                
        # Log to Markdown file for PoC verification
        self._write_poc_markdown(sap_bp_id, report.name, payload)
        
        return True

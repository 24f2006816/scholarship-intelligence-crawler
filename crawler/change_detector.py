"""
Change Detection Subsystem: Detects, categorizes, and audits changes across crawler runs.
Retains full historical traces: old value, new value, date detected, source, evidence.
"""
from typing import List, Tuple, Dict, Any, Optional
from datetime import datetime
from database.models import Scholarship, ChangeRecord


MONITORED_FIELDS = [
    ("deadline", "Deadline / Closing Date"),
    ("amount_benefit", "Scholarship Amount / Benefit"),
    ("eligibility_criteria", "Eligibility Criteria"),
    ("academic_requirements", "Academic Requirements"),
    ("income_criteria", "Income Criteria"),
    ("status", "Status"),
    ("application_url", "Application URL"),
    ("official_source_url", "Official Source URL"),
    ("documents_required", "Documents Required"),
    ("selection_process", "Selection Process"),
]


class ChangeDetector:
    def __init__(self):
        pass

    def compare_and_diff(self, 
                         old_sch: Scholarship, 
                         new_sch: Scholarship) -> List[ChangeRecord]:
        """
        Compares two scholarship snapshots and returns a list of ChangeRecord objects.
        """
        changes: List[ChangeRecord] = []
        now_iso = datetime.utcnow().isoformat()

        for field_key, field_label in MONITORED_FIELDS:
            old_val = getattr(old_sch, field_key, "")
            new_val = getattr(new_sch, field_key, "")

            old_clean = (old_val or "").strip()
            new_clean = (new_val or "").strip()

            if old_clean and new_clean and old_clean != new_clean and new_clean != "Not specified":
                evidence_snippet = new_sch.evidence.get(
                    field_key, 
                    f"Updated value detected in latest primary crawl from {new_sch.official_source_url}"
                )
                
                change = ChangeRecord(
                    id=None,
                    scholarship_id=new_sch.id,
                    scholarship_name=new_sch.name,
                    field_name=field_label,
                    old_value=old_clean,
                    new_value=new_clean,
                    detected_at=now_iso,
                    source_url=new_sch.official_source_url,
                    evidence=evidence_snippet
                )
                changes.append(change)

        return changes

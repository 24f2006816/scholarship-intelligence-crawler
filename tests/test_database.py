"""
Unit tests for database manager, models, queries, and audit logging.
"""
import unittest
import os
import tempfile
import json
from database.models import Scholarship, ChangeRecord, CrawlRun
from database.db_manager import DatabaseManager


class TestDatabaseManager(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.temp_dir, "test_scholarships.db")
        self.db = DatabaseManager(self.db_path)

    def test_upsert_and_retrieve_scholarship(self):
        sch = Scholarship(
            id="test-sch-1",
            name="National Merit Scholarship Test",
            provider="Ministry of Education",
            source_type="Government Central",
            official_source_url="https://scholarships.gov.in",
            application_url="https://scholarships.gov.in/apply",
            amount_benefit="₹20,000 per annum",
            eligibility_criteria="Class 12 pass with 75% marks",
            deadline="2026-11-30",
            status="ACTIVE",
            confidence_score=98.0,
            confidence_reasons={"domain_authority": "Pass", "total_score": 98.0},
            evidence={"amount_benefit": "Rs. 20,000/- per annum."}
        )

        is_new, changes = self.db.upsert_scholarship(sch, detect_changes=True)
        self.assertTrue(is_new)
        self.assertEqual(len(changes), 0)

        retrieved = self.db.get_scholarship_by_id("test-sch-1")
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.name, "National Merit Scholarship Test")
        self.assertEqual(retrieved.confidence_score, 98.0)
        self.assertEqual(retrieved.evidence["amount_benefit"], "Rs. 20,000/- per annum.")

    def test_change_detection_logging(self):
        sch = Scholarship(
            id="test-sch-2",
            name="State Merit Scholarship",
            provider="Dept of Higher Education",
            source_type="Government State",
            official_source_url="https://mahadbt.maharashtra.gov.in",
            amount_benefit="₹10,000 per annum",
            deadline="2026-09-30",
            status="ACTIVE",
            confidence_score=97.0
        )
        self.db.upsert_scholarship(sch, detect_changes=True)

        # Update with modified deadline and amount
        sch.deadline = "2026-10-31"
        sch.amount_benefit = "₹15,000 per annum"
        is_new, changes = self.db.upsert_scholarship(sch, detect_changes=True)

        self.assertFalse(is_new)
        self.assertEqual(len(changes), 2)

        history = self.db.get_change_history(scholarship_id="test-sch-2")
        self.assertEqual(len(history), 2)
        field_names = [c.field_name for c in history]
        self.assertIn("Deadline", field_names)
        self.assertIn("Scholarship Amount / Benefit", field_names)

    def test_metrics_calculation(self):
        sch1 = Scholarship(
            id="sch-1", name="S1", provider="P1", source_type="Government Central",
            official_source_url="https://gov.in", status="ACTIVE", confidence_score=96.0
        )
        sch2 = Scholarship(
            id="sch-2", name="S2", provider="P2", source_type="Corporate CSR",
            official_source_url="https://csr.org", status="EXPIRED", confidence_score=90.0
        )
        self.db.upsert_scholarship(sch1)
        self.db.upsert_scholarship(sch2)

        metrics = self.db.get_metrics()
        self.assertEqual(metrics["total_discovered"], 2)
        self.assertEqual(metrics["verified_95_plus"], 1)
        self.assertEqual(metrics["active"], 1)
        self.assertEqual(metrics["expired"], 1)
        self.assertEqual(metrics["source_types_count"], 2)


if __name__ == "__main__":
    unittest.main()

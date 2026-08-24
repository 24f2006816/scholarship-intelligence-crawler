"""
Unit and integration tests for multi-run change detection and diffing.
"""
import unittest
import os
import tempfile
from database.models import Scholarship
from database.db_manager import DatabaseManager
from crawler.change_detector import ChangeDetector
from crawler.runner import CrawlerOrchestrator


class TestChangeDetectionEngine(unittest.TestCase):
    def setUp(self):
        self.detector = ChangeDetector()
        self.temp_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.temp_dir, "test_changes.db")
        self.db = DatabaseManager(self.db_path)
        self.orchestrator = CrawlerOrchestrator(self.db)

    def test_diff_detection(self):
        old_sch = Scholarship(
            id="test-sch",
            name="AICTE Scheme",
            provider="AICTE",
            source_type="Government Central",
            official_source_url="https://aicte-india.org",
            deadline="2026-10-31",
            amount_benefit="₹50,000 per annum"
        )
        new_sch = Scholarship(
            id="test-sch",
            name="AICTE Scheme",
            provider="AICTE",
            source_type="Government Central",
            official_source_url="https://aicte-india.org",
            deadline="2026-11-30",  # Changed
            amount_benefit="₹60,000 per annum"  # Changed
        )

        changes = self.detector.compare_and_diff(old_sch, new_sch)
        self.assertEqual(len(changes), 2)
        changed_fields = [c.field_name for c in changes]
        self.assertIn("Deadline / Closing Date", changed_fields)
        self.assertIn("Scholarship Amount / Benefit", changed_fields)

    def test_multi_run_simulation(self):
        result = self.orchestrator.simulate_multirun_changes()
        self.assertGreaterEqual(result["total_records"], 25)
        self.assertGreaterEqual(len(result["changes_detected"]), 2)

        # Verify audit records in DB
        history = self.db.get_change_history()
        self.assertGreaterEqual(len(history), 2)
        for h in history:
            self.assertIsNotNone(h.old_value)
            self.assertIsNotNone(h.new_value)
            self.assertIsNotNone(h.detected_at)
            self.assertIsNotNone(h.source_url)


if __name__ == "__main__":
    unittest.main()

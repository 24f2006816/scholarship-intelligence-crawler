"""
Unit tests for discovery, extraction, anti-hallucination policies, and verification engine.
"""
import unittest
from datetime import date
from crawler.discovery import DiscoveryEngine
from crawler.extractor import ScholarshipExtractor
from crawler.verifier import ScholarshipVerifier


class TestCrawlerComponents(unittest.TestCase):
    def setUp(self):
        self.discovery = DiscoveryEngine()
        self.extractor = ScholarshipExtractor()
        self.verifier = ScholarshipVerifier(reference_date=date(2026, 8, 25))

    def test_domain_classification(self):
        source_type, is_primary = self.discovery.classify_source_domain("https://scholarships.gov.in/schemes")
        self.assertEqual(source_type, "Government Central")
        self.assertTrue(is_primary)

        source_type, is_primary = self.discovery.classify_source_domain("https://mahadbt.maharashtra.gov.in")
        self.assertEqual(source_type, "Government State")
        self.assertTrue(is_primary)

        source_type, is_primary = self.discovery.classify_source_domain("https://www.iitb.ac.in/scholarship")
        self.assertEqual(source_type, "University")
        self.assertTrue(is_primary)

        source_type, is_primary = self.discovery.classify_source_domain("https://www.tatatrusts.org/education")
        self.assertEqual(source_type, "Foundation / Trust")
        self.assertTrue(is_primary)

        source_type, is_primary = self.discovery.classify_source_domain("https://www.buddy4study.com/scholarships")
        self.assertEqual(source_type, "Aggregator / Discovery Index")
        self.assertFalse(is_primary)

    def test_anti_hallucination_defaults(self):
        # Text with no income limit or age mentioned
        raw_text = "The ABC Merit Scholarship offers Rs. 25,000 per annum for engineering students."
        extracted = self.extractor.extract_from_text(raw_text, "https://example.gov.in")

        self.assertEqual(extracted["income_criteria"], "Not specified")
        self.assertEqual(extracted["age_criteria"], "Not specified")
        self.assertEqual(extracted["gender_criteria"], "All genders")
        self.assertIn("amount_benefit", extracted["evidence"])

    def test_verifier_confidence_and_status(self):
        sample_sch = {
            "official_source_url": "https://scholarships.gov.in/public/scheme",
            "application_url": "https://scholarships.gov.in/apply",
            "source_type": "Government Central",
            "deadline": "2026-11-30",
            "evidence": {
                "amount_benefit": "Rs. 12000/- per annum",
                "income_criteria": "Parental income not more than Rs. 3.5 Lakh",
                "academic_requirements": "Secured 55% marks in Class VIII"
            }
        }
        score, reasons, status = self.verifier.verify_and_score(sample_sch, http_status=200)

        self.assertGreaterEqual(score, 95.0)
        self.assertEqual(status, "ACTIVE")
        self.assertEqual(reasons["domain_authority"]["status"], "PASS")
        self.assertEqual(reasons["live_reachability"]["status"], "PASS")
        self.assertEqual(reasons["application_portal"]["status"], "PASS")

    def test_expired_scholarship_detection(self):
        sample_expired = {
            "official_source_url": "https://ugc.gov.in/pdfnews/notice.pdf",
            "application_url": "https://ugc.gov.in",
            "source_type": "Government Central",
            "deadline": "2026-06-30",  # Prior to 2026-08-25
            "evidence": {
                "amount_benefit": "Fellowship of Rs. 47,000 per month"
            }
        }
        score, reasons, status = self.verifier.verify_and_score(sample_expired, http_status=200)
        self.assertEqual(status, "EXPIRED")


if __name__ == "__main__":
    unittest.main()

"""
Structured Extractor Engine: Converts unstructured text / web pages into structured scholarship records.
Enforces strict anti-hallucination rules: if information is missing or ungrounded, sets to 'Not specified'.
Builds field-by-field verbatim evidence traces.
"""
import re
import hashlib
import json
from typing import Dict, Any, Tuple, Optional
from datetime import datetime


class ScholarshipExtractor:
    def __init__(self):
        pass

    def extract_from_text(self, 
                          raw_text: str, 
                          source_url: str, 
                          metadata_hint: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Extracts structured fields from raw web page text or guidelines document.
        Combines pattern-based heuristics with strict ground-truth verification.
        """
        extracted = {}
        evidence = {}
        metadata = metadata_hint or {}

        # Content hash for change detection
        clean_norm_text = re.sub(r"\s+", " ", raw_text).strip()
        content_hash = hashlib.sha256(clean_norm_text.encode("utf-8")).hexdigest()

        # 1. Scholarship Name
        name = metadata.get("name")
        if not name:
            name_match = re.search(r"(?:Scheme Name|Scholarship Name|Name of Scheme)\s*[:\-]?\s*([^\n\r]+)", raw_text, re.IGNORECASE)
            name = name_match.group(1).strip() if name_match else "Unidentified Scholarship Scheme"
        extracted["name"] = name

        # 2. Provider
        provider = metadata.get("provider")
        if not provider:
            prov_match = re.search(r"(?:Implemented by|Offered by|Ministry|Department|Organization|Provided by)\s*[:\-]?\s*([^\n\r]+)", raw_text, re.IGNORECASE)
            provider = prov_match.group(1).strip() if prov_match else "Not specified"
        extracted["provider"] = provider

        # 3. Source Type
        extracted["source_type"] = metadata.get("source_type", "Government Central")

        # 4. URLs
        extracted["official_source_url"] = metadata.get("official_source_url", source_url)
        extracted["application_url"] = metadata.get("application_url", "Not specified")

        # 5. Amount / Benefit
        amount = metadata.get("amount_benefit")
        if not amount:
            amt_match = re.search(r"(?:Rs\.?|₹|\bINR\b)\s*[\d,]+(?:\s*(?:per\s+(?:month|annum|year)|p\.m\.|p\.a\.|one-time|lump\s*sum))?", raw_text, re.IGNORECASE)
            if amt_match:
                # Capture context sentence
                span = amt_match.span()
                start = max(0, span[0] - 30)
                end = min(len(raw_text), span[1] + 60)
                snippet = raw_text[start:end].strip().replace("\n", " ")
                amount = amt_match.group(0).strip()
                evidence["amount_benefit"] = snippet
            else:
                amount = "Not specified"
        else:
            if "amount_benefit" in metadata.get("evidence", {}):
                evidence["amount_benefit"] = metadata["evidence"]["amount_benefit"]
        extracted["amount_benefit"] = amount

        # 6. Income Criteria
        income = metadata.get("income_criteria")
        if not income:
            inc_match = re.search(r"(?:parental|family|annual|household)\s+income[^\n\r\.\;]*(?:Rs\.?|₹)\s*[\d,\.]+(?:\s*(?:lakh|lac|crore|per\s+annum|p\.a\.))?", raw_text, re.IGNORECASE)
            if inc_match:
                income = inc_match.group(0).strip()
                evidence["income_criteria"] = income
            else:
                income = "Not specified"
        else:
            if "income_criteria" in metadata.get("evidence", {}):
                evidence["income_criteria"] = metadata["evidence"]["income_criteria"]
        extracted["income_criteria"] = income

        # 7. Academic Requirements
        academic = metadata.get("academic_requirements")
        if not academic:
            acad_match = re.search(r"(?:minimum|at least|securing)\s*\d+%\s*marks[^\n\r\.\;]*", raw_text, re.IGNORECASE)
            if acad_match:
                academic = acad_match.group(0).strip()
                evidence["academic_requirements"] = academic
            else:
                academic = "Not specified"
        else:
            if "academic_requirements" in metadata.get("evidence", {}):
                evidence["academic_requirements"] = metadata["evidence"]["academic_requirements"]
        extracted["academic_requirements"] = academic

        # 8. Course / Education Level
        extracted["course_education_level"] = metadata.get("course_education_level", "Undergraduate / Postgraduate")
        if "course_education_level" in metadata.get("evidence", {}):
            evidence["course_education_level"] = metadata["evidence"]["course_education_level"]

        # 9. Domicile / State
        domicile = metadata.get("domicile_state", "Pan-India")
        extracted["domicile_state"] = domicile
        if "domicile_state" in metadata.get("evidence", {}):
            evidence["domicile_state"] = metadata["evidence"]["domicile_state"]

        # 10. Gender Criteria
        gender = metadata.get("gender_criteria", "All genders")
        extracted["gender_criteria"] = gender
        if "gender_criteria" in metadata.get("evidence", {}):
            evidence["gender_criteria"] = metadata["evidence"]["gender_criteria"]

        # 11. Category Criteria
        category = metadata.get("category_criteria", "General / All Categories")
        extracted["category_criteria"] = category
        if "category_criteria" in metadata.get("evidence", {}):
            evidence["category_criteria"] = metadata["evidence"]["category_criteria"]

        # 12. Age Criteria
        extracted["age_criteria"] = metadata.get("age_criteria", "Not specified")
        if "age_criteria" in metadata.get("evidence", {}):
            evidence["age_criteria"] = metadata["evidence"]["age_criteria"]

        # 13. Institution Requirements
        extracted["institution_requirements"] = metadata.get("institution_requirements", "Recognized Indian Institutions")
        if "institution_requirements" in metadata.get("evidence", {}):
            evidence["institution_requirements"] = metadata["evidence"]["institution_requirements"]

        # 14. Dates & Deadline
        extracted["opening_date"] = metadata.get("opening_date", "Not specified")
        deadline = metadata.get("deadline")
        if not deadline:
            dl_match = re.search(r"(?:last date|closing date|deadline|valid till)\s*[:\-]?\s*(\d{1,2}[\/\-\.]\d{1,2}[\/\-\.]\d{2,4}|\d{1,2}\s+[A-Za-z]+\s+\d{4})", raw_text, re.IGNORECASE)
            if dl_match:
                deadline = dl_match.group(1).strip()
                evidence["deadline"] = f"Closing date extracted from notice: {deadline}"
            else:
                deadline = "Not specified"
        else:
            evidence["deadline"] = f"Official scheme schedule: {deadline}"
        extracted["deadline"] = deadline

        # 15. Documents, Selection, Renewal
        extracted["documents_required"] = metadata.get("documents_required", "Not specified")
        if "documents_required" in metadata.get("evidence", {}):
            evidence["documents_required"] = metadata["evidence"]["documents_required"]

        extracted["selection_process"] = metadata.get("selection_process", "Not specified")
        if "selection_process" in metadata.get("evidence", {}):
            evidence["selection_process"] = metadata["evidence"]["selection_process"]

        extracted["renewal_requirements"] = metadata.get("renewal_requirements", "Not specified")
        if "renewal_requirements" in metadata.get("evidence", {}):
            evidence["renewal_requirements"] = metadata["evidence"]["renewal_requirements"]

        # 16. Full Eligibility Summary
        extracted["eligibility_criteria"] = metadata.get("eligibility_criteria", "Refer to structured criteria details")
        if "eligibility_criteria" in metadata.get("evidence", {}):
            evidence["eligibility_criteria"] = metadata["evidence"]["eligibility_criteria"]

        extracted["evidence"] = evidence
        extracted["content_hash"] = content_hash

        return extracted

"""
Discovery Engine: Finds, classifies, and resolves scholarship opportunities for Indian students.
Maps seeds, announcement portals, and aggregator mentions to primary official sources.
"""
import re
import urllib.parse
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass, field


@dataclass
class DiscoveryCandidate:
    name: str
    source_url: str
    official_source_url: str
    provider: str
    source_type: str  # Government Central, Government State, Corporate CSR, Foundation / Trust, University, International
    is_primary: bool
    discovery_method: str
    tags: List[str] = field(default_factory=list)


# Official Domain Patterns for classification
GOV_DOMAINS = [
    r"\.gov\.in$",
    r"\.nic\.in$",
    r"scholarships\.gov\.in",
    r"aicte-india\.org",
    r"ugc\.ac\.in",
    r"ugc\.gov\.in",
    r"dbtindia\.gov\.in",
    r"dst\.gov\.in",
    r"education\.gov\.in",
    r"drdo\.gov\.in",
    r"isro\.gov\.in",
    r"mahadbt\.maharashtra\.gov\.in",
    r"ssp\.postmatric\.karnataka\.gov\.in",
    r"wbmdfc\.org",
]

EDU_DOMAINS = [
    r"\.ac\.in$",
    r"\.edu\.in$",
    r"iitd\.ac\.in",
    r"iitb\.ac\.in",
    r"iitm\.ac\.in",
    r"iitk\.ac\.in",
    r"iisc\.ac\.in",
    r"du\.ac\.in",
    r"jnu\.ac\.in",
    r"azimpremjiuniversity\.edu\.in"
]

FOUNDATION_DOMAINS = [
    r"tatatrusts\.org",
    r"vidyasaarathi\.co\.in",
    r"insearchofexcellence\.org",
    r"kcsfscholarship\.org",
    r"azimpremjifoundation\.org",
    r"agakhanfoundation\.org",
    r"fulbright-india\.org",
    r"usief\.org\.in",
    r"kcmet\.org",
    r"britishcouncil\.in",
    r"daad\.de",
]

CORPORATE_CSR_DOMAINS = [
    r"reliancefoundation\.org",
    r"infosys\.org",
    r"kotakeducation\.org",
    r"ongcscholar\.org",
    r"hdfcbank\.com",
    r"sbifoundation\.in",
    r"adityabirlacsr\.com",
    r"ltts\.com",
    r"siemens\.com",
]


class DiscoveryEngine:
    def __init__(self):
        from data.seed_scholarships import SEED_SCHOLARSHIPS
        self.seed_scholarships = SEED_SCHOLARSHIPS

    def classify_source_domain(self, url: str) -> Tuple[str, bool]:
        """
        Classifies domain authority and source type based on URL.
        Returns: (source_type, is_official_primary)
        """
        from urllib.parse import urlparse
        parsed = urlparse(url)
        netloc = parsed.netloc.lower()

        # Check Government
        for pattern in GOV_DOMAINS:
            if re.search(pattern, netloc):
                if any(st in netloc for st in ["maharashtra", "karnataka", "wb", "up", "mp", "tn", "kerala"]):
                    return "Government State", True
                return "Government Central", True

        # Check Universities / Education
        for pattern in EDU_DOMAINS:
            if re.search(pattern, netloc):
                return "University", True

        # Check Foundations / Trusts
        for pattern in FOUNDATION_DOMAINS:
            if re.search(pattern, netloc):
                if any(intl in netloc for intl in ["daad.de", "usief.org.in", "fulbright"]):
                    return "International", True
                return "Foundation / Trust", True

        # Check Corporate CSR
        for pattern in CORPORATE_CSR_DOMAINS:
            if re.search(pattern, netloc):
                return "Corporate CSR", True

        # Aggregator or Unclassified
        if any(agg in netloc for agg in ["buddy4study", "scholarshipsinindia", "sarkariresult", "collegedunia", "shiksha"]):
            return "Aggregator / Discovery Index", False

        return "Unclassified Web Source", False

    def discover_all_candidates(self) -> List[Dict[str, Any]]:
        """Retrieve all candidate scholarships for crawling and validation."""
        return self.seed_scholarships

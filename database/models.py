"""
Database schema and models for Scholarship Intelligence Engine.
"""
from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Optional, Dict, Any, List
import json


@dataclass
class Scholarship:
    id: str
    name: str
    provider: str
    source_type: str  # Government Central, Government State, Corporate CSR, Foundation / Trust, University, International
    official_source_url: str
    application_url: Optional[str] = "Not specified"
    amount_benefit: str = "Not specified"
    eligibility_criteria: str = "Not specified"
    academic_requirements: str = "Not specified"
    course_education_level: str = "Not specified"
    income_criteria: str = "Not specified"
    age_criteria: str = "Not specified"
    gender_criteria: str = "All genders"
    category_criteria: str = "General / All Categories"
    domicile_state: str = "Pan-India"
    institution_requirements: str = "Recognized Indian Institutions"
    opening_date: str = "Not specified"
    deadline: str = "Not specified"
    documents_required: str = "Not specified"
    selection_process: str = "Not specified"
    renewal_requirements: str = "Not specified"
    status: str = "REVIEW_REQUIRED"  # VERIFIED, REVIEW_REQUIRED, ACTIVE, EXPIRING_SOON, EXPIRED, NO_LONGER_VERIFIABLE
    confidence_score: float = 0.0
    confidence_reasons: Dict[str, Any] = field(default_factory=dict)
    evidence: Dict[str, str] = field(default_factory=dict)
    content_hash: str = ""
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    last_verified: str = field(default_factory=lambda: datetime.utcnow().isoformat())

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        if isinstance(data.get("confidence_reasons"), (dict, list)):
            data["confidence_reasons"] = json.dumps(data["confidence_reasons"])
        if isinstance(data.get("evidence"), (dict, list)):
            data["evidence"] = json.dumps(data["evidence"])
        return data

    @classmethod
    def from_row(cls, row: dict) -> "Scholarship":
        data = dict(row)
        if isinstance(data.get("confidence_reasons"), str):
            try:
                data["confidence_reasons"] = json.loads(data["confidence_reasons"])
            except Exception:
                data["confidence_reasons"] = {}
        if isinstance(data.get("evidence"), str):
            try:
                data["evidence"] = json.loads(data["evidence"])
            except Exception:
                data["evidence"] = {}
        return cls(**data)


@dataclass
class ChangeRecord:
    id: Optional[int]
    scholarship_id: str
    scholarship_name: str
    field_name: str
    old_value: str
    new_value: str
    detected_at: str
    source_url: str
    evidence: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class CrawlRun:
    run_id: str
    started_at: str
    completed_at: Optional[str] = None
    total_discovered: int = 0
    total_verified: int = 0
    total_review_required: int = 0
    total_changes_detected: int = 0
    total_expired: int = 0
    status: str = "RUNNING"  # RUNNING, COMPLETED, FAILED
    log_summary: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS scholarships (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    provider TEXT NOT NULL,
    source_type TEXT NOT NULL,
    official_source_url TEXT NOT NULL,
    application_url TEXT,
    amount_benefit TEXT,
    eligibility_criteria TEXT,
    academic_requirements TEXT,
    course_education_level TEXT,
    income_criteria TEXT,
    age_criteria TEXT,
    gender_criteria TEXT,
    category_criteria TEXT,
    domicile_state TEXT,
    institution_requirements TEXT,
    opening_date TEXT,
    deadline TEXT,
    documents_required TEXT,
    selection_process TEXT,
    renewal_requirements TEXT,
    status TEXT NOT NULL,
    confidence_score REAL NOT NULL,
    confidence_reasons TEXT,
    evidence TEXT,
    content_hash TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    last_verified TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS change_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    scholarship_id TEXT NOT NULL,
    scholarship_name TEXT NOT NULL,
    field_name TEXT NOT NULL,
    old_value TEXT,
    new_value TEXT,
    detected_at TEXT NOT NULL,
    source_url TEXT NOT NULL,
    evidence TEXT,
    FOREIGN KEY(scholarship_id) REFERENCES scholarships(id)
);

CREATE TABLE IF NOT EXISTS crawl_runs (
    run_id TEXT PRIMARY KEY,
    started_at TEXT NOT NULL,
    completed_at TEXT,
    total_discovered INTEGER DEFAULT 0,
    total_verified INTEGER DEFAULT 0,
    total_review_required INTEGER DEFAULT 0,
    total_changes_detected INTEGER DEFAULT 0,
    total_expired INTEGER DEFAULT 0,
    status TEXT NOT NULL,
    log_summary TEXT
);

CREATE TABLE IF NOT EXISTS discovery_sources (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    url TEXT NOT NULL,
    source_type TEXT NOT NULL,
    is_primary INTEGER DEFAULT 1,
    last_crawled TEXT,
    active INTEGER DEFAULT 1
);

CREATE INDEX IF NOT EXISTS idx_scholarships_status ON scholarships(status);
CREATE INDEX IF NOT EXISTS idx_scholarships_confidence ON scholarships(confidence_score);
CREATE INDEX IF NOT EXISTS idx_scholarships_provider ON scholarships(provider);
CREATE INDEX IF NOT EXISTS idx_change_history_sch_id ON change_history(scholarship_id);
CREATE INDEX IF NOT EXISTS idx_change_history_detected ON change_history(detected_at);
"""

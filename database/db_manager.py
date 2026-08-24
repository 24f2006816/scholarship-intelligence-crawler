"""
Database manager for SQLite storage, CRUD operations, change logging, and queries.
"""
import sqlite3
import json
import os
import csv
import io
from typing import List, Optional, Dict, Any, Tuple
from datetime import datetime, date
from .models import Scholarship, ChangeRecord, CrawlRun, SCHEMA_SQL

DEFAULT_DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "scholarships.db")


class DatabaseManager:
    def __init__(self, db_path: str = DEFAULT_DB_PATH):
        self.db_path = db_path
        os.makedirs(os.path.dirname(os.path.abspath(self.db_path)), exist_ok=True)
        self.init_db()

    def get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def init_db(self):
        """Initialize database with the required tables and indexes."""
        with self.get_connection() as conn:
            conn.executescript(SCHEMA_SQL)
            conn.commit()

    def upsert_scholarship(self, sch: Scholarship, detect_changes: bool = True) -> Tuple[bool, List[ChangeRecord]]:
        """
        Insert or update a scholarship record.
        If detect_changes is True and record exists, detects field modifications,
        logs them to change_history, and updates the record.
        Returns: (is_new_insert, list_of_detected_changes)
        """
        changes: List[ChangeRecord] = []
        is_new = False

        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM scholarships WHERE id = ?", (sch.id,))
            existing_row = cursor.fetchone()

            now_iso = datetime.utcnow().isoformat()

            if existing_row:
                existing = Scholarship.from_row(dict(existing_row))

                if detect_changes:
                    # Fields to monitor for modifications
                    monitored_fields = [
                        ("deadline", "Deadline"),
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

                    for field_key, field_label in monitored_fields:
                        old_val = getattr(existing, field_key)
                        new_val = getattr(sch, field_key)

                        if old_val and new_val and old_val.strip() != new_val.strip() and new_val.strip() != "Not specified":
                            evidence_snippet = sch.evidence.get(field_key, "Extracted from updated primary source crawl")
                            change = ChangeRecord(
                                id=None,
                                scholarship_id=sch.id,
                                scholarship_name=sch.name,
                                field_name=field_label,
                                old_value=old_val,
                                new_value=new_val,
                                detected_at=now_iso,
                                source_url=sch.official_source_url,
                                evidence=evidence_snippet
                            )
                            changes.append(change)
                            cursor.execute("""
                                INSERT INTO change_history (scholarship_id, scholarship_name, field_name, old_value, new_value, detected_at, source_url, evidence)
                                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                            """, (change.scholarship_id, change.scholarship_name, change.field_name, change.old_value, change.new_value, change.detected_at, change.source_url, change.evidence))

                # Update record
                sch.updated_at = now_iso
                sch.created_at = existing.created_at  # keep original created date
                cursor.execute("""
                    UPDATE scholarships SET
                        name = ?, provider = ?, source_type = ?, official_source_url = ?,
                        application_url = ?, amount_benefit = ?, eligibility_criteria = ?,
                        academic_requirements = ?, course_education_level = ?, income_criteria = ?,
                        age_criteria = ?, gender_criteria = ?, category_criteria = ?,
                        domicile_state = ?, institution_requirements = ?, opening_date = ?,
                        deadline = ?, documents_required = ?, selection_process = ?,
                        renewal_requirements = ?, status = ?, confidence_score = ?,
                        confidence_reasons = ?, evidence = ?, content_hash = ?,
                        updated_at = ?, last_verified = ?
                    WHERE id = ?
                """, (
                    sch.name, sch.provider, sch.source_type, sch.official_source_url,
                    sch.application_url, sch.amount_benefit, sch.eligibility_criteria,
                    sch.academic_requirements, sch.course_education_level, sch.income_criteria,
                    sch.age_criteria, sch.gender_criteria, sch.category_criteria,
                    sch.domicile_state, sch.institution_requirements, sch.opening_date,
                    sch.deadline, sch.documents_required, sch.selection_process,
                    sch.renewal_requirements, sch.status, sch.confidence_score,
                    json.dumps(sch.confidence_reasons), json.dumps(sch.evidence), sch.content_hash,
                    sch.updated_at, sch.last_verified, sch.id
                ))
            else:
                is_new = True
                sch.created_at = now_iso
                sch.updated_at = now_iso
                cursor.execute("""
                    INSERT INTO scholarships (
                        id, name, provider, source_type, official_source_url,
                        application_url, amount_benefit, eligibility_criteria,
                        academic_requirements, course_education_level, income_criteria,
                        age_criteria, gender_criteria, category_criteria,
                        domicile_state, institution_requirements, opening_date,
                        deadline, documents_required, selection_process,
                        renewal_requirements, status, confidence_score,
                        confidence_reasons, evidence, content_hash,
                        created_at, updated_at, last_verified
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    sch.id, sch.name, sch.provider, sch.source_type, sch.official_source_url,
                    sch.application_url, sch.amount_benefit, sch.eligibility_criteria,
                    sch.academic_requirements, sch.course_education_level, sch.income_criteria,
                    sch.age_criteria, sch.gender_criteria, sch.category_criteria,
                    sch.domicile_state, sch.institution_requirements, sch.opening_date,
                    sch.deadline, sch.documents_required, sch.selection_process,
                    sch.renewal_requirements, sch.status, sch.confidence_score,
                    json.dumps(sch.confidence_reasons), json.dumps(sch.evidence), sch.content_hash,
                    sch.created_at, sch.updated_at, sch.last_verified
                ))

            conn.commit()

        return is_new, changes

    def get_all_scholarships(self, 
                             search_term: Optional[str] = None, 
                             status_filter: Optional[str] = None, 
                             source_type_filter: Optional[str] = None,
                             min_confidence: Optional[float] = None) -> List[Scholarship]:
        """Fetch scholarships with optional filters."""
        query = "SELECT * FROM scholarships WHERE 1=1"
        params = []

        if search_term:
            query += " AND (name LIKE ? OR provider LIKE ? OR eligibility_criteria LIKE ? OR domicile_state LIKE ?)"
            term = f"%{search_term.strip()}%"
            params.extend([term, term, term, term])

        if status_filter and status_filter != "ALL":
            query += " AND status = ?"
            params.append(status_filter)

        if source_type_filter and source_type_filter != "ALL":
            query += " AND source_type = ?"
            params.append(source_type_filter)

        if min_confidence is not None:
            query += " AND confidence_score >= ?"
            params.append(min_confidence)

        query += " ORDER BY confidence_score DESC, updated_at DESC"

        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            rows = cursor.fetchall()
            return [Scholarship.from_row(dict(r)) for r in rows]

    def get_scholarship_by_id(self, sch_id: str) -> Optional[Scholarship]:
        """Fetch a single scholarship by ID."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM scholarships WHERE id = ?", (sch_id,))
            row = cursor.fetchone()
            if row:
                return Scholarship.from_row(dict(row))
            return None

    def get_change_history(self, scholarship_id: Optional[str] = None, limit: int = 100) -> List[ChangeRecord]:
        """Fetch change records, optionally filtered by scholarship_id."""
        query = "SELECT * FROM change_history WHERE 1=1"
        params = []
        if scholarship_id:
            query += " AND scholarship_id = ?"
            params.append(scholarship_id)
        query += " ORDER BY detected_at DESC LIMIT ?"
        params.append(limit)

        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            rows = cursor.fetchall()
            return [ChangeRecord(**dict(r)) for r in rows]

    def get_metrics(self) -> Dict[str, Any]:
        """Compute key summary metrics for dashboard."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM scholarships")
            total_discovered = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM scholarships WHERE confidence_score >= 95.0")
            total_verified = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM scholarships WHERE status = 'REVIEW_REQUIRED'")
            review_required = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM scholarships WHERE status = 'ACTIVE'")
            active = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM scholarships WHERE status = 'EXPIRED'")
            expired = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM scholarships WHERE status = 'EXPIRING_SOON'")
            expiring_soon = cursor.fetchone()[0]

            cursor.execute("SELECT AVG(confidence_score) FROM scholarships")
            avg_conf_row = cursor.fetchone()[0]
            avg_confidence = round(avg_conf_row if avg_conf_row is not None else 0.0, 1)

            cursor.execute("SELECT COUNT(DISTINCT source_type) FROM scholarships")
            source_types_count = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM change_history")
            total_changes_detected = cursor.fetchone()[0]

            cursor.execute("SELECT source_type, COUNT(*) FROM scholarships GROUP BY source_type")
            source_type_dist = dict(cursor.fetchall())

            cursor.execute("SELECT status, COUNT(*) FROM scholarships GROUP BY status")
            status_dist = dict(cursor.fetchall())

            return {
                "total_discovered": total_discovered,
                "verified_95_plus": total_verified,
                "review_required": review_required,
                "active": active,
                "expired": expired,
                "expiring_soon": expiring_soon,
                "avg_confidence": avg_confidence,
                "source_types_count": source_types_count,
                "total_changes_detected": total_changes_detected,
                "source_type_dist": source_type_dist,
                "status_dist": status_dist
            }

    def record_crawl_run(self, run: CrawlRun):
        """Insert or update a crawl run record."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR REPLACE INTO crawl_runs (
                    run_id, started_at, completed_at, total_discovered,
                    total_verified, total_review_required, total_changes_detected,
                    total_expired, status, log_summary
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                run.run_id, run.started_at, run.completed_at, run.total_discovered,
                run.total_verified, run.total_review_required, run.total_changes_detected,
                run.total_expired, run.status, run.log_summary
            ))
            conn.commit()

    def get_crawl_runs(self, limit: int = 10) -> List[CrawlRun]:
        """Fetch recent crawl runs."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM crawl_runs ORDER BY started_at DESC LIMIT ?", (limit,))
            rows = cursor.fetchall()
            return [CrawlRun(**dict(r)) for r in rows]

    def export_to_json(self) -> str:
        """Export all scholarships to formatted JSON."""
        schs = self.get_all_scholarships()
        records = []
        for s in schs:
            d = s.to_dict()
            # Parse json string fields back for clean JSON export
            if isinstance(d.get("confidence_reasons"), str):
                try:
                    d["confidence_reasons"] = json.loads(d["confidence_reasons"])
                except Exception:
                    pass
            if isinstance(d.get("evidence"), str):
                try:
                    d["evidence"] = json.loads(d["evidence"])
                except Exception:
                    pass
            records.append(d)
        return json.dumps(records, indent=2)

    def export_to_csv(self) -> str:
        """Export scholarships table to CSV string."""
        schs = self.get_all_scholarships()
        if not schs:
            return ""
        output = io.StringIO()
        fieldnames = [
            "id", "name", "provider", "source_type", "status", "confidence_score",
            "amount_benefit", "deadline", "income_criteria", "domicile_state",
            "course_education_level", "official_source_url", "application_url", "last_verified"
        ]
        writer = csv.DictWriter(output, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for s in schs:
            writer.writerow(asdict(s))
        return output.getvalue()

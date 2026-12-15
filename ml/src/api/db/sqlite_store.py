"""SQLite persistence layer for assessments, human review audit events, and duplicate index."""

import json
import sqlite3
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional

from ml.src.duplicate_detection.candidate_retrieval import EvidenceRecord


class SQLiteStore:
    def __init__(self, db_path: str = "ml/data/loantrack.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def _init_schema(self) -> None:
        with self._lock, self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS assessments (
                    assessment_id TEXT PRIMARY KEY,
                    loan_id TEXT NOT NULL,
                    beneficiary_ref_id TEXT NOT NULL,
                    document_id TEXT NOT NULL,
                    assessment_timestamp TEXT NOT NULL,
                    machine_assessment_json TEXT NOT NULL,
                    final_decision TEXT NOT NULL DEFAULT 'PENDING'
                );

                CREATE TABLE IF NOT EXISTS human_reviews (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    assessment_id TEXT NOT NULL,
                    reviewer_id TEXT NOT NULL,
                    decision TEXT NOT NULL,
                    reason TEXT NOT NULL,
                    reviewed_at TEXT NOT NULL,
                    FOREIGN KEY (assessment_id) REFERENCES assessments(assessment_id)
                );

                CREATE TABLE IF NOT EXISTS duplicate_evidence (
                    document_id TEXT PRIMARY KEY,
                    sha256 TEXT,
                    image_hashes_json TEXT,
                    ocr_text TEXT,
                    fingerprint_json TEXT,
                    beneficiary_id TEXT,
                    submission_timestamp TEXT
                );
                CREATE INDEX IF NOT EXISTS idx_dup_sha256 ON duplicate_evidence(sha256);

                CREATE TABLE IF NOT EXISTS loan_projects (
                    loan_id TEXT PRIMARY KEY,
                    beneficiary_ref_id TEXT NOT NULL,
                    approved_activity TEXT NOT NULL,
                    sanctioned_amount REAL NOT NULL,
                    disbursed_amount REAL,
                    approved_plan_json TEXT NOT NULL,
                    is_demo INTEGER NOT NULL DEFAULT 1,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS evidence_submissions (
                    submission_id TEXT PRIMARY KEY,
                    document_id TEXT NOT NULL,
                    assessment_id TEXT,
                    loan_id TEXT NOT NULL,
                    beneficiary_ref_id TEXT NOT NULL,
                    parent_submission_id TEXT,
                    submission_type TEXT NOT NULL DEFAULT 'INITIAL',
                    file_path TEXT,
                    filename TEXT,
                    mime_type TEXT,
                    notes TEXT,
                    submitted_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_sub_doc ON evidence_submissions(document_id);

                CREATE TABLE IF NOT EXISTS annotation_records (
                    annotation_id TEXT PRIMARY KEY,
                    assessment_id TEXT NOT NULL,
                    document_id TEXT NOT NULL,
                    line_item_index INTEGER NOT NULL DEFAULT 0,
                    purchase_description TEXT NOT NULL,
                    predicted_category TEXT,
                    model_cls_confidence REAL,
                    human_category TEXT,
                    human_cls_status TEXT NOT NULL DEFAULT 'PENDING',
                    predicted_matching_status TEXT,
                    human_matching_status TEXT,
                    override_reason TEXT,
                    reviewer_comments TEXT,
                    reviewer_id TEXT NOT NULL,
                    second_reviewer_id TEXT,
                    second_human_category TEXT,
                    second_human_matching_status TEXT,
                    disagreement_flag INTEGER NOT NULL DEFAULT 0,
                    adjudication_status TEXT NOT NULL DEFAULT 'PENDING',
                    adjudicated_category TEXT,
                    adjudicated_matching_status TEXT,
                    adjudicator_id TEXT,
                    adjudication_notes TEXT,
                    dataset_version TEXT NOT NULL DEFAULT 'pilot-v1.0',
                    is_synthetic_demo INTEGER NOT NULL DEFAULT 1,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );


                CREATE TABLE IF NOT EXISTS field_inspections (
                    inspection_id TEXT PRIMARY KEY,
                    assessment_id TEXT NOT NULL,
                    loan_id TEXT NOT NULL,
                    inspector_id TEXT NOT NULL,
                    district_block TEXT,
                    gps_coordinates TEXT,
                    asset_present INTEGER NOT NULL DEFAULT 0,
                    serial_matches INTEGER NOT NULL DEFAULT 0,
                    premises_active INTEGER NOT NULL DEFAULT 0,
                    site_photo_doc_id TEXT,
                    notes TEXT NOT NULL,
                    inspected_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_insp_assess ON field_inspections(assessment_id);
                CREATE TABLE IF NOT EXISTS document_events (
                    event_id TEXT PRIMARY KEY,
                    document_id TEXT NOT NULL,
                    assessment_id TEXT,
                    loan_id TEXT,
                    beneficiary_ref_id TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    stage TEXT NOT NULL,
                    status TEXT NOT NULL,
                    actor_id TEXT NOT NULL,
                    actor_role TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    details_json TEXT,
                    is_internal_only INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_docevents_doc_time ON document_events(document_id, created_at);
                CREATE INDEX IF NOT EXISTS idx_docevents_ben ON document_events(beneficiary_ref_id, created_at);

                CREATE TABLE IF NOT EXISTS notifications (
                    notification_id TEXT PRIMARY KEY,
                    recipient_user_id TEXT,
                    recipient_role TEXT NOT NULL,
                    beneficiary_ref_id TEXT,
                    loan_id TEXT,
                    document_id TEXT,
                    assessment_id TEXT,
                    event_type TEXT NOT NULL,
                    severity TEXT NOT NULL DEFAULT 'INFO',
                    title TEXT NOT NULL,
                    message TEXT NOT NULL,
                    action_url TEXT,
                    is_read INTEGER NOT NULL DEFAULT 0,
                    read_at TEXT,
                    read_by TEXT,
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_notif_recipient ON notifications(recipient_role, recipient_user_id, is_read, created_at);
                CREATE INDEX IF NOT EXISTS idx_notif_ben ON notifications(beneficiary_ref_id, is_read, created_at);
                """
            )

    def save_assessment(self, assessment: Dict[str, Any]) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO assessments (
                    assessment_id, loan_id, beneficiary_ref_id, document_id,
                    assessment_timestamp, machine_assessment_json, final_decision
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    assessment["assessment_id"],
                    assessment["loan_id"],
                    assessment["beneficiary_ref_id"],
                    assessment["document_id"],
                    assessment["assessment_timestamp"],
                    json.dumps(assessment),
                    assessment.get("final_decision", "PENDING"),
                ),
            )

    def update_assessment_payload(self, assessment: Dict[str, Any]) -> bool:
        """Update machine assessment JSON without changing the officer decision."""
        with self._lock, self._connect() as conn:
            cursor = conn.execute(
                "UPDATE assessments SET machine_assessment_json = ? WHERE assessment_id = ?",
                (json.dumps(assessment), assessment["assessment_id"]),
            )
            return cursor.rowcount > 0

    def get_assessment(self, assessment_id: str) -> Optional[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT machine_assessment_json, final_decision FROM assessments WHERE assessment_id = ?",
                (assessment_id,),
            ).fetchone()
            if not row:
                return None
            obj = json.loads(row["machine_assessment_json"])
            reviews = conn.execute(
                "SELECT reviewer_id, decision, reason, reviewed_at AS timestamp FROM human_reviews WHERE assessment_id = ? ORDER BY id ASC",
                (assessment_id,),
            ).fetchall()
            obj["human_reviewer_history"] = [dict(r) for r in reviews]
            obj["final_decision"] = row["final_decision"]
            return obj

    def add_human_review(
        self,
        assessment_id: str,
        reviewer_id: str,
        decision: str,
        reason: str,
        reviewed_at: str,
    ) -> Optional[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            exists = conn.execute("SELECT 1 FROM assessments WHERE assessment_id = ?", (assessment_id,)).fetchone()
            if not exists:
                return None
            conn.execute(
                "INSERT INTO human_reviews (assessment_id, reviewer_id, decision, reason, reviewed_at) VALUES (?, ?, ?, ?, ?)",
                (assessment_id, reviewer_id, decision, reason, reviewed_at),
            )
            conn.execute(
                "UPDATE assessments SET final_decision = ? WHERE assessment_id = ?",
                (decision, assessment_id),
            )
        return self.get_assessment(assessment_id)

    def save_duplicate_record(self, rec: EvidenceRecord) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT OR IGNORE INTO duplicate_evidence (
                    document_id, sha256, image_hashes_json, ocr_text,
                    fingerprint_json, beneficiary_id, submission_timestamp
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    rec.document_id,
                    rec.sha256,
                    json.dumps(rec.image_hashes) if rec.image_hashes else None,
                    rec.ocr_text,
                    json.dumps(rec.fingerprint),
                    rec.beneficiary_id,
                    rec.submission_timestamp,
                ),
            )

    def load_all_duplicate_records(self) -> List[EvidenceRecord]:
        with self._lock, self._connect() as conn:
            rows = conn.execute("SELECT * FROM duplicate_evidence").fetchall()
            out: List[EvidenceRecord] = []
            for r in rows:
                out.append(
                    EvidenceRecord(
                        document_id=r["document_id"],
                        sha256=r["sha256"] or "",
                        image_hashes=json.loads(r["image_hashes_json"]) if r["image_hashes_json"] else None,
                        ocr_text=r["ocr_text"] or "",
                        fingerprint=json.loads(r["fingerprint_json"]) if r["fingerprint_json"] else {},
                        beneficiary_id=r["beneficiary_id"] or "",
                        submission_timestamp=r["submission_timestamp"] or "",
                    )
                )
            return out

    def get_project(self, loan_id: str) -> Optional[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            r = conn.execute("SELECT * FROM loan_projects WHERE loan_id = ?", (loan_id,)).fetchone()
            if not r:
                return None
            d = dict(r)
            d["approved_plan"] = json.loads(d.pop("approved_plan_json"))
            d["is_demo"] = bool(d["is_demo"])
            return d

    def get_document_owner(self, document_id: str) -> Optional[str]:
        with self._lock, self._connect() as conn:
            for tbl in ("assessments", "evidence_submissions", "document_events"):
                row = conn.execute(
                    f"SELECT beneficiary_ref_id FROM {tbl} WHERE document_id = ? LIMIT 1",
                    (document_id,),
                ).fetchone()
                if row and row["beneficiary_ref_id"]:
                    return str(row["beneficiary_ref_id"])
            return None

    def list_assessments(
        self,
        priority: Optional[str] = None,
        review_status: Optional[str] = None,
        final_decision: Optional[str] = None,
        loan_id: Optional[str] = None,
        beneficiary_ref_id: Optional[str] = None,
        search: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> Dict[str, Any]:
        with self._lock, self._connect() as conn:
            clauses: List[str] = []
            params: List[Any] = []
            if final_decision:
                clauses.append("final_decision = ?")
                params.append(final_decision)
            if loan_id:
                clauses.append("loan_id = ?")
                params.append(loan_id)
            if beneficiary_ref_id:
                clauses.append("beneficiary_ref_id = ?")
                params.append(beneficiary_ref_id)
            where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
            rows = conn.execute(
                f"SELECT machine_assessment_json, final_decision FROM assessments {where_sql} ORDER BY assessment_timestamp DESC",
                params,
            ).fetchall()
            items: List[Dict[str, Any]] = []
            for row in rows:
                obj = json.loads(row["machine_assessment_json"])
                obj["final_decision"] = row["final_decision"]
                if priority and obj.get("priority") != priority:
                    continue
                if review_status and obj.get("review_status") != review_status:
                    continue
                if final_decision and obj.get("final_decision") != final_decision:
                    continue
                if loan_id and obj.get("loan_id") != loan_id:
                    continue
                if beneficiary_ref_id and obj.get("beneficiary_ref_id") != beneficiary_ref_id:
                    continue
                if search:
                    blob = json.dumps(obj).lower()
                    if search.lower() not in blob:
                        continue
                items.append(obj)
            total = len(items)
            return {"total": total, "items": items[offset : offset + limit]}

    def upsert_project(self, proj: Dict[str, Any]) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO loan_projects (
                    loan_id, beneficiary_ref_id, approved_activity, sanctioned_amount,
                    disbursed_amount, approved_plan_json, is_demo, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    proj["loan_id"],
                    proj["beneficiary_ref_id"],
                    proj["approved_activity"],
                    float(proj["sanctioned_amount"]),
                    proj.get("disbursed_amount"),
                    json.dumps(proj["approved_plan"]),
                    1 if proj.get("is_demo", True) else 0,
                    proj["created_at"],
                ),
            )

    def list_projects(self, beneficiary_ref_id: Optional[str] = None) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            if beneficiary_ref_id:
                rows = conn.execute("SELECT * FROM loan_projects WHERE beneficiary_ref_id = ?", (beneficiary_ref_id,)).fetchall()
            else:
                rows = conn.execute("SELECT * FROM loan_projects ORDER BY created_at DESC").fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["approved_plan"] = json.loads(d.pop("approved_plan_json"))
                d["is_demo"] = bool(d["is_demo"])
                out.append(d)
            return out

    def save_submission(self, sub: Dict[str, Any]) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO evidence_submissions (
                    submission_id, document_id, assessment_id, loan_id, beneficiary_ref_id,
                    parent_submission_id, submission_type, file_path, filename, mime_type, notes, submitted_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    sub["submission_id"],
                    sub["document_id"],
                    sub.get("assessment_id"),
                    sub["loan_id"],
                    sub["beneficiary_ref_id"],
                    sub.get("parent_submission_id"),
                    sub.get("submission_type", "INITIAL"),
                    sub.get("file_path"),
                    sub.get("filename"),
                    sub.get("mime_type"),
                    sub.get("notes"),
                    sub["submitted_at"],
                ),
            )

    def list_submissions(self, loan_id: Optional[str] = None, document_id: Optional[str] = None) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            q = "SELECT * FROM evidence_submissions WHERE 1=1"
            params: List[Any] = []
            if loan_id:
                q += " AND loan_id = ?"
                params.append(loan_id)
            if document_id:
                q += " AND document_id = ?"
                params.append(document_id)
            q += " ORDER BY submitted_at DESC"
            return [dict(r) for r in conn.execute(q, params).fetchall()]

    def save_field_inspection(self, rec: Dict[str, Any]) -> Dict[str, Any]:
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO field_inspections (
                    inspection_id, assessment_id, loan_id, inspector_id,
                    district_block, gps_coordinates, asset_present, serial_matches,
                    premises_active, site_photo_doc_id, notes, inspected_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    rec["inspection_id"],
                    rec["assessment_id"],
                    rec["loan_id"],
                    rec["inspector_id"],
                    rec.get("district_block"),
                    rec.get("gps_coordinates"),
                    1 if rec.get("asset_present") else 0,
                    1 if rec.get("serial_matches") else 0,
                    1 if rec.get("premises_active") else 0,
                    rec.get("site_photo_doc_id"),
                    rec["notes"],
                    rec["inspected_at"],
                ),
            )
        return rec

    def list_field_inspections(self, assessment_id: str) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM field_inspections WHERE assessment_id = ? ORDER BY inspected_at DESC",
                (assessment_id,),
            ).fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["asset_present"] = bool(d.get("asset_present"))
                d["serial_matches"] = bool(d.get("serial_matches"))
                d["premises_active"] = bool(d.get("premises_active"))
                out.append(d)
            return out

    def save_annotation(self, ann: Dict[str, Any]) -> Dict[str, Any]:
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO annotation_records (
                    annotation_id, assessment_id, document_id, line_item_index, purchase_description,
                    predicted_category, model_cls_confidence, human_category, human_cls_status,
                    predicted_matching_status, human_matching_status, override_reason, reviewer_comments,
                    reviewer_id, second_reviewer_id, second_human_category, second_human_matching_status,
                    disagreement_flag, adjudication_status, adjudicated_category, adjudicated_matching_status,
                    adjudicator_id, adjudication_notes, dataset_version, is_synthetic_demo, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    ann["annotation_id"],
                    ann["assessment_id"],
                    ann["document_id"],
                    int(ann.get("line_item_index", 0)),
                    ann["purchase_description"],
                    ann.get("predicted_category"),
                    ann.get("model_cls_confidence"),
                    ann.get("human_category"),
                    ann.get("human_cls_status", "CONFIRMED"),
                    ann.get("predicted_matching_status"),
                    ann.get("human_matching_status"),
                    ann.get("override_reason"),
                    ann.get("reviewer_comments"),
                    ann["reviewer_id"],
                    ann.get("second_reviewer_id"),
                    ann.get("second_human_category"),
                    ann.get("second_human_matching_status"),
                    1 if ann.get("disagreement_flag") else 0,
                    ann.get("adjudication_status", "PENDING"),
                    ann.get("adjudicated_category"),
                    ann.get("adjudicated_matching_status"),
                    ann.get("adjudicator_id"),
                    ann.get("adjudication_notes"),
                    ann.get("dataset_version", "pilot-v1.0"),
                    1 if ann.get("is_synthetic_demo", True) else 0,
                    ann["created_at"],
                    ann["updated_at"],
                ),
            )
        return ann

    def list_annotations(self) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute("SELECT * FROM annotation_records ORDER BY updated_at DESC").fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["disagreement_flag"] = bool(d["disagreement_flag"])
                d["is_synthetic_demo"] = bool(d["is_synthetic_demo"])
                out.append(d)
            return out

    def get_annotation(self, annotation_id: str) -> Optional[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            r = conn.execute("SELECT * FROM annotation_records WHERE annotation_id = ?", (annotation_id,)).fetchone()
            if not r:
                return None
            d = dict(r)
            d["disagreement_flag"] = bool(d["disagreement_flag"])
            d["is_synthetic_demo"] = bool(d["is_synthetic_demo"])
            return d

    @staticmethod
    def _row_to_event(row: sqlite3.Row) -> Dict[str, Any]:
        d = dict(row)
        raw_details = d.pop("details_json", None)
        d["details"] = json.loads(raw_details) if raw_details else {}
        d["is_internal_only"] = bool(d.get("is_internal_only", 0))
        return d

    @staticmethod
    def _row_to_notification(row: sqlite3.Row) -> Dict[str, Any]:
        d = dict(row)
        d["is_read"] = bool(d.get("is_read", 0))
        return d

    @staticmethod
    def _build_notification_filter(
        recipient_role: str,
        recipient_user_id: Optional[str] = None,
        beneficiary_ref_id: Optional[str] = None,
        unread_only: bool = False,
    ) -> tuple[str, List[Any]]:
        clauses: List[str] = []
        params: List[Any] = []
        if recipient_role == "BENEFICIARY":
            ben_id = beneficiary_ref_id or recipient_user_id or ""
            clauses.append("recipient_role = ?")
            params.append("BENEFICIARY")
            clauses.append("(beneficiary_ref_id = ? OR recipient_user_id = ?)")
            params.extend([ben_id, ben_id])
        elif recipient_role == "ADJUDICATOR":
            clauses.append("recipient_role IN ('ADJUDICATOR', 'OFFICIAL')")
            if recipient_user_id:
                clauses.append("(recipient_user_id IS NULL OR recipient_user_id = ?)")
                params.append(recipient_user_id)
        else:
            clauses.append("recipient_role = ?")
            params.append(recipient_role)
            if recipient_user_id:
                clauses.append("(recipient_user_id IS NULL OR recipient_user_id = ?)")
                params.append(recipient_user_id)
        if unread_only:
            clauses.append("is_read = 0")
        return " AND ".join(clauses), params

    def add_document_event(self, event: Dict[str, Any]) -> Dict[str, Any]:
        details = event.get("details")
        details_json = json.dumps(details) if details else event.get("details_json")
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO document_events (
                    event_id, document_id, assessment_id, loan_id, beneficiary_ref_id,
                    event_type, stage, status, actor_id, actor_role, summary,
                    details_json, is_internal_only, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    event["event_id"],
                    event["document_id"],
                    event.get("assessment_id"),
                    event.get("loan_id"),
                    event["beneficiary_ref_id"],
                    event["event_type"],
                    event["stage"],
                    event["status"],
                    event["actor_id"],
                    event["actor_role"],
                    event["summary"],
                    details_json,
                    1 if event.get("is_internal_only") else 0,
                    event["created_at"],
                ),
            )
        return {
            "event_id": event["event_id"],
            "document_id": event["document_id"],
            "assessment_id": event.get("assessment_id"),
            "loan_id": event.get("loan_id"),
            "beneficiary_ref_id": event["beneficiary_ref_id"],
            "event_type": event["event_type"],
            "stage": event["stage"],
            "status": event["status"],
            "actor_id": event["actor_id"],
            "actor_role": event["actor_role"],
            "summary": event["summary"],
            "details": json.loads(details_json) if details_json else {},
            "is_internal_only": bool(event.get("is_internal_only")),
            "created_at": event["created_at"],
        }

    def list_document_events(self, document_id: str, include_internal: bool = True) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            q = "SELECT * FROM document_events WHERE document_id = ?"
            params: List[Any] = [document_id]
            if not include_internal:
                q += " AND is_internal_only = 0"
            q += " ORDER BY created_at ASC, rowid ASC"
            rows = conn.execute(q, params).fetchall()
            return [self._row_to_event(r) for r in rows]

    def create_notification(self, notif: Dict[str, Any]) -> Dict[str, Any]:
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO notifications (
                    notification_id, recipient_user_id, recipient_role, beneficiary_ref_id,
                    loan_id, document_id, assessment_id, event_type, severity,
                    title, message, action_url, is_read, read_at, read_by, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    notif["notification_id"],
                    notif.get("recipient_user_id"),
                    notif["recipient_role"],
                    notif.get("beneficiary_ref_id"),
                    notif.get("loan_id"),
                    notif.get("document_id"),
                    notif.get("assessment_id"),
                    notif["event_type"],
                    notif.get("severity", "INFO"),
                    notif["title"],
                    notif["message"],
                    notif.get("action_url"),
                    1 if notif.get("is_read") else 0,
                    notif.get("read_at"),
                    notif.get("read_by"),
                    notif["created_at"],
                ),
            )
            row = conn.execute(
                "SELECT * FROM notifications WHERE notification_id = ?",
                (notif["notification_id"],),
            ).fetchone()
            return self._row_to_notification(row)

    def get_notification(self, notification_id: str) -> Optional[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM notifications WHERE notification_id = ?",
                (notification_id,),
            ).fetchone()
            return self._row_to_notification(row) if row else None

    def list_notifications(
        self,
        recipient_role: str,
        recipient_user_id: Optional[str] = None,
        beneficiary_ref_id: Optional[str] = None,
        unread_only: bool = False,
        limit: int = 20,
        offset: int = 0,
    ) -> Dict[str, Any]:
        where_sql, params = self._build_notification_filter(
            recipient_role=recipient_role,
            recipient_user_id=recipient_user_id,
            beneficiary_ref_id=beneficiary_ref_id,
            unread_only=unread_only,
        )
        unread_where, unread_params = self._build_notification_filter(
            recipient_role=recipient_role,
            recipient_user_id=recipient_user_id,
            beneficiary_ref_id=beneficiary_ref_id,
            unread_only=True,
        )
        with self._lock, self._connect() as conn:
            total = conn.execute(f"SELECT COUNT(*) FROM notifications WHERE {where_sql}", params).fetchone()[0]
            unread_count = conn.execute(f"SELECT COUNT(*) FROM notifications WHERE {unread_where}", unread_params).fetchone()[0]
            rows = conn.execute(
                f"SELECT * FROM notifications WHERE {where_sql} ORDER BY created_at DESC, rowid DESC LIMIT ? OFFSET ?",
                [*params, limit, offset],
            ).fetchall()
            return {
                "total": int(total),
                "unread_count": int(unread_count),
                "items": [self._row_to_notification(r) for r in rows],
            }

    def count_unread_notifications(
        self,
        recipient_role: str,
        recipient_user_id: Optional[str] = None,
        beneficiary_ref_id: Optional[str] = None,
    ) -> int:
        where_sql, params = self._build_notification_filter(
            recipient_role=recipient_role,
            recipient_user_id=recipient_user_id,
            beneficiary_ref_id=beneficiary_ref_id,
            unread_only=True,
        )
        with self._lock, self._connect() as conn:
            cnt = conn.execute(f"SELECT COUNT(*) FROM notifications WHERE {where_sql}", params).fetchone()[0]
            return int(cnt)

    def mark_notification_read(
        self,
        notification_id: str,
        read_by: str,
        is_read: bool = True,
        read_at: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT 1 FROM notifications WHERE notification_id = ?", (notification_id,)).fetchone()
            if not row:
                return None
            if is_read:
                conn.execute(
                    "UPDATE notifications SET is_read = 1, read_at = ?, read_by = ? WHERE notification_id = ?",
                    (read_at, read_by, notification_id),
                )
            else:
                conn.execute(
                    "UPDATE notifications SET is_read = 0, read_at = NULL, read_by = NULL WHERE notification_id = ?",
                    (notification_id,),
                )
            updated = conn.execute("SELECT * FROM notifications WHERE notification_id = ?", (notification_id,)).fetchone()
            return self._row_to_notification(updated)

    def mark_all_notifications_read(
        self,
        recipient_role: str,
        read_by: str,
        recipient_user_id: Optional[str] = None,
        beneficiary_ref_id: Optional[str] = None,
        read_at: Optional[str] = None,
    ) -> int:
        where_sql, params = self._build_notification_filter(
            recipient_role=recipient_role,
            recipient_user_id=recipient_user_id,
            beneficiary_ref_id=beneficiary_ref_id,
            unread_only=True,
        )
        with self._lock, self._connect() as conn:
            cur = conn.execute(
                f"UPDATE notifications SET is_read = 1, read_at = ?, read_by = ? WHERE {where_sql}",
                [read_at, read_by, *params],
            )
            return int(cur.rowcount)

    def reset_demo_data(self) -> Dict[str, int]:
        """Delete ONLY fictional DEMO-% / is_demo=1 records; never touch non-demo data."""
        with self._lock, self._connect() as conn:
            demo_aids = [
                r[0]
                for r in conn.execute(
                    "SELECT assessment_id FROM assessments WHERE loan_id LIKE 'DEMO-%' OR beneficiary_ref_id LIKE 'DEMO-%'"
                ).fetchall()
            ]
            demo_dids = [
                r[0]
                for r in conn.execute(
                    "SELECT document_id FROM assessments WHERE loan_id LIKE 'DEMO-%' OR beneficiary_ref_id LIKE 'DEMO-%'"
                ).fetchall()
            ]
            if demo_aids:
                ph = ",".join("?" for _ in demo_aids)
                conn.execute(f"DELETE FROM human_reviews WHERE assessment_id IN ({ph})", demo_aids)
            if demo_dids:
                ph_d = ",".join("?" for _ in demo_dids)
                conn.execute(f"DELETE FROM duplicate_evidence WHERE document_id IN ({ph_d})", demo_dids)
            cur_a = conn.execute("DELETE FROM assessments WHERE loan_id LIKE 'DEMO-%' OR beneficiary_ref_id LIKE 'DEMO-%'")
            cur_p = conn.execute("DELETE FROM loan_projects WHERE is_demo = 1 OR loan_id LIKE 'DEMO-%'")
            cur_s = conn.execute("DELETE FROM evidence_submissions WHERE loan_id LIKE 'DEMO-%' OR beneficiary_ref_id LIKE 'DEMO-%'")
            cur_ann = conn.execute("DELETE FROM annotation_records WHERE is_synthetic_demo = 1")
            cur_evt = conn.execute(
                "DELETE FROM document_events WHERE loan_id LIKE 'DEMO-%' OR beneficiary_ref_id LIKE 'DEMO-%' OR document_id LIKE 'DEMO-%'"
            )
            cur_ntf = conn.execute(
                "DELETE FROM notifications WHERE loan_id LIKE 'DEMO-%' OR beneficiary_ref_id LIKE 'DEMO-%' OR recipient_user_id LIKE 'DEMO-%' OR document_id LIKE 'DEMO-%'"
            )
            return {
                "assessments_deleted": cur_a.rowcount,
                "projects_deleted": cur_p.rowcount,
                "submissions_deleted": cur_s.rowcount,
                "annotations_deleted": cur_ann.rowcount,
                "events_deleted": cur_evt.rowcount,
                "notifications_deleted": cur_ntf.rowcount,
            }

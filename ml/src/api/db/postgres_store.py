"""PostgreSQL (Cloud SQL) persistence layer implementing the exact SQLiteStore interface."""

import json
import threading
from typing import Any, Dict, List, Optional

from ml.src.duplicate_detection.candidate_retrieval import EvidenceRecord


class PostgresStore:
    def __init__(self, database_url: str):
        import psycopg
        from psycopg.rows import dict_row

        self._psycopg = psycopg
        self._dict_row = dict_row
        self.database_url = database_url
        self.db_path = "postgres://cloudsql"
        self._lock = threading.Lock()
        self._init_schema()

    def _connect(self):
        return self._psycopg.connect(self.database_url, row_factory=self._dict_row)

    def _init_schema(self) -> None:
        ddl = [
            """
            CREATE TABLE IF NOT EXISTS assessments (
                assessment_id TEXT PRIMARY KEY,
                loan_id TEXT NOT NULL,
                beneficiary_ref_id TEXT NOT NULL,
                document_id TEXT NOT NULL,
                assessment_timestamp TEXT NOT NULL,
                machine_assessment_json TEXT NOT NULL,
                final_decision TEXT NOT NULL DEFAULT 'PENDING'
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS human_reviews (
                id SERIAL PRIMARY KEY,
                assessment_id TEXT NOT NULL REFERENCES assessments(assessment_id),
                reviewer_id TEXT NOT NULL,
                decision TEXT NOT NULL,
                reason TEXT NOT NULL,
                reviewed_at TEXT NOT NULL
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS duplicate_evidence (
                document_id TEXT PRIMARY KEY,
                sha256 TEXT,
                image_hashes_json TEXT,
                ocr_text TEXT,
                fingerprint_json TEXT,
                beneficiary_id TEXT,
                submission_timestamp TEXT
            )
            """,
            "CREATE INDEX IF NOT EXISTS idx_dup_sha256 ON duplicate_evidence(sha256)",
            """
            CREATE TABLE IF NOT EXISTS loan_projects (
                loan_id TEXT PRIMARY KEY,
                beneficiary_ref_id TEXT NOT NULL,
                approved_activity TEXT NOT NULL,
                sanctioned_amount DOUBLE PRECISION NOT NULL,
                disbursed_amount DOUBLE PRECISION,
                approved_plan_json TEXT NOT NULL,
                is_demo INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL
            )
            """,
            """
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
            )
            """,
            "CREATE INDEX IF NOT EXISTS idx_sub_doc ON evidence_submissions(document_id)",
            """
            CREATE TABLE IF NOT EXISTS annotation_records (
                annotation_id TEXT PRIMARY KEY,
                assessment_id TEXT NOT NULL,
                document_id TEXT NOT NULL,
                line_item_index INTEGER NOT NULL DEFAULT 0,
                purchase_description TEXT NOT NULL,
                predicted_category TEXT,
                model_cls_confidence DOUBLE PRECISION,
                human_category TEXT,
                human_cls_status TEXT NOT NULL DEFAULT 'CONFIRMED',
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
            )
            """,
            """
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
            )
            """,
            "CREATE INDEX IF NOT EXISTS idx_insp_assess ON field_inspections(assessment_id)",
        ]
        with self._lock, self._connect() as conn:
            with conn.cursor() as cur:
                for stmt in ddl:
                    cur.execute(stmt)
            conn.commit()

    def save_assessment(self, assessment: Dict[str, Any]) -> None:
        with self._lock, self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO assessments (
                        assessment_id, loan_id, beneficiary_ref_id, document_id,
                        assessment_timestamp, machine_assessment_json, final_decision
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s)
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
            conn.commit()

    def get_assessment(self, assessment_id: str) -> Optional[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT machine_assessment_json, final_decision FROM assessments WHERE assessment_id = %s",
                    (assessment_id,),
                )
                row = cur.fetchone()
                if not row:
                    return None
                obj = json.loads(row["machine_assessment_json"])
                cur.execute(
                    "SELECT reviewer_id, decision, reason, reviewed_at AS timestamp FROM human_reviews WHERE assessment_id = %s ORDER BY id ASC",
                    (assessment_id,),
                )
                reviews = cur.fetchall()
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
            with conn.cursor() as cur:
                cur.execute("SELECT 1 FROM assessments WHERE assessment_id = %s", (assessment_id,))
                if not cur.fetchone():
                    return None
                cur.execute(
                    "INSERT INTO human_reviews (assessment_id, reviewer_id, decision, reason, reviewed_at) VALUES (%s, %s, %s, %s, %s)",
                    (assessment_id, reviewer_id, decision, reason, reviewed_at),
                )
                cur.execute(
                    "UPDATE assessments SET final_decision = %s WHERE assessment_id = %s",
                    (decision, assessment_id),
                )
            conn.commit()
        return self.get_assessment(assessment_id)

    def save_duplicate_record(self, rec: EvidenceRecord) -> None:
        with self._lock, self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO duplicate_evidence (
                        document_id, sha256, image_hashes_json, ocr_text,
                        fingerprint_json, beneficiary_id, submission_timestamp
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (document_id) DO NOTHING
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
            conn.commit()

    def load_all_duplicate_records(self) -> List[EvidenceRecord]:
        with self._lock, self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT * FROM duplicate_evidence")
                rows = cur.fetchall()
            return [
                EvidenceRecord(
                    document_id=r["document_id"],
                    sha256=r["sha256"] or "",
                    image_hashes=json.loads(r["image_hashes_json"]) if r["image_hashes_json"] else None,
                    ocr_text=r["ocr_text"] or "",
                    fingerprint=json.loads(r["fingerprint_json"]) if r["fingerprint_json"] else {},
                    beneficiary_id=r["beneficiary_id"] or "",
                    submission_timestamp=r["submission_timestamp"] or "",
                )
                for r in rows
            ]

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
            with conn.cursor() as cur:
                cur.execute("SELECT machine_assessment_json, final_decision FROM assessments ORDER BY assessment_timestamp DESC")
                rows = cur.fetchall()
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
                if search and search.lower() not in json.dumps(obj).lower():
                    continue
                items.append(obj)
            return {"total": len(items), "items": items[offset : offset + limit]}

    def upsert_project(self, proj: Dict[str, Any]) -> None:
        with self._lock, self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO loan_projects (
                        loan_id, beneficiary_ref_id, approved_activity, sanctioned_amount,
                        disbursed_amount, approved_plan_json, is_demo, created_at
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (loan_id) DO UPDATE SET
                        beneficiary_ref_id = EXCLUDED.beneficiary_ref_id,
                        approved_activity = EXCLUDED.approved_activity,
                        sanctioned_amount = EXCLUDED.sanctioned_amount,
                        disbursed_amount = EXCLUDED.disbursed_amount,
                        approved_plan_json = EXCLUDED.approved_plan_json,
                        is_demo = EXCLUDED.is_demo,
                        created_at = EXCLUDED.created_at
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
            conn.commit()

    def list_projects(self, beneficiary_ref_id: Optional[str] = None) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            with conn.cursor() as cur:
                if beneficiary_ref_id:
                    cur.execute("SELECT * FROM loan_projects WHERE beneficiary_ref_id = %s", (beneficiary_ref_id,))
                else:
                    cur.execute("SELECT * FROM loan_projects ORDER BY created_at DESC")
                rows = cur.fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["approved_plan"] = json.loads(d.pop("approved_plan_json"))
                d["is_demo"] = bool(d["is_demo"])
                out.append(d)
            return out

    def save_submission(self, sub: Dict[str, Any]) -> None:
        with self._lock, self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO evidence_submissions (
                        submission_id, document_id, assessment_id, loan_id, beneficiary_ref_id,
                        parent_submission_id, submission_type, file_path, filename, mime_type, notes, submitted_at
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (submission_id) DO UPDATE SET
                        assessment_id = EXCLUDED.assessment_id,
                        file_path = EXCLUDED.file_path,
                        notes = EXCLUDED.notes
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
            conn.commit()

    def list_submissions(self, loan_id: Optional[str] = None, document_id: Optional[str] = None) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            q = "SELECT * FROM evidence_submissions WHERE 1=1"
            params: List[Any] = []
            if loan_id:
                q += " AND loan_id = %s"
                params.append(loan_id)
            if document_id:
                q += " AND document_id = %s"
                params.append(document_id)
            q += " ORDER BY submitted_at DESC"
            with conn.cursor() as cur:
                cur.execute(q, params)
                return [dict(r) for r in cur.fetchall()]

    def save_field_inspection(self, rec: Dict[str, Any]) -> Dict[str, Any]:
        with self._lock, self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO field_inspections (
                        inspection_id, assessment_id, loan_id, inspector_id,
                        district_block, gps_coordinates, asset_present, serial_matches,
                        premises_active, site_photo_doc_id, notes, inspected_at
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (inspection_id) DO UPDATE SET
                        district_block = EXCLUDED.district_block,
                        gps_coordinates = EXCLUDED.gps_coordinates,
                        asset_present = EXCLUDED.asset_present,
                        serial_matches = EXCLUDED.serial_matches,
                        premises_active = EXCLUDED.premises_active,
                        site_photo_doc_id = EXCLUDED.site_photo_doc_id,
                        notes = EXCLUDED.notes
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
            conn.commit()
        return rec

    def list_field_inspections(self, assessment_id: str) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT * FROM field_inspections WHERE assessment_id = %s ORDER BY inspected_at DESC",
                    (assessment_id,),
                )
                out = []
                for r in cur.fetchall():
                    d = dict(r)
                    d["asset_present"] = bool(d.get("asset_present"))
                    d["serial_matches"] = bool(d.get("serial_matches"))
                    d["premises_active"] = bool(d.get("premises_active"))
                    out.append(d)
                return out

    def save_annotation(self, ann: Dict[str, Any]) -> Dict[str, Any]:
        with self._lock, self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO annotation_records (
                        annotation_id, assessment_id, document_id, line_item_index, purchase_description,
                        predicted_category, model_cls_confidence, human_category, human_cls_status,
                        predicted_matching_status, human_matching_status, override_reason, reviewer_comments,
                        reviewer_id, second_reviewer_id, second_human_category, second_human_matching_status,
                        disagreement_flag, adjudication_status, adjudicated_category, adjudicated_matching_status,
                        adjudicator_id, adjudication_notes, dataset_version, is_synthetic_demo, created_at, updated_at
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (annotation_id) DO UPDATE SET
                        second_reviewer_id = EXCLUDED.second_reviewer_id,
                        second_human_category = EXCLUDED.second_human_category,
                        second_human_matching_status = EXCLUDED.second_human_matching_status,
                        disagreement_flag = EXCLUDED.disagreement_flag,
                        adjudication_status = EXCLUDED.adjudication_status,
                        adjudicated_category = EXCLUDED.adjudicated_category,
                        adjudicated_matching_status = EXCLUDED.adjudicated_matching_status,
                        adjudicator_id = EXCLUDED.adjudicator_id,
                        adjudication_notes = EXCLUDED.adjudication_notes,
                        updated_at = EXCLUDED.updated_at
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
            conn.commit()
        return ann

    def list_annotations(self) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT * FROM annotation_records ORDER BY updated_at DESC")
                rows = cur.fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["disagreement_flag"] = bool(d["disagreement_flag"])
                d["is_synthetic_demo"] = bool(d["is_synthetic_demo"])
                out.append(d)
            return out

    def get_annotation(self, annotation_id: str) -> Optional[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT * FROM annotation_records WHERE annotation_id = %s", (annotation_id,))
                r = cur.fetchone()
            if not r:
                return None
            d = dict(r)
            d["disagreement_flag"] = bool(d["disagreement_flag"])
            d["is_synthetic_demo"] = bool(d["is_synthetic_demo"])
            return d

    def reset_demo_data(self) -> Dict[str, int]:
        """Delete ONLY fictional DEMO-% / is_demo=1 records; never touch non-demo data."""
        with self._lock, self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT assessment_id, document_id FROM assessments WHERE loan_id LIKE 'DEMO-%%' OR beneficiary_ref_id LIKE 'DEMO-%%'"
                )
                rows = cur.fetchall()
                demo_aids = [r["assessment_id"] for r in rows]
                demo_dids = [r["document_id"] for r in rows]
                if demo_aids:
                    cur.execute("DELETE FROM human_reviews WHERE assessment_id = ANY(%s)", (demo_aids,))
                if demo_dids:
                    cur.execute("DELETE FROM duplicate_evidence WHERE document_id = ANY(%s)", (demo_dids,))
                cur.execute("DELETE FROM assessments WHERE loan_id LIKE 'DEMO-%%' OR beneficiary_ref_id LIKE 'DEMO-%%'")
                a_cnt = cur.rowcount
                cur.execute("DELETE FROM loan_projects WHERE is_demo = 1 OR loan_id LIKE 'DEMO-%%'")
                p_cnt = cur.rowcount
                cur.execute("DELETE FROM evidence_submissions WHERE loan_id LIKE 'DEMO-%%' OR beneficiary_ref_id LIKE 'DEMO-%%'")
                s_cnt = cur.rowcount
                cur.execute("DELETE FROM annotation_records WHERE is_synthetic_demo = 1")
                ann_cnt = cur.rowcount
            conn.commit()
            return {
                "assessments_deleted": a_cnt,
                "projects_deleted": p_cnt,
                "submissions_deleted": s_cnt,
                "annotations_deleted": ann_cnt,
            }

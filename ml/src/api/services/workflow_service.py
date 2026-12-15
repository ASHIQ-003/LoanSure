
"""Workflow event timeline and persistent notification orchestration service."""

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from ml.src.api.dependencies.auth import ActorContext


def sanitize_assessment_for_beneficiary(assessment: Dict[str, Any]) -> Dict[str, Any]:
    """Remove internal triage priorities, duplicate signals, and ML internals for beneficiaries."""
    out = dict(assessment)
    out.pop("priority", None)
    out.pop("duplicate_signals", None)
    out.pop("signals", None)
    out.pop("reasons", None)
    out.pop("verification_result", None)
    out["beneficiary_notice"] = (
        "Submitted for verification. Official review determines final eligibility."
    )
    return out


class WorkflowTrackingService:
    """Coordinates append-only document processing events and role-scoped notifications."""

    def __init__(self, store: Any):
        self.store = store

    @staticmethod
    def _now_iso() -> str:
        return datetime.now(timezone.utc).isoformat()

    def record_event(
        self,
        *,
        document_id: str,
        beneficiary_ref_id: str,
        event_type: str,
        stage: str,
        status: str,
        actor_id: str,
        actor_role: str,
        summary: str,
        loan_id: Optional[str] = None,
        assessment_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        is_internal_only: bool = False,
    ) -> Dict[str, Any]:
        return self.store.add_document_event({
            "event_id": f"EVT-{uuid.uuid4().hex[:10].upper()}",
            "document_id": document_id,
            "assessment_id": assessment_id,
            "loan_id": loan_id,
            "beneficiary_ref_id": beneficiary_ref_id,
            "event_type": event_type,
            "stage": stage,
            "status": status,
            "actor_id": actor_id,
            "actor_role": actor_role,
            "summary": summary,
            "details": details or {},
            "is_internal_only": is_internal_only,
            "created_at": self._now_iso(),
        })

    def notify(
        self,
        *,
        recipient_role: str,
        event_type: str,
        title: str,
        message: str,
        severity: str = "INFO",
        recipient_user_id: Optional[str] = None,
        beneficiary_ref_id: Optional[str] = None,
        loan_id: Optional[str] = None,
        document_id: Optional[str] = None,
        assessment_id: Optional[str] = None,
        action_url: Optional[str] = None,
    ) -> Dict[str, Any]:
        return self.store.create_notification({
            "notification_id": f"NTF-{uuid.uuid4().hex[:10].upper()}",
            "recipient_user_id": recipient_user_id,
            "recipient_role": recipient_role,
            "beneficiary_ref_id": beneficiary_ref_id,
            "loan_id": loan_id,
            "document_id": document_id,
            "assessment_id": assessment_id,
            "event_type": event_type,
            "severity": severity,
            "title": title,
            "message": message,
            "action_url": action_url,
            "is_read": False,
            "read_at": None,
            "read_by": None,
            "created_at": self._now_iso(),
        })

    def on_document_validated(
        self,
        *,
        document_id: str,
        loan_id: str,
        beneficiary_ref_id: str,
        filename: str,
        content_type: str,
        actor: Optional[ActorContext] = None,
    ) -> None:
        self.record_event(
            document_id=document_id,
            loan_id=loan_id,
            beneficiary_ref_id=beneficiary_ref_id,
            event_type="UPLOAD_VALIDATED",
            stage="INGESTION",
            status="SUCCESS",
            actor_id=actor.actor_id if actor else beneficiary_ref_id,
            actor_role=actor.role if actor else "BENEFICIARY",
            summary=f"Document '{filename}' validated ({content_type}) and queued for OCR.",
            details={"filename": filename, "mime_type": content_type},
        )

    def on_ocr_completed(
        self,
        *,
        document_id: str,
        loan_id: str,
        beneficiary_ref_id: str,
        ocr_confidence: float,
        line_item_count: int,
        latency_ms: float,
    ) -> None:
        self.record_event(
            document_id=document_id,
            loan_id=loan_id,
            beneficiary_ref_id=beneficiary_ref_id,
            event_type="OCR_COMPLETED",
            stage="OCR",
            status="SUCCESS" if ocr_confidence >= 0.6 else "WARNING",
            actor_id="SYSTEM",
            actor_role="SYSTEM",
            summary=f"OCR extracted {line_item_count} line item(s) (confidence: {ocr_confidence:.2f}).",
            details={
                "ocr_confidence": ocr_confidence,
                "line_item_count": line_item_count,
                "latency_ms": latency_ms,
            },
        )

    def on_ocr_failed(
        self,
        *,
        document_id: str,
        loan_id: str,
        beneficiary_ref_id: str,
        error_type: str,
    ) -> None:
        self.record_event(
            document_id=document_id,
            loan_id=loan_id,
            beneficiary_ref_id=beneficiary_ref_id,
            event_type="OCR_FAILED",
            stage="OCR",
            status="FAILED",
            actor_id="SYSTEM",
            actor_role="SYSTEM",
            summary="Document text extraction failed. Please upload a clearer image or PDF.",
            details={"error_type": error_type},
        )

        self.notify(
            recipient_role="BENEFICIARY",
            recipient_user_id=beneficiary_ref_id,
            beneficiary_ref_id=beneficiary_ref_id,
            loan_id=loan_id,
            document_id=document_id,
            event_type="OCR_PROCESSING_FAILED",
            severity="ACTION_REQUIRED",
            title="Document Processing Failed",
            message=f"We could not read document {document_id}. Please re-upload a clearer copy.",
            action_url="/beneficiary",
        )

        self.notify(
            recipient_role="OFFICIAL",
            beneficiary_ref_id=beneficiary_ref_id,
            loan_id=loan_id,
            document_id=document_id,
            event_type="OCR_PROCESSING_FAILED",
            severity="WARNING",
            title="OCR Processing Failure",
            message=f"Automated extraction failed for {document_id} (loan {loan_id}).",
            action_url="/official",
        )

    def on_assessment_created(
        self,
        assessment: Dict[str, Any],
        source: str = "UPLOAD",
    ) -> None:
        aid = assessment["assessment_id"]
        doc_id = assessment["document_id"]
        loan_id = assessment["loan_id"]
        ben_id = assessment["beneficiary_ref_id"]

        # Record assessment creation in the workflow timeline.
        self.record_event(
            document_id=doc_id,
            assessment_id=aid,
            loan_id=loan_id,
            beneficiary_ref_id=ben_id,
            event_type="ASSESSMENT_CREATED",
            stage="ML_PIPELINE",
            status="INFO",
            actor_id="SYSTEM",
            actor_role="SYSTEM",
            summary="Submitted for verification. Official review determines final eligibility.",
            details={
                "assessment_id": aid,
                "source": source,
            },
            is_internal_only=False,
        )

        # Record internal ML signals for official review.
        self.record_event(
            document_id=doc_id,
            assessment_id=aid,
            loan_id=loan_id,
            beneficiary_ref_id=ben_id,
            event_type="ML_SIGNALS_RECORDED",
            stage="ML_PIPELINE",
            status=(
                "WARNING"
                if assessment.get("priority") == "PRIORITY_1"
                else "INFO"
            ),
            actor_id="SYSTEM",
            actor_role="SYSTEM",
            summary=(
                f"Review triage status {assessment.get('review_status')} "
                f"({assessment.get('priority')})."
            ),
            details={
                "priority": assessment.get("priority"),
                "review_status": assessment.get("review_status"),
                "review_flags": assessment.get("review_flags") or [],
            },
            is_internal_only=True,
        )

        # Notify officials about the new submission.
        self.notify(
            recipient_role="OFFICIAL",
            beneficiary_ref_id=ben_id,
            loan_id=loan_id,
            document_id=doc_id,
            assessment_id=aid,
            event_type="NEW_SUBMISSION",
            severity=(
                "ACTION_REQUIRED"
                if assessment.get("priority") == "PRIORITY_1"
                else "INFO"
            ),
            title="New Evidence Ready for Review",
            message=(
                f"Document {doc_id} for {ben_id} ({loan_id}) "
                "is ready for official verification."
            ),
            action_url=f"/official/assessments/{aid}",
        )

        # Notify the beneficiary that the submission was received.
        self.notify(
            recipient_role="BENEFICIARY",
            recipient_user_id=ben_id,
            beneficiary_ref_id=ben_id,
            loan_id=loan_id,
            document_id=doc_id,
            assessment_id=aid,
            event_type="SUBMISSION_RECEIVED",
            severity="INFO",
            title="Document Submitted Successfully",
            message=(
                f"Your document {doc_id} has been submitted "
                "and is awaiting official verification."
            ),
            action_url="/beneficiary",
        )

    def on_human_decision_recorded(
        self,
        *,
        assessment: Dict[str, Any],
        reviewer_id: str,
        decision: str,
        reason: str,
        actor_role: str = "OFFICIAL",
    ) -> None:
        aid = assessment["assessment_id"]
        doc_id = assessment["document_id"]
        loan_id = assessment["loan_id"]
        ben_id = assessment["beneficiary_ref_id"]

        self.record_event(
            document_id=doc_id,
            assessment_id=aid,
            loan_id=loan_id,
            beneficiary_ref_id=ben_id,
            event_type="HUMAN_DECISION_RECORDED",
            stage="HUMAN_REVIEW",
            status="SUCCESS" if decision == "VERIFIED" else "WARNING",
            actor_id=reviewer_id,
            actor_role=actor_role,
            summary=f"Official decision recorded: {decision.replace('_', ' ')}.",
            details={"decision": decision, "reason": reason},
        )

        is_info_req = decision == "ADDITIONAL_INFORMATION_REQUESTED"

        self.notify(
            recipient_role="BENEFICIARY",
            recipient_user_id=ben_id,
            beneficiary_ref_id=ben_id,
            loan_id=loan_id,
            document_id=doc_id,
            assessment_id=aid,
            event_type=(
                "ADDITIONAL_INFO_REQUESTED"
                if is_info_req
                else "DECISION_RECORDED"
            ),
            severity="ACTION_REQUIRED" if is_info_req else "INFO",
            title=(
                "Additional Information Requested"
                if is_info_req
                else "Verification Decision Updated"
            ),
            message=(
                f"Additional documentation or clarification was requested for {doc_id}: {reason}"
                if is_info_req
                else f"Status for {doc_id} updated to {decision.replace('_', ' ')}."
            ),
            action_url="/beneficiary",
        )

    def on_beneficiary_response_submitted(
        self,
        *,
        submission: Dict[str, Any],
        actor_id: str,
        parent_document_id: Optional[str] = None,
    ) -> None:
        target_doc_id = parent_document_id or submission["document_id"]
        loan_id = submission["loan_id"]
        ben_id = submission["beneficiary_ref_id"]
        sub_type = submission.get("submission_type", "RESUBMISSION")

        self.record_event(
            document_id=target_doc_id,
            loan_id=loan_id,
            beneficiary_ref_id=ben_id,
            event_type="BENEFICIARY_RESPONSE_SUBMITTED",
            stage="RESUBMISSION",
            status="INFO",
            actor_id=actor_id,
            actor_role="BENEFICIARY",
            summary=f"Beneficiary submitted {sub_type.replace('_', ' ').lower()} response.",
            details={
                "submission_id": submission["submission_id"],
                "response_document_id": submission["document_id"],
                "submission_type": sub_type,
                "has_file": bool(submission.get("file_path")),
            },
        )

        self.notify(
            recipient_role="OFFICIAL",
            beneficiary_ref_id=ben_id,
            loan_id=loan_id,
            document_id=target_doc_id,
            event_type="BENEFICIARY_RESPONSE_RECEIVED",
            severity="ACTION_REQUIRED",
            title="Beneficiary Response Received",
            message=(
                f"{ben_id} submitted a {sub_type.replace('_', ' ').lower()} "
                f"for {target_doc_id} ({loan_id})."
            ),
            action_url="/official",
        )

    def on_annotation_disagreement(
        self,
        *,
        annotation: Dict[str, Any],
        second_reviewer_id: str,
    ) -> None:
        self.notify(
            recipient_role="ADJUDICATOR",
            document_id=annotation.get("document_id"),
            assessment_id=annotation.get("assessment_id"),
            event_type="ANNOTATION_DISAGREEMENT",
            severity="ACTION_REQUIRED",
            title="Annotation Disagreement Requires Adjudication",
            message=(
                f"Reviewer {second_reviewer_id} flagged a disagreement "
                f"on {annotation['annotation_id']}."
            ),
            action_url="/annotations",
        )

    def get_document_timeline(
        self,
        document_id: str,
        include_internal: bool = True,
    ) -> Optional[Dict[str, Any]]:
        events = self.store.list_document_events(
            document_id,
            include_internal=include_internal,
        )

        if events:
            last = events[-1]
            return {
                "document_id": document_id,
                "loan_id": last.get("loan_id"),
                "beneficiary_ref_id": last["beneficiary_ref_id"],
                "current_stage": last["stage"],
                "events": events,
            }

        # Fallback synthesis for legacy records created before document_events existed.
        assessments = [
            a
            for a in self.store.list_assessments(limit=500, offset=0)["items"]
            if a.get("document_id") == document_id
        ]
        submissions = self.store.list_submissions(document_id=document_id)

        if not assessments and not submissions:
            return None

        synthesized: List[Dict[str, Any]] = []
        loan_id = None
        ben_id = "UNKNOWN"

        for s in sorted(
            submissions,
            key=lambda x: x.get("submitted_at", ""),
        ):
            loan_id = loan_id or s.get("loan_id")
            ben_id = s.get("beneficiary_ref_id") or ben_id

            synthesized.append({
                "event_id": f"LEGACY-{s['submission_id']}",
                "document_id": document_id,
                "assessment_id": s.get("assessment_id"),
                "loan_id": s.get("loan_id"),
                "beneficiary_ref_id": ben_id,
                "event_type": "UPLOAD_VALIDATED",
                "stage": "INGESTION",
                "status": "SUCCESS",
                "actor_id": ben_id,
                "actor_role": "BENEFICIARY",
                "summary": f"Submission {s['submission_id']} recorded.",
                "details": {"filename": s.get("filename")},
                "created_at": s.get("submitted_at") or "",
            })

        for a in assessments:
            loan_id = loan_id or a.get("loan_id")
            ben_id = a.get("beneficiary_ref_id") or ben_id

            synthesized.append({
                "event_id": f"LEGACY-{a['assessment_id']}",
                "document_id": document_id,
                "assessment_id": a["assessment_id"],
                "loan_id": a.get("loan_id"),
                "beneficiary_ref_id": ben_id,
                "event_type": "ASSESSMENT_CREATED",
                "stage": "ML_PIPELINE",
                "status": "INFO",
                "actor_id": "SYSTEM",
                "actor_role": "SYSTEM",
                "summary": (
                    "Submitted for verification. Official review determines final eligibility."
                ),
                "details": {"assessment_id": a["assessment_id"]},
                "created_at": a.get("assessment_timestamp") or "",
            })

            full = self.store.get_assessment(a["assessment_id"]) or {}

            for idx, h in enumerate(full.get("human_reviewer_history") or []):
                synthesized.append({
                    "event_id": f"LEGACY-REV-{a['assessment_id']}-{idx}",
                    "document_id": document_id,
                    "assessment_id": a["assessment_id"],
                    "loan_id": a.get("loan_id"),
                    "beneficiary_ref_id": ben_id,
                    "event_type": "HUMAN_DECISION_RECORDED",
                    "stage": "HUMAN_REVIEW",
                    "status": (
                        "SUCCESS"
                        if h.get("decision") == "VERIFIED"
                        else "WARNING"
                    ),
                    "actor_id": h.get("reviewer_id") or "OFFICIAL",
                    "actor_role": "OFFICIAL",
                    "summary": (
                        f"Official decision recorded: "
                        f"{str(h.get('decision', '')).replace('_', ' ')}."
                    ),
                    "details": {
                        "decision": h.get("decision"),
                        "reason": h.get("reason"),
                    },
                    "created_at": h.get("timestamp") or "",
                })

        synthesized.sort(key=lambda e: e["created_at"])

        return {
            "document_id": document_id,
            "loan_id": loan_id,
            "beneficiary_ref_id": ben_id,
            "current_stage": (
                synthesized[-1]["stage"] if synthesized else "INGESTION"
            ),
            "events": synthesized,
        }

    @staticmethod
    def can_access_notification(
        actor: ActorContext,
        notif: Dict[str, Any],
    ) -> bool:
        if actor.is_beneficiary:
            return notif.get("recipient_role") == "BENEFICIARY" and (
                notif.get("beneficiary_ref_id") == actor.beneficiary_ref_id
                or notif.get("recipient_user_id") == actor.beneficiary_ref_id
            )

        if actor.role == "ADJUDICATOR":
            return notif.get("recipient_role") in ("ADJUDICATOR", "OFFICIAL")

        return notif.get("recipient_role") == "OFFICIAL" and (
            not notif.get("recipient_user_id")
            or notif.get("recipient_user_id") == actor.actor_id
        )

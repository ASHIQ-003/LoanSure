"""Pre-extracted assessment & human-review decision routes."""

from datetime import datetime, timezone
import uuid
from fastapi import APIRouter, Depends, HTTPException, Request

from ml.src.api.dependencies.auth import require_reviewer_auth
from ml.src.api.schemas.requests import AssessmentRequest, FieldInspectionRequest, HumanReviewDecisionRequest
from ml.src.api.schemas.responses import AssessmentResponse

router = APIRouter(prefix="/v1/assessments", tags=["Assessments"])


@router.post("", response_model=AssessmentResponse, summary="Assess pre-extracted invoice & line items")
def create_assessment(
    req: AssessmentRequest,
    request: Request,
    _auth: str = Depends(require_reviewer_auth),
):
    svcs = request.app.state.services
    line_items = [li.model_dump() for li in req.line_items]
    cls_results = svcs["classification"].classify_items(line_items, default_ocr_conf=req.ocr_confidence)
    dup_result = svcs["duplicate"].check(
        document_id=req.document_id,
        file_path=None,
        ocr_text=req.ocr_text,
        extracted_invoice=req.extracted_invoice,
        beneficiary_id=req.beneficiary_ref_id,
    )
    match_results = svcs["matching"].match_items(
        plan_dict=req.approved_plan.model_dump(),
        document_id=req.document_id,
        line_items=line_items,
        classifications=cls_results,
        duplicate_status=dup_result.get("status", "NO_MATCH_FOUND"),
        default_ocr_conf=req.ocr_confidence,
    )
    return svcs["review"].create_assessment(
        loan_id=req.loan_id,
        beneficiary_ref_id=req.beneficiary_ref_id,
        document_id=req.document_id,
        extraction=req.extracted_invoice,
        classifications=cls_results,
        matching_results=match_results,
        duplicate_result=dup_result,
        ocr_confidence=req.ocr_confidence,
    )


@router.get("/{assessment_id}", response_model=AssessmentResponse, summary="Retrieve stored assessment")
def get_assessment(
    assessment_id: str,
    request: Request,
    _auth: str = Depends(require_reviewer_auth),
):
    rec = request.app.state.services["review"].get_assessment(assessment_id)
    if rec is None:
        raise HTTPException(status_code=404, detail=f"Assessment '{assessment_id}' not found.")
    return rec


@router.post("/{assessment_id}/review", response_model=AssessmentResponse, summary="Record authorised human review decision")
def submit_human_review(
    assessment_id: str,
    body: HumanReviewDecisionRequest,
    request: Request,
    _auth: str = Depends(require_reviewer_auth),
):
    rec = request.app.state.services["review"].record_human_decision(
        assessment_id=assessment_id,
        reviewer_id=body.reviewer_id,
        decision=body.decision,
        reason=body.reason,
    )
    if rec is None:
        raise HTTPException(status_code=404, detail=f"Assessment '{assessment_id}' not found.")
    return rec


@router.get("/{assessment_id}/inspections", summary="List physical field inspections for an assessment")
def list_field_inspections(
    assessment_id: str,
    request: Request,
    _auth: str = Depends(require_reviewer_auth),
):
    store = request.app.state.services["store"]
    if store.get_assessment(assessment_id) is None:
        raise HTTPException(status_code=404, detail=f"Assessment '{assessment_id}' not found.")
    return {"inspections": store.list_field_inspections(assessment_id)}


@router.post("/{assessment_id}/inspections", summary="Record a structured physical field inspection report")
def create_field_inspection(
    assessment_id: str,
    body: FieldInspectionRequest,
    request: Request,
    _auth: str = Depends(require_reviewer_auth),
):
    store = request.app.state.services["store"]
    rec = store.get_assessment(assessment_id)
    if rec is None:
        raise HTTPException(status_code=404, detail=f"Assessment '{assessment_id}' not found.")
    inspection = {
        "inspection_id": f"INSP-{uuid.uuid4().hex[:8].upper()}",
        "assessment_id": assessment_id,
        "loan_id": rec["loan_id"],
        "inspector_id": body.inspector_id,
        "district_block": body.district_block,
        "gps_coordinates": body.gps_coordinates,
        "asset_present": body.asset_present,
        "serial_matches": body.serial_matches,
        "premises_active": body.premises_active,
        "site_photo_doc_id": body.site_photo_doc_id,
        "notes": body.notes,
        "inspected_at": datetime.now(timezone.utc).isoformat(),
    }
    return {"status": "RECORDED", "inspection": store.save_field_inspection(inspection)}

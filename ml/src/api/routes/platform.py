"""Platform routes for Official Dashboard, Beneficiary Portal, Gold Annotations & Demo Seeder."""

import csv
import io
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Literal, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse, Response
from pydantic import BaseModel, Field

from ml.src.api.dependencies.auth import require_reviewer_auth
from ml.src.api.services.extraction_service import validate_uploaded_file
from ml.src.api.services.gstin_service import verify_gstin

router = APIRouter(prefix="/v1", tags=["Platform"])


class AnnotationCreateIn(BaseModel):
    assessment_id: str
    document_id: str
    line_item_index: int = 0
    purchase_description: str
    predicted_category: Optional[str] = None
    model_cls_confidence: Optional[float] = None
    human_category: Optional[str] = None
    human_cls_status: Literal["CONFIRMED", "OVERRIDDEN", "AMBIGUOUS", "INSUFFICIENT_INFORMATION"] = "CONFIRMED"
    predicted_matching_status: Optional[str] = None
    human_matching_status: Literal["ALIGNED", "POSSIBLY_ALIGNED", "NOT_MATCHED_TO_PROVIDED_PLAN", "INSUFFICIENT_INFORMATION"]
    override_reason: Optional[str] = None
    reviewer_comments: Optional[str] = None
    reviewer_id: str = Field(..., min_length=2)
    is_synthetic_demo: bool = True


class SecondReviewIn(BaseModel):
    second_reviewer_id: str = Field(..., min_length=2)
    second_human_category: str
    second_human_matching_status: Literal["ALIGNED", "POSSIBLY_ALIGNED", "NOT_MATCHED_TO_PROVIDED_PLAN", "INSUFFICIENT_INFORMATION"]


class AdjudicationIn(BaseModel):
    adjudicator_id: str = Field(..., min_length=2)
    adjudicated_category: str
    adjudicated_matching_status: Literal["ALIGNED", "POSSIBLY_ALIGNED", "NOT_MATCHED_TO_PROVIDED_PLAN", "INSUFFICIENT_INFORMATION"]
    adjudication_notes: str = Field(..., min_length=3)


@router.get("/overview")
def get_overview(request: Request, _auth: str = Depends(require_reviewer_auth)):
    store = request.app.state.services["store"]
    projects = store.list_projects()
    all_a = store.list_assessments(limit=1000, offset=0)["items"]
    return {
        "total_registered_cases": len(projects),
        "total_assessments": len(all_a),
        "awaiting_review": sum(1 for a in all_a if a.get("final_decision") == "PENDING"),
        "additional_info_requests": sum(
            1 for a in all_a
            if a.get("final_decision") == "ADDITIONAL_INFORMATION_REQUESTED"
            or a.get("review_status") == "ADDITIONAL_INFORMATION_REQUIRED"
        ),
        "duplicate_reviews": sum(1 for a in all_a if "POSSIBLE_DUPLICATE_REVIEW" in (a.get("review_flags") or []) or a.get("review_status") == "POSSIBLE_DUPLICATE_REVIEW"),
        "purpose_mismatch_reviews": sum(1 for a in all_a if "PURPOSE_MISMATCH_REVIEW" in (a.get("review_flags") or []) or a.get("review_status") == "PURPOSE_MISMATCH_REVIEW"),
        "completed_human_reviews": sum(1 for a in all_a if a.get("final_decision") in ("VERIFIED", "REJECTED_AFTER_HUMAN_REVIEW", "ESCALATED")),
    }


@router.get("/assessments")
def list_assessments(
    request: Request,
    priority: Optional[str] = None,
    review_status: Optional[str] = None,
    final_decision: Optional[str] = None,
    loan_id: Optional[str] = None,
    beneficiary_ref_id: Optional[str] = None,
    search: Optional[str] = None,
    limit: int = Query(25, ge=1, le=200),
    offset: int = Query(0, ge=0),
    _auth: str = Depends(require_reviewer_auth),
):
    store = request.app.state.services["store"]
    return store.list_assessments(
        priority=priority,
        review_status=review_status,
        final_decision=final_decision,
        loan_id=loan_id,
        beneficiary_ref_id=beneficiary_ref_id,
        search=search,
        limit=limit,
        offset=offset,
    )


@router.get("/projects")
def list_projects(
    request: Request,
    beneficiary_ref_id: Optional[str] = None,
    _auth: str = Depends(require_reviewer_auth),
):
    store = request.app.state.services["store"]
    projects = store.list_projects(beneficiary_ref_id=beneficiary_ref_id)
    for p in projects:
        p["submissions"] = store.list_submissions(loan_id=p["loan_id"])
    return {"projects": projects}


@router.get("/projects/{loan_id}")
def get_project(loan_id: str, request: Request, _auth: str = Depends(require_reviewer_auth)):
    store = request.app.state.services["store"]
    projs = [p for p in store.list_projects() if p["loan_id"] == loan_id]
    if not projs:
        raise HTTPException(status_code=404, detail=f"Project '{loan_id}' not found.")
    proj = projs[0]
    proj["submissions"] = store.list_submissions(loan_id=loan_id)
    proj["assessments"] = store.list_assessments(loan_id=loan_id, limit=200)["items"]
    return proj


@router.get("/documents/{document_id}/file")
def get_document_file(document_id: str, request: Request, _auth: str = Depends(require_reviewer_auth)):
    svcs = request.app.state.services
    subs = svcs["store"].list_submissions(document_id=document_id)
    for s in subs:
        fp = s.get("file_path")
        if fp:
            data = svcs["storage"].read_file_bytes(fp)
            if data is not None:
                return Response(content=data, media_type=s.get("mime_type") or "application/octet-stream")
    raise HTTPException(status_code=404, detail=f"No stored file found for document '{document_id}'.")


@router.post("/submissions/respond")
async def respond_to_request(
    request: Request,
    loan_id: str = Form(...),
    beneficiary_ref_id: str = Form(...),
    parent_submission_id: str = Form(""),
    submission_type: Literal["RESUBMISSION", "ADDITIONAL_DOCUMENT", "EXPLANATION", "FIELD_INSPECTION_PHOTO"] = Form("RESUBMISSION"),
    notes: str = Form(""),
    file: Optional[UploadFile] = File(None),
    _auth: str = Depends(require_reviewer_auth),
):
    store = request.app.state.services["store"]
    sub_id = f"SUB-{uuid.uuid4().hex[:8].upper()}"
    doc_id = f"DOC-RESUB-{uuid.uuid4().hex[:6].upper()}"
    saved_path = None
    filename = None
    mime_type = None

    if file is not None:
        content = await file.read()
        try:
            tmp_path, _ = validate_uploaded_file(file.filename or "", content)
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))
        filename = Path(file.filename or "resubmission.bin").name
        mime_type = file.content_type or "application/octet-stream"
        saved_path = request.app.state.services["storage"].save_file(tmp_path, f"{doc_id}_{filename}", content_type=mime_type)
        Path(tmp_path).unlink(missing_ok=True)

    record = {
        "submission_id": sub_id,
        "document_id": doc_id,
        "assessment_id": None,
        "loan_id": loan_id,
        "beneficiary_ref_id": beneficiary_ref_id,
        "parent_submission_id": parent_submission_id or None,
        "submission_type": submission_type,
        "file_path": saved_path,
        "filename": filename,
        "mime_type": mime_type,
        "notes": notes,
        "submitted_at": datetime.now(timezone.utc).isoformat(),
    }
    store.save_submission(record)
    return {"status": "RECORDED", "submission": record}


@router.get("/annotations")
def list_annotations(request: Request, _auth: str = Depends(require_reviewer_auth)):
    store = request.app.state.services["store"]
    return {"annotations": store.list_annotations()}


@router.post("/annotations")
def create_annotation(body: AnnotationCreateIn, request: Request, _auth: str = Depends(require_reviewer_auth)):
    store = request.app.state.services["store"]
    if body.human_cls_status == "OVERRIDDEN" and not (body.override_reason or "").strip():
        raise HTTPException(status_code=422, detail="override_reason is required when overriding model category.")
    if body.predicted_matching_status and body.human_matching_status != body.predicted_matching_status and not (body.override_reason or "").strip():
        raise HTTPException(status_code=422, detail="override_reason is required when overriding model matching status.")

    now = datetime.now(timezone.utc).isoformat()
    ann = {
        "annotation_id": f"ANN-{uuid.uuid4().hex[:8].upper()}",
        **body.model_dump(),
        "second_reviewer_id": None,
        "second_human_category": None,
        "second_human_matching_status": None,
        "disagreement_flag": False,
        "adjudication_status": "PENDING",
        "adjudicated_category": None,
        "adjudicated_matching_status": None,
        "adjudicator_id": None,
        "adjudication_notes": None,
        "dataset_version": "pilot-v1.0",
        "created_at": now,
        "updated_at": now,
    }
    return store.save_annotation(ann)


@router.post("/annotations/{annotation_id}/second-review")
def second_review_annotation(annotation_id: str, body: SecondReviewIn, request: Request, _auth: str = Depends(require_reviewer_auth)):
    store = request.app.state.services["store"]
    ann = store.get_annotation(annotation_id)
    if not ann:
        raise HTTPException(status_code=404, detail="Annotation not found.")
    disagree = (
        body.second_human_category != ann.get("human_category")
        or body.second_human_matching_status != ann.get("human_matching_status")
    )
    ann["second_reviewer_id"] = body.second_reviewer_id
    ann["second_human_category"] = body.second_human_category
    ann["second_human_matching_status"] = body.second_human_matching_status
    ann["disagreement_flag"] = disagree
    ann["adjudication_status"] = "PENDING" if disagree else "AGREED"
    ann["updated_at"] = datetime.now(timezone.utc).isoformat()
    return store.save_annotation(ann)


@router.post("/annotations/{annotation_id}/adjudicate")
def adjudicate_annotation(annotation_id: str, body: AdjudicationIn, request: Request, _auth: str = Depends(require_reviewer_auth)):
    store = request.app.state.services["store"]
    ann = store.get_annotation(annotation_id)
    if not ann:
        raise HTTPException(status_code=404, detail="Annotation not found.")
    ann["adjudicator_id"] = body.adjudicator_id
    ann["adjudicated_category"] = body.adjudicated_category
    ann["adjudicated_matching_status"] = body.adjudicated_matching_status
    ann["adjudication_notes"] = body.adjudication_notes
    ann["adjudication_status"] = "ADJUDICATED"
    ann["updated_at"] = datetime.now(timezone.utc).isoformat()
    return store.save_annotation(ann)


@router.get("/annotations/export")
def export_annotations(
    request: Request,
    fmt: Literal["json", "csv"] = Query("json"),
    _auth: str = Depends(require_reviewer_auth),
):
    store = request.app.state.services["store"]
    anns = store.list_annotations()
    if fmt == "json":
        return JSONResponse(content={"dataset_version": "pilot-v1.0", "notice": "Includes is_synthetic_demo flag; synthetic items are never real beneficiary data.", "records": anns})
    buf = io.StringIO()
    if anns:
        w = csv.DictWriter(buf, fieldnames=list(anns[0].keys()))
        w.writeheader()
        w.writerows(anns)
    return PlainTextResponse(content=buf.getvalue(), media_type="text/csv")


@router.post("/demo/seed")
def seed_deterministic_demo(request: Request, _auth: str = Depends(require_reviewer_auth)):
    """Create deterministic fictional demo scenario for DEMO-BEN-001 (Tailoring business ₹1,00,000)."""
    svcs = request.app.state.services
    store = svcs["store"]
    now = datetime.now(timezone.utc).isoformat()

    plan = {
        "loan_id": "DEMO-LOAN-001",
        "approved_activity": "Tailoring business (SYNTHETIC DEMO DATA — NOT REAL BENEFICIARY RECORDS)",
        "overall_approved_budget": 100000.0,
        "overall_previously_verified": 0.0,
        "approved_expense_lines": [
            {"line_id": "PLAN-01", "description": "Sewing machines", "category": "machinery_equipment", "approved_amount": 50000.0, "previously_verified_amount": 0.0, "restrictions": []},
            {"line_id": "PLAN-02", "description": "Raw materials (fabric and thread)", "category": "raw_materials_inventory", "approved_amount": 30000.0, "previously_verified_amount": 0.0, "restrictions": []},
            {"line_id": "PLAN-03", "description": "Cutting equipment", "category": "tools_accessories", "approved_amount": 20000.0, "previously_verified_amount": 0.0, "restrictions": []},
        ],
    }

    store.upsert_project({
        "loan_id": "DEMO-LOAN-001",
        "beneficiary_ref_id": "DEMO-BEN-001",
        "approved_activity": "Tailoring business",
        "sanctioned_amount": 100000.0,
        "disbursed_amount": 100000.0,
        "approved_plan": plan,
        "is_demo": True,
        "created_at": now,
    })

    demo_cases = [
        ("DEMO-DOC-01", "Apex Sewing Solutions", "INV-DEMO-101", "2026-11-10", "Industrial lockstitch sewing machine 550W", 1, 42000.0, 42000.0, 0.95),
        ("DEMO-DOC-02", "Lakshmi Textile Traders", "INV-DEMO-102", "2026-11-12", "Cotton poplin fabric rolls 100m", 10, 1800.0, 18000.0, 0.93),
        ("DEMO-DOC-03", "Metro Electronics", "INV-DEMO-103", "2026-11-14", "LED Television 43 inch Smart TV", 1, 28000.0, 28000.0, 0.92),
        ("DEMO-DOC-04", "Apex Sewing Solutions", "INV-DEMO-101", "2026-11-10", "Industrial lockstitch sewing machine 550W", 1, 42000.0, 42000.0, 0.95),
        ("DEMO-DOC-05", "Unreadable Mobile Photo Vendor", "INV-DEMO-105", "2026-11-16", "Tailoring shop item blurred", 1, 4500.0, 4500.0, 0.41),
        ("DEMO-DOC-06", "Unknown Cash Supplier", "", "", "Assorted tailoring items", None, None, 3200.0, 0.78),
    ]

    sample_img = Path("ml/data/test_invoice.png")
    created_ids = []
    existing_ids = {a["document_id"] for a in store.list_assessments(loan_id="DEMO-LOAN-001", limit=100)["items"]}

    for doc_id, vendor, inv_no, inv_dt, desc, qty, up, tot, conf in demo_cases:
        if doc_id in existing_ids:
            continue
        extracted = {
            "document_id": doc_id,
            "document_status": "PROCESSED" if conf >= 0.6 else "LOW_CONFIDENCE_OCR",
            "supplier": {"name": {"value": vendor, "confidence": conf}, "gstin": {"value": None, "confidence": None}},
            "invoice": {"number": {"value": inv_no or None, "confidence": conf}, "date": {"value": inv_dt or None, "confidence": conf}, "currency": "INR"},
            "line_items": [{"description": desc, "quantity": qty, "unit_price": up, "line_total": tot, "extraction_confidence": conf}],
            "financial_summary": {"subtotal": {"value": tot}, "tax": {"value": None}, "grand_total": {"value": tot, "confidence": conf}},
            "validation": {"arithmetic_status": "CONSISTENT", "warnings": ["LOW_OCR_CONFIDENCE"] if conf < 0.6 else []},
        }
        line_items = extracted["line_items"]
        cls_res = svcs["classification"].classify_items(line_items, default_ocr_conf=conf)
        dup_res = svcs["duplicate"].check(document_id=doc_id, file_path=None, ocr_text=f"{vendor} {inv_no} {desc} {tot}", extracted_invoice=extracted, beneficiary_id="DEMO-BEN-001")
        match_res = svcs["matching"].match_items(plan_dict=plan, document_id=doc_id, line_items=line_items, classifications=cls_res, duplicate_status=dup_res.get("status", "NO_MATCH_FOUND"), default_ocr_conf=conf)
        assessment = svcs["review"].create_assessment(
            loan_id="DEMO-LOAN-001",
            beneficiary_ref_id="DEMO-BEN-001",
            document_id=doc_id,
            extraction=extracted,
            classifications=cls_res,
            matching_results=match_res,
            duplicate_result=dup_res,
            ocr_confidence=conf,
        )
        store.save_submission({
            "submission_id": f"SUB-{doc_id}",
            "document_id": doc_id,
            "assessment_id": assessment["assessment_id"],
            "loan_id": "DEMO-LOAN-001",
            "beneficiary_ref_id": "DEMO-BEN-001",
            "submission_type": "INITIAL",
            "file_path": str(sample_img) if sample_img.exists() else None,
            "filename": f"{doc_id}.png",
            "mime_type": "image/png",
            "notes": "SYNTHETIC DEMO DATA — NOT REAL BENEFICIARY RECORDS",
            "submitted_at": now,
        })
        created_ids.append(assessment["assessment_id"])

    return {"status": "SEEDED", "loan_id": "DEMO-LOAN-001", "created_assessments": created_ids, "label": "SYNTHETIC DEMO DATA — NOT REAL BENEFICIARY RECORDS"}


@router.post("/demo/reset")
def reset_deterministic_demo(request: Request, _auth: str = Depends(require_reviewer_auth)):
    """Reset ONLY DEMO-% / synthetic demo records and re-seed; non-demo data is untouched."""
    store = request.app.state.services["store"]
    deleted = store.reset_demo_data()
    seeded = seed_deterministic_demo(request, _auth)
    return {"status": "RESET_AND_SEEDED", "deleted": deleted, "seeded": seeded}


@router.get("/gstin/{gstin}/verify")
def verify_supplier_gstin(gstin: str, _auth: str = Depends(require_reviewer_auth)):
    """Validate GSTIN format/checksum offline and optionally query live GSP API if configured."""
    return verify_gstin(gstin)

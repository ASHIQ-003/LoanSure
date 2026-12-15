"""Document upload & end-to-end OCR + extraction + ML assessment route."""

import asyncio
import json
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile

from ml.src.api.dependencies.auth import ActorContext, get_actor_context
from ml.src.api.schemas.responses import AssessmentResponse
from ml.src.api.services.extraction_service import validate_uploaded_file
from ml.src.verification import verify_submission
from ml.src.api.services.workflow_service import sanitize_assessment_for_beneficiary

router = APIRouter(prefix="/v1/documents", tags=["Documents"])
OCR_SEMAPHORE = asyncio.Semaphore(2)  # Protect 16 GB RAM from unbounded concurrent OCR subprocesses


@router.post(
    "/analyze",
    response_model=AssessmentResponse,
    response_model_exclude_none=True,
    summary="Analyze invoice image or PDF end-to-end",
)
async def analyze_document(
    request: Request,
    file: UploadFile = File(...),
    loan_id: str = Form(...),
    approved_plan_json: str = Form(...),
    submitted_amount: Optional[float] = Form(None),
    beneficiary_ref_id: str = Form("BEN-PSEUDO"),
    document_id: str = Form(""),
    actor: ActorContext = Depends(get_actor_context),
):
    try:
        plan_dict = json.loads(approved_plan_json)
    except Exception as e:
        raise HTTPException(status_code=422, detail=f"Invalid approved_plan_json: {e}")

    svcs = request.app.state.services
    workflow = svcs["workflow"]
    effective_ben_id = actor.beneficiary_ref_id if actor.is_beneficiary else beneficiary_ref_id

    # Verify loan ownership and prefer authoritative stored plan when project is registered.
    stored_proj = svcs["store"].get_project(loan_id)
    if actor.is_beneficiary:
        if stored_proj is None or stored_proj.get("beneficiary_ref_id") != effective_ben_id:
            raise HTTPException(status_code=403, detail="Access denied: loan project not found or belongs to another beneficiary.")
    if stored_proj is not None:
        plan_dict = stored_proj["approved_plan"]

    content = await file.read()
    try:
        tmp_path, _ = validate_uploaded_file(file.filename or "", content)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    doc_id = document_id.strip() or f"DOC-{uuid.uuid4().hex[:8].upper()}"
    safe_name = Path(file.filename or "document.bin").name
    content_type = file.content_type or "application/octet-stream"

    try:
        workflow.on_document_validated(
            document_id=doc_id,
            loan_id=loan_id,
            beneficiary_ref_id=effective_ben_id,
            filename=safe_name,
            content_type=content_type,
            actor=actor,
        )

        ocr_t0 = time.perf_counter()
        try:
            async with OCR_SEMAPHORE:
                ext_out = await asyncio.to_thread(svcs["extraction"].extract_from_file, tmp_path, doc_id)
        except Exception as e:
            workflow.on_ocr_failed(
                document_id=doc_id,
                loan_id=loan_id,
                beneficiary_ref_id=effective_ben_id,
                error_type=type(e).__name__,
            )
            raise HTTPException(status_code=500, detail=f"OCR/Extraction failed: {e}")

        ocr_ms = round((time.perf_counter() - ocr_t0) * 1000.0, 2)
        extracted = ext_out["extracted"]
        ocr_text = ext_out["ocr_text"]
        ocr_conf = ext_out["ocr_confidence"]
        line_items = extracted.get("line_items") or []

        workflow.on_ocr_completed(
            document_id=doc_id,
            loan_id=loan_id,
            beneficiary_ref_id=effective_ben_id,
            ocr_confidence=ocr_conf,
            line_item_count=len(line_items),
            latency_ms=ocr_ms,
        )

        cls_results = svcs["classification"].classify_items(line_items, default_ocr_conf=ocr_conf)
        dup_result = svcs["duplicate"].check(
            document_id=doc_id,
            file_path=tmp_path,
            ocr_text=ocr_text,
            extracted_invoice=extracted,
            beneficiary_id=effective_ben_id,
        )
        match_results = svcs["matching"].match_items(
            plan_dict=plan_dict,
            document_id=doc_id,
            line_items=line_items,
            classifications=cls_results,
            duplicate_status=dup_result.get("status", "NO_MATCH_FOUND"),
            default_ocr_conf=ocr_conf,
        )
        assessment = svcs["review"].create_assessment(
            loan_id=loan_id,
            beneficiary_ref_id=effective_ben_id,
            document_id=doc_id,
            extraction=extracted,
            classifications=cls_results,
            matching_results=match_results,
            duplicate_result=dup_result,
            ocr_confidence=ocr_conf,
        )
        submission_id = f"SUB-{uuid.uuid4().hex[:8].upper()}"
        verification_result = verify_submission(
            {
                "loan_id": loan_id,
                "beneficiary_ref_id": effective_ben_id,
                "sanctioned_amount": (
                    stored_proj.get("sanctioned_amount")
                    if stored_proj is not None else None
                ),
                "approved_plan": plan_dict,
                "prior_utilised_amount": plan_dict.get(
                    "overall_previously_verified", 0
                ),
                "submitted_amount": submitted_amount,
                "submission_id": submission_id,
                "submission_date": datetime.now(timezone.utc).date().isoformat(),
            },
            assessment,
        )
        assessment["verification_result"] = verification_result

        if not svcs["store"].update_assessment_payload(assessment):
            raise HTTPException(
                status_code=500,
                detail="Could not persist verification result.",
            )

        saved_path = svcs["storage"].save_file(
            tmp_path,
            f"{doc_id}_{safe_name}",
            content_type=content_type,
        )
        svcs["store"].save_submission({
            "submission_id": submission_id,
            "document_id": doc_id,
            "assessment_id": assessment["assessment_id"],
            "loan_id": loan_id,
            "beneficiary_ref_id": effective_ben_id,
            "submission_type": "INITIAL",
            "file_path": str(saved_path),
            "filename": safe_name,
            "mime_type": content_type,
            "notes": "",
            "submitted_at": datetime.now(timezone.utc).isoformat(),
        })
        workflow.on_assessment_created(assessment, source="UPLOAD")
        if actor.is_beneficiary:
            return sanitize_assessment_for_beneficiary(assessment)
        return assessment
    finally:
        Path(tmp_path).unlink(missing_ok=True)

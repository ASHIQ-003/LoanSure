"""Document upload & end-to-end OCR + extraction + ML assessment route."""

import asyncio
import json
import shutil
import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile

from ml.src.api.dependencies.auth import require_reviewer_auth
from ml.src.api.schemas.responses import AssessmentResponse
from ml.src.api.services.extraction_service import validate_uploaded_file

router = APIRouter(prefix="/v1/documents", tags=["Documents"])
OCR_SEMAPHORE = asyncio.Semaphore(2)  # Protect 16 GB RAM from unbounded concurrent OCR subprocesses


@router.post("/analyze", response_model=AssessmentResponse, summary="Analyze invoice image or PDF end-to-end")
async def analyze_document(
    request: Request,
    file: UploadFile = File(...),
    loan_id: str = Form(...),
    approved_plan_json: str = Form(...),
    beneficiary_ref_id: str = Form("BEN-PSEUDO"),
    document_id: str = Form(""),
    _auth: str = Depends(require_reviewer_auth),
):
    try:
        plan_dict = json.loads(approved_plan_json)
    except Exception as e:
        raise HTTPException(status_code=422, detail=f"Invalid approved_plan_json: {e}")

    content = await file.read()
    try:
        tmp_path, _ = validate_uploaded_file(file.filename or "", content)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    doc_id = document_id.strip() or f"DOC-{uuid.uuid4().hex[:8].upper()}"
    svcs = request.app.state.services

    try:
        try:
            async with OCR_SEMAPHORE:
                ext_out = await asyncio.to_thread(svcs["extraction"].extract_from_file, tmp_path, doc_id)
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"OCR/Extraction failed: {e}")

        extracted = ext_out["extracted"]
        ocr_text = ext_out["ocr_text"]
        ocr_conf = ext_out["ocr_confidence"]
        line_items = extracted.get("line_items") or []

        cls_results = svcs["classification"].classify_items(line_items, default_ocr_conf=ocr_conf)
        dup_result = svcs["duplicate"].check(
            document_id=doc_id,
            file_path=tmp_path,
            ocr_text=ocr_text,
            extracted_invoice=extracted,
            beneficiary_id=beneficiary_ref_id,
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
            beneficiary_ref_id=beneficiary_ref_id,
            document_id=doc_id,
            extraction=extracted,
            classifications=cls_results,
            matching_results=match_results,
            duplicate_result=dup_result,
            ocr_confidence=ocr_conf,
        )
        uploads_dir = Path(svcs["store"].db_path).parent / "uploads"
        uploads_dir.mkdir(parents=True, exist_ok=True)
        safe_name = Path(file.filename or "document.bin").name
        saved_path = uploads_dir / f"{doc_id}_{safe_name}"
        shutil.copy2(tmp_path, saved_path)
        svcs["store"].save_submission({
            "submission_id": f"SUB-{uuid.uuid4().hex[:8].upper()}",
            "document_id": doc_id,
            "assessment_id": assessment["assessment_id"],
            "loan_id": loan_id,
            "beneficiary_ref_id": beneficiary_ref_id,
            "submission_type": "INITIAL",
            "file_path": str(saved_path),
            "filename": safe_name,
            "mime_type": file.content_type or "application/octet-stream",
            "notes": "",
            "submitted_at": datetime.now(timezone.utc).isoformat(),
        })
        return assessment
    finally:
        Path(tmp_path).unlink(missing_ok=True)

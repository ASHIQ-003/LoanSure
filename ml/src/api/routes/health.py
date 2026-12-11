"""Health and model-status routes for LoanTrack API."""

from fastapi import APIRouter, Request
from ml.src.api.schemas.responses import HealthResponse

router = APIRouter()


@router.get("/health", response_model=HealthResponse, summary="Service health and model readiness")
def health(request: Request):
    svcs = request.app.state.services
    return {
        "status": "ok",
        "service": "LoanTrack ML Verification API",
        "device_config": {
            "ocr_device": "cpu (PaddleOCR isolated)",
            "embeddings_device": "cpu (all-MiniLM-L6-v2)",
        },
        "models": {
            "ocr_extraction": {"ready": svcs["extraction"].ready, "version": svcs["extraction"].model_version},
            "purchase_classification": {"ready": True, "version": svcs["classification"].model_version},
            "purpose_matching": {"ready": True, "version": svcs["matching"].model_version},
            "duplicate_detection": {"ready": True, "version": svcs["duplicate"].model_version},
            "review_engine": {"ready": True, "version": svcs["review"].model_version},
        },
    }


@router.get("/v1/models/status", summary="Detailed ML component status")
def models_status(request: Request):
    return health(request)["models"]

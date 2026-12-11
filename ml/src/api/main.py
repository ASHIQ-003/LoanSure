"""FastAPI application entrypoint for LoanTrack ML Verification API."""

import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from ml.src.api.db.sqlite_store import SQLiteStore
from ml.src.api.middleware.logging_middleware import PseudonymousLoggingMiddleware
from ml.src.api.middleware.rate_limiter import RateLimitMiddleware
from ml.src.api.routes import assessments, documents, health, platform
from ml.src.api.services.classification_service import ClassificationService
from ml.src.api.services.duplicate_service import DuplicateService
from ml.src.api.services.extraction_service import ExtractionService
from ml.src.api.services.matching_service import MatchingService
from ml.src.api.services.review_service import ReviewService


@asynccontextmanager
async def lifespan(app: FastAPI):
    db_path = os.environ.get("LOANTRACK_DB_PATH", "ml/data/loantrack.db")
    store = SQLiteStore(db_path=db_path)

    cls_svc = ClassificationService()
    match_svc = MatchingService()
    if getattr(cls_svc.classifier, "embedder", None) is not None:
        match_svc.matcher.matcher.emb_matcher.embedder = cls_svc.classifier.embedder

    app.state.services = {
        "store": store,
        "extraction": ExtractionService(),
        "classification": cls_svc,
        "matching": match_svc,
        "duplicate": DuplicateService(store=store),
        "review": ReviewService(store=store),
    }
    yield


app = FastAPI(
    title="LoanTrack ML Verification API",
    version="1.1.0",
    description="Explainable, SQLite-backed loan-utilisation verification pipeline (OCR -> Extraction -> Classification -> Purpose Matching -> Duplicate Detection -> Review Priority).",
    lifespan=lifespan,
)

cors_origins = [
    o.strip()
    for o in os.environ.get("LOANTRACK_CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000").split(",")
    if o.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "X-API-Key"],
)
app.add_middleware(RateLimitMiddleware)
app.add_middleware(PseudonymousLoggingMiddleware)

app.include_router(health.router)
app.include_router(documents.router)
app.include_router(assessments.router)
app.include_router(platform.router)

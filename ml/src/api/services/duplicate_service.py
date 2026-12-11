"""Duplicate evidence service backed by persistent SQLiteStore."""

from typing import Any, Dict, Optional
from ml.src.api.db.sqlite_store import SQLiteStore
from ml.src.duplicate_detection.inference import DuplicateEvidenceDetector


class DuplicateService:
    def __init__(self, store: Optional[SQLiteStore] = None):
        self.store = store
        self.detector = DuplicateEvidenceDetector()
        if self.store is not None:
            for rec in self.store.load_all_duplicate_records():
                self.detector.index.add_record(rec)
        self.model_version = "HybridDuplicateDetector (Phase 6, SQLite-backed)"

    def check(
        self,
        document_id: str,
        file_path: Optional[str],
        ocr_text: str,
        extracted_invoice: Dict[str, Any],
        beneficiary_id: str = "",
    ) -> Dict[str, Any]:
        res = self.detector.check_and_register(
            document_id=document_id,
            file_path=file_path,
            ocr_text=ocr_text,
            extracted_invoice=extracted_invoice,
            beneficiary_id=beneficiary_id,
            register=True,
        )
        if self.store is not None and document_id in self.detector.index.records:
            self.store.save_duplicate_record(self.detector.index.records[document_id])
        return res

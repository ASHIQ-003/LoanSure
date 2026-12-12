"""Document validation, isolated PaddleOCR CPU invocation, and Phase 3 extraction service."""

import json
import os
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Tuple

from PIL import Image

from ml.src.extraction.extraction_pipeline import extract_invoice_from_ocr
from ml.src.ocr.token_schema import PageOCRResult

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tiff", ".pdf"}
MAX_FILE_BYTES = 10 * 1024 * 1024
MAX_PDF_PAGES = 10
PADDLE_PYTHON = Path(
    os.environ.get("LOANTRACK_PADDLE_PYTHON", "C:/LoanTrack_envs/loantrack-paddle/Scripts/python.exe")
)


def validate_uploaded_file(filename: str, content: bytes) -> Tuple[str, str]:
    ext = Path(filename or "").suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError(f"Unsupported file extension '{ext}'. Allowed: {sorted(ALLOWED_EXTENSIONS)}")
    if not content or len(content) == 0:
        raise ValueError("Uploaded file is empty.")
    if len(content) > MAX_FILE_BYTES:
        raise ValueError(f"File exceeds maximum size limit of {MAX_FILE_BYTES // (1024 * 1024)} MB.")

    # Verify image or PDF integrity
    with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as tf:
        tf.write(content)
        tmp_path = tf.name

    try:
        if ext == ".pdf":
            import pypdfium2 as pdfium

            pdf = pdfium.PdfDocument(tmp_path)
            if len(pdf) == 0:
                raise ValueError("PDF contains zero pages.")
            if len(pdf) > MAX_PDF_PAGES:
                raise ValueError(f"PDF exceeds maximum page limit ({MAX_PDF_PAGES}).")
        else:
            with Image.open(tmp_path) as im:
                im.verify()
    except ValueError:
        Path(tmp_path).unlink(missing_ok=True)
        raise
    except Exception as e:
        Path(tmp_path).unlink(missing_ok=True)
        raise ValueError(f"Corrupt or unreadable document: {e}")

    return tmp_path, ext


def run_ocr_isolated(file_path: str) -> List[PageOCRResult]:
    """Invoke PaddleOCR PP-OCRv5 Mobile CPU in isolated loantrack-paddle env with timeout."""
    if not PADDLE_PYTHON.exists():
        raise RuntimeError(f"PaddleOCR environment not found at {PADDLE_PYTHON}")

    script = (
        "import json, sys; "
        "from ml.src.ocr.paddle_cache import CachedPaddleOCR; "
        "eng = CachedPaddleOCR(); "
        "pages = eng.run_document(sys.argv[1]); "
        "print('__JSON_START__'); "
        "print(json.dumps([p.to_dict() for p in pages]))"
    )
    proc = subprocess.run(
        [str(PADDLE_PYTHON), "-c", script, file_path],
        capture_output=True,
        text=True,
        timeout=90,
        cwd=str(Path.cwd()),
    )
    if proc.returncode != 0:
        raise RuntimeError(f"OCR subprocess failed: {proc.stderr[-400:]}")
    marker = "__JSON_START__"
    if marker not in proc.stdout:
        raise RuntimeError("OCR subprocess did not return structured JSON.")
    payload = proc.stdout.split(marker, 1)[1].strip()
    raw_pages = json.loads(payload)
    return [PageOCRResult.from_dict(p) for p in raw_pages]


class ExtractionService:
    def __init__(self):
        self.ready = PADDLE_PYTHON.exists()
        self.model_version = "PaddleOCR PP-OCRv5 Mobile (CPU)"

    def extract_from_file(self, tmp_path: str, document_id: str) -> Dict[str, Any]:
        pages = run_ocr_isolated(tmp_path)
        ocr_text = " ".join(t.text for p in pages for t in p.tokens)
        confs = [t.confidence for p in pages for t in p.tokens]
        mean_conf = round(sum(confs) / len(confs), 4) if confs else 0.0
        extracted = extract_invoice_from_ocr(pages, document_id=document_id)
        return {
            "extracted": extracted,
            "ocr_text": ocr_text,
            "ocr_confidence": mean_conf,
        }

"""Document validation, isolated PaddleOCR CPU invocation, and Phase 3 extraction service."""

import json
import os
import subprocess
import tempfile
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from PIL import Image

from ml.src.extraction.extraction_pipeline import extract_invoice_from_ocr
from ml.src.ocr.token_schema import PageOCRResult

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tiff", ".pdf"}
MAX_FILE_BYTES = 10 * 1024 * 1024
MAX_PDF_PAGES = 10
_REPO_ROOT = Path(__file__).resolve().parents[4]


def resolve_paddle_python() -> Path:
    """Resolve the PaddleOCR Python executable from LOANTRACK_PADDLE_PYTHON or local venvs."""
    configured = os.environ.get("LOANTRACK_PADDLE_PYTHON", "").strip()
    if configured:
        return Path(configured)

    candidates = [
        _REPO_ROOT / ".venv-paddle" / "Scripts" / "python.exe",
        _REPO_ROOT / ".venv-paddle" / "bin" / "python",
        Path("C:/LoanTrack_envs/loantrack-paddle/Scripts/python.exe"),
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    return candidates[0]


PADDLE_PYTHON = resolve_paddle_python()


class _PersistentPaddleWorker:
    """Thread-safe persistent PaddleOCR worker process to avoid per-request cold starts."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._proc: Optional[subprocess.Popen[str]] = None
        self._python_path: Optional[Path] = None

    def _stop_unlocked(self) -> None:
        if self._proc is not None:
            try:
                if self._proc.poll() is None:
                    self._proc.terminate()
                    self._proc.wait(timeout=3)
            except Exception:
                try:
                    self._proc.kill()
                except Exception:
                    pass
            finally:
                self._proc = None
                self._python_path = None

    def _ensure_started_unlocked(self, paddle_python: Path) -> subprocess.Popen[str]:
        if self._proc is not None and self._proc.poll() is None and self._python_path == paddle_python:
            return self._proc

        self._stop_unlocked()
        sub_env = os.environ.copy()
        sub_env["PYTHONPATH"] = str(_REPO_ROOT)
        sub_env.setdefault("PYTHONUNBUFFERED", "1")
        proc = subprocess.Popen(
            [str(paddle_python), "-u", "-m", "ml.src.ocr.paddle_worker"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            cwd=str(_REPO_ROOT),
            env=sub_env,
        )
        assert proc.stdout is not None
        ready_line = ""
        for raw in proc.stdout:
            line = raw.strip()
            if line.startswith("{"):
                ready_line = line
                break
        if not ready_line:
            stderr_tail = (proc.stderr.read() if proc.stderr else "").strip()[-500:]
            self._stop_unlocked()
            if "No module named 'paddle" in stderr_tail:
                raise RuntimeError(
                    f"PaddleOCR dependencies are missing in '{paddle_python}': {stderr_tail}. "
                    "Install 'paddlepaddle' and 'paddleocr' in that environment."
                )
            raise RuntimeError(f"OCR worker failed to initialize: {stderr_tail or 'no ready signal'}")

        ready_payload = json.loads(ready_line)
        if not ready_payload.get("ready"):
            self._stop_unlocked()
            raise RuntimeError(f"OCR worker returned unexpected startup payload: {ready_line}")

        self._proc = proc
        self._python_path = paddle_python
        return proc

    def run(self, paddle_python: Path, file_path: str) -> List[PageOCRResult]:
        with self._lock:
            proc = self._ensure_started_unlocked(paddle_python)
            assert proc.stdin is not None and proc.stdout is not None
            try:
                proc.stdin.write(json.dumps({"file_path": file_path}) + "\n")
                proc.stdin.flush()
                resp_line = ""
                for raw in proc.stdout:
                    line = raw.strip()
                    if line.startswith("{"):
                        resp_line = line
                        break
                if not resp_line:
                    raise RuntimeError("OCR worker exited unexpectedly without returning JSON.")
                resp = json.loads(resp_line)
            except Exception:
                self._stop_unlocked()
                raise

            if not resp.get("ok"):
                raise RuntimeError(f"OCR subprocess failed: {resp.get('error', 'unknown error')}")
            return [PageOCRResult.from_dict(p) for p in resp.get("pages", [])]


_PADDLE_WORKER = _PersistentPaddleWorker()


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
    """Invoke PaddleOCR PP-OCRv5 Mobile CPU in persistent isolated PaddleOCR worker."""
    paddle_python = resolve_paddle_python()
    if not paddle_python.exists():
        configured = os.environ.get("LOANTRACK_PADDLE_PYTHON", "").strip()
        if configured:
            raise RuntimeError(
                f"Configured LOANTRACK_PADDLE_PYTHON executable not found at '{paddle_python}'. "
                "Verify the path or create '.venv-paddle' with paddlepaddle and paddleocr installed."
            )
        raise RuntimeError(
            f"PaddleOCR environment not found (checked '.venv-paddle' and legacy path; expected '{paddle_python}'). "
            "Set LOANTRACK_PADDLE_PYTHON to a Python executable with 'paddlepaddle' and 'paddleocr' installed."
        )

    return _PADDLE_WORKER.run(paddle_python, file_path)


class ExtractionService:
    def __init__(self):
        self.paddle_python = resolve_paddle_python()
        self.ready = self.paddle_python.exists()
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

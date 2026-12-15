"""Persistent stdin/stdout JSON-line worker for CachedPaddleOCR.

Keeps PaddleOCR PP-OCRv5 Mobile (CPU) models warm in memory across requests
instead of cold-starting Python and reloading models on every invoice upload.
"""

import json
import sys
import traceback

from ml.src.ocr.paddle_cache import CachedPaddleOCR


def main() -> None:
    engine = CachedPaddleOCR()
    sys.stdout.write(json.dumps({"ready": True}) + "\n")
    sys.stdout.flush()

    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
            if req.get("cmd") == "shutdown":
                break
            file_path = req["file_path"]
            pages = engine.run_document(file_path)
            resp = {"ok": True, "pages": [p.to_dict() for p in pages]}
        except Exception as exc:
            resp = {
                "ok": False,
                "error": f"{type(exc).__name__}: {exc}",
                "traceback": traceback.format_exc()[-500:],
            }
        sys.stdout.write(json.dumps(resp) + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()

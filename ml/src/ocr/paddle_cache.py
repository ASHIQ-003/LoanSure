"""PaddleOCR PP-OCRv5 Mobile CPU caching runner for LoanTrack Phase 3."""

import argparse
import json
from pathlib import Path
from typing import Any, Dict, List

import numpy as np
from PIL import Image

from ml.src.ocr.token_schema import PageOCRResult, normalize_paddle_page


def load_pages_as_images(file_path: str, max_side: int = 2048) -> List[Image.Image]:
    """Load an image or multi-page PDF into RGB PIL images, downscaling if > max_side."""
    p = Path(file_path)
    pages: List[Image.Image] = []
    if p.suffix.lower() == ".pdf":
        import pypdfium2 as pdfium

        pdf = pdfium.PdfDocument(str(p))
        for i in range(len(pdf)):
            page = pdf[i]
            bitmap = page.render(scale=2.0)
            pil_img = bitmap.to_pil().convert("RGB")
            pages.append(pil_img)
    else:
        with Image.open(p) as im:
            pages.append(im.convert("RGB"))

    resized: List[Image.Image] = []
    for im in pages:
        w, h = im.size
        if max(w, h) > max_side:
            scale = max_side / float(max(w, h))
            im = im.resize((int(w * scale), int(h * scale)), Image.Resampling.LANCZOS)
        resized.append(im)
    return resized


class CachedPaddleOCR:
    """Wrapper around PaddleOCR PP-OCRv5 Mobile (CPU) returning canonical PageOCRResult."""

    def __init__(self):
        from paddleocr import PaddleOCR

        self.ocr = PaddleOCR(
            ocr_version="PP-OCRv5",
            lang="en",
            device="cpu",
            text_detection_model_name="PP-OCRv5_mobile_det",
            text_recognition_model_name="en_PP-OCRv5_mobile_rec",
            use_doc_orientation_classify=False,
            use_doc_unwarping=False,
            use_textline_orientation=False,
        )

    def run_document(self, file_path: str, max_side: int = 2048) -> List[PageOCRResult]:
        pil_pages = load_pages_as_images(file_path, max_side=max_side)
        results: List[PageOCRResult] = []
        for idx, pil_im in enumerate(pil_pages, start=1):
            arr = np.array(pil_im)
            res = self.ocr.predict(arr)
            rec_texts, rec_scores, rec_polys = [], [], []
            for r in res:
                d = r if isinstance(r, dict) else (r.res if hasattr(r, "res") else {})
                rec_texts.extend(d.get("rec_texts", []))
                rec_scores.extend(d.get("rec_scores", []))
                polys = d.get("rec_polys") if d.get("rec_polys") is not None else d.get("dt_polys", [])
                rec_polys.extend(polys)
            results.append(
                normalize_paddle_page(
                    rec_texts=rec_texts,
                    rec_scores=rec_scores,
                    rec_polys=rec_polys,
                    page_number=idx,
                    page_width=pil_im.width,
                    page_height=pil_im.height,
                    preserve_raw=True,
                )
            )
        return results


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", required=True, help="JSONL manifest with record_id, image_path")
    parser.add_argument("--out-cache", required=True, help="Output JSONL cache path")
    parser.add_argument("--limit", type=int, default=0)
    args = parser.parse_args()

    records: List[Dict[str, Any]] = []
    with open(args.manifest, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                records.append(json.loads(line))
    if args.limit > 0:
        records = records[: args.limit]

    out_path = Path(args.out_cache)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    existing_ids = set()
    if out_path.exists():
        with open(out_path, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    existing_ids.add(json.loads(line)["record_id"])

    engine = CachedPaddleOCR()
    written = 0
    with open(out_path, "a", encoding="utf-8") as f:
        for rec in records:
            rid = rec["record_id"]
            if rid in existing_ids:
                continue
            pages = engine.run_document(rec["image_path"])
            payload = {
                "record_id": rid,
                "source_dataset": rec.get("source_dataset"),
                "pages": [p.to_dict() for p in pages],
            }
            f.write(json.dumps(payload, ensure_ascii=False) + "\n")
            written += 1

    print(f"Cached {written} new documents to {out_path} (total skipped existing: {len(existing_ids)})")


if __name__ == "__main__":
    main()

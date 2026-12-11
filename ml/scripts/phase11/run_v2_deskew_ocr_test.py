"""Phase 11: Run V2 (deskew_image + PaddleOCR PP-OCRv5) on held-out Indian GST test (n=100) + WildReceipt sample (n=30)."""

import json
import time
from pathlib import Path

import cv2

from ml.src.ocr.token_schema import normalize_paddle_page
from ml.src.preprocessing.perspective_corrector import deskew_image


def main():
    from paddleocr import PaddleOCR

    ocr = PaddleOCR(
        ocr_version="PP-OCRv5",
        lang="en",
        device="cpu",
        text_detection_model_name="PP-OCRv5_mobile_det",
        text_recognition_model_name="en_PP-OCRv5_mobile_rec",
        use_doc_orientation_classify=False,
        use_doc_unwarping=False,
        use_textline_orientation=False,
    )

    manifest = [json.loads(ln) for ln in open("ml/data/interim/ocr_bench_300.jsonl", encoding="utf-8") if ln.strip()]
    gst_test = [m for m in manifest if m["source_dataset"] == "Divya52/indian-gst-invoices"]
    wild_sample = [m for m in manifest if m["source_dataset"] == "WildReceipt"][:30]
    targets = gst_test + wild_sample

    out_cache = Path("ml/data/interim/ocr_cache_v2_deskew_test.jsonl")
    out_cache.parent.mkdir(parents=True, exist_ok=True)

    skew_angles = {}
    t0 = time.perf_counter()
    with open(out_cache, "w", encoding="utf-8") as f:
        for m in targets:
            rid = m["record_id"]
            img = cv2.imread(m["image_path"])
            deskewed, ang = deskew_image(img)
            skew_angles[rid] = ang
            rgb = cv2.cvtColor(deskewed, cv2.COLOR_BGR2RGB)
            res = ocr.predict(rgb)
            rec_texts, rec_scores, rec_polys = [], [], []
            for r in res:
                d = r if isinstance(r, dict) else (r.res if hasattr(r, "res") else {})
                rec_texts.extend(d.get("rec_texts", []))
                rec_scores.extend(d.get("rec_scores", []))
                polys = d.get("rec_polys") if d.get("rec_polys") is not None else d.get("dt_polys", [])
                rec_polys.extend(polys)
            page = normalize_paddle_page(rec_texts, rec_scores, rec_polys, 1, deskewed.shape[1], deskewed.shape[0], preserve_raw=False)
            f.write(json.dumps({"record_id": rid, "source_dataset": m["source_dataset"], "skew_deg": ang, "pages": [page.to_dict()]}) + "\n")

    dt_s = round(time.perf_counter() - t0, 2)
    print(f"Processed {len(targets)} held-out docs with V2 deskew in {dt_s}s ({round(dt_s*1000/len(targets), 1)} ms/doc)")


if __name__ == "__main__":
    main()

"""Phase 11: Controlled preprocessing benchmark on 5 failed val photos (never touching test!)."""

import json
import time
from pathlib import Path

import cv2

from ml.src.extraction.extraction_pipeline import extract_invoice_from_ocr
from ml.src.ocr.token_schema import normalize_paddle_page
from ml.src.preprocessing.image_enhancer import (
    apply_adaptive_threshold,
    apply_clahe,
    apply_denoise,
    apply_upscale,
    to_grayscale_bgr,
)
from ml.src.preprocessing.perspective_corrector import deskew_image, four_point_perspective_warp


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

    val_m = {obj["record_id"]: obj for obj in (json.loads(ln) for ln in open("ml/data/interim/gst_val_50.jsonl", encoding="utf-8") if ln.strip())}
    target_ids = ["gst_syn_0_00022", "gst_syn_0_00039", "gst_syn_0_00128", "gst_syn_0_00288", "gst_syn_0_00302"]

    pipelines = {
        "A_original": lambda im: im,
        "B_grayscale": to_grayscale_bgr,
        "C_clahe": apply_clahe,
        "D_adaptive_thresh": apply_adaptive_threshold,
        "E_denoise": apply_denoise,
        "F_deskew": lambda im: deskew_image(im)[0],
        "G_perspective_deskew_clahe": lambda im: apply_clahe(deskew_image(four_point_perspective_warp(im)[0])[0]),
        "H_upscale_deskew": lambda im: deskew_image(apply_upscale(im))[0],
    }

    summary = {}
    for pname, fn in pipelines.items():
        gt_total = 0
        ext_total = 0
        tok_total = 0
        t0 = time.perf_counter()
        for rid in target_ids:
            m = val_m[rid]
            gt_total += len(m["label"]["line_items"])
            img = cv2.imread(m["image_path"])
            proc_img = fn(img)
            rgb = cv2.cvtColor(proc_img, cv2.COLOR_BGR2RGB)
            res = ocr.predict(rgb)
            rec_texts, rec_scores, rec_polys = [], [], []
            for r in res:
                d = r if isinstance(r, dict) else (r.res if hasattr(r, "res") else {})
                rec_texts.extend(d.get("rec_texts", []))
                rec_scores.extend(d.get("rec_scores", []))
                polys = d.get("rec_polys") if d.get("rec_polys") is not None else d.get("dt_polys", [])
                rec_polys.extend(polys)
            page = normalize_paddle_page(rec_texts, rec_scores, rec_polys, 1, proc_img.shape[1], proc_img.shape[0])
            tok_total += len(page.tokens)
            out = extract_invoice_from_ocr([page], rid)
            ext_total += len(out["line_items"])
        dt_ms = round((time.perf_counter() - t0) * 1000.0 / len(target_ids), 2)
        summary[pname] = {
            "gt_items": gt_total,
            "extracted_items": ext_total,
            "item_recall_proxy": round(ext_total / max(1, gt_total), 4),
            "avg_tokens": round(tok_total / len(target_ids), 1),
            "avg_ms_per_doc": dt_ms,
        }

    Path("ml/reports/phase11").mkdir(parents=True, exist_ok=True)
    with open("ml/reports/phase11/preprocessing_val_benchmark.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

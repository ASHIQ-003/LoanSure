"""Phase 12 Step 4b: WildReceipt Dev Experiment (train.txt n=20, never touching test.txt)."""

import json
import time
from difflib import SequenceMatcher
from pathlib import Path

import cv2

from ml.src.extraction.field_normalizer import normalize_whitespace, parse_amount_with_comma_decimal
from ml.src.extraction.extraction_pipeline import extract_invoice_from_ocr
from ml.src.ocr.token_schema import normalize_paddle_page
from ml.src.preprocessing.perspective_corrector import deskew_image, four_point_perspective_warp


def _norm_str(s):
    return normalize_whitespace(str(s or "")).lower()


def _match_amount(pred, gt, tol=1.0):
    p = parse_amount_with_comma_decimal(str(pred)) if pred is not None else None
    g = parse_amount_with_comma_decimal(str(gt)) if gt is not None else None
    return p is not None and g is not None and abs(p - g) <= tol


def _prf(tp, fp, fn):
    prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = 2 * prec * rec / (prec + rec) if (prec + rec) > 0 else 0.0
    return round(prec, 4), round(rec, 4), round(f1, 4)


def _token_set_ratio(a: str, b: str) -> float:
    sa = " ".join(sorted(set(a.split())))
    sb = " ".join(sorted(set(b.split())))
    return SequenceMatcher(None, sa, sb).ratio() * 100.0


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

    raw_base = Path("C:/LoanTrack_data/raw/wildreceipt/wildreceipt")
    train_lines = [json.loads(ln) for ln in open(raw_base / "train.txt", encoding="utf-8") if ln.strip()][:20]

    variants = ["A_original", "B_deskew_only", "C_perspective_only"]
    results = {}

    for var in variants:
        tp = fp = fn = 0
        gt_tot = tp_tot = 0
        warped_count = 0
        t0 = time.perf_counter()

        for idx, obj in enumerate(train_lines):
            img_path = raw_base / obj["file_name"]
            img = cv2.imread(str(img_path))
            if img is None:
                continue

            if var == "B_deskew_only":
                proc, _ = deskew_image(img)
            elif var == "C_perspective_only":
                proc, did_warp = four_point_perspective_warp(img, min_area_ratio=0.30)
                if did_warp:
                    warped_count += 1
            else:
                proc = img

            rgb = cv2.cvtColor(proc, cv2.COLOR_BGR2RGB)
            res = ocr.predict(rgb)
            rec_texts, rec_scores, rec_polys = [], [], []
            for r in res:
                d = r if isinstance(r, dict) else (r.res if hasattr(r, "res") else {})
                rec_texts.extend(d.get("rec_texts", []))
                rec_scores.extend(d.get("rec_scores", []))
                polys = d.get("rec_polys") if d.get("rec_polys") is not None else d.get("dt_polys", [])
                rec_polys.extend(polys)

            page = normalize_paddle_page(rec_texts, rec_scores, rec_polys, 1, proc.shape[1], proc.shape[0], preserve_raw=False)
            out = extract_invoice_from_ocr([page], f"wild_train_{idx}")

            gt_items = [str(a.get("text", "")).strip() for a in obj.get("annotations", []) if a.get("label") == 11 and str(a.get("text", "")).strip()]
            pred_items = out["line_items"]
            matched = set()
            for g in gt_items:
                best_j, best_sc = None, 0.0
                for j, pi in enumerate(pred_items):
                    if j in matched:
                        continue
                    sc = _token_set_ratio(_norm_str(g), _norm_str(pi.get("description")))
                    if sc > best_sc:
                        best_sc = sc
                        best_j = j
                if best_j is not None and best_sc >= 65.0:
                    matched.add(best_j)
                    tp += 1
                else:
                    fn += 1
            fp += max(0, len(pred_items) - len(matched))

            gt_totals = [str(a.get("text", "")).strip() for a in obj.get("annotations", []) if a.get("label") == 7 and str(a.get("text", "")).strip()]
            if gt_totals:
                gt_tot += 1
                if _match_amount(out["financial_summary"]["grand_total"]["value"], gt_totals[-1], tol=1.0):
                    tp_tot += 1

        p, r, f1 = _prf(tp, fp, fn)
        results[var] = {
            "desc_precision": p,
            "desc_recall": r,
            "desc_f1": f1,
            "desc_tp_gt": f"{tp}/{tp+fn}",
            "grand_total_acc": round(tp_tot / max(1, gt_tot), 4),
            "grand_total_tp_gt": f"{tp_tot}/{gt_tot}",
            "warped_count": warped_count,
            "avg_ms_per_doc": round((time.perf_counter() - t0) * 1000.0 / len(train_lines), 1),
        }

    out_path = Path("ml/reports/phase12/wildreceipt_dev_results.json")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()

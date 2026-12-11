"""Phase 12 Step 1: Audit remaining line-item errors on gst_val_50.jsonl (validation split ONLY)."""

import json
import shutil
from collections import Counter
from pathlib import Path

from rapidfuzz import fuzz

from ml.src.evaluation.phase3_eval import _match_amount, _norm_str
from ml.src.extraction.extraction_pipeline import extract_invoice_from_ocr
from ml.src.ocr.token_schema import PageOCRResult


def main():
    val_manifest = [json.loads(ln) for ln in open("ml/data/interim/gst_val_50.jsonl", encoding="utf-8") if ln.strip()]
    cache = {}
    with open("ml/data/interim/ocr_cache_gst_val_50.jsonl", "r", encoding="utf-8") as f:
        for ln in f:
            if ln.strip():
                obj = json.loads(ln)
                cache[obj["record_id"]] = [PageOCRResult.from_dict(p) for p in obj["pages"]]

    cat_counts = Counter()
    examples = []
    gallery_dir = Path("ml/reports/phase12/failure_gallery")
    gallery_dir.mkdir(parents=True, exist_ok=True)

    for rec in val_manifest:
        rid = rec["record_id"]
        if rid not in cache:
            continue
        lbl = rec.get("label") or {}
        gt_items = lbl.get("line_items", [])
        out = extract_invoice_from_ocr(cache[rid], rid)
        pred_items = out["line_items"]

        matched_pred = set()
        for gi in gt_items:
            g_desc = _norm_str(gi.get("description"))
            best_j, best_sc = None, 0.0
            for j, pi in enumerate(pred_items):
                if j in matched_pred:
                    continue
                sc = fuzz.token_set_ratio(g_desc, _norm_str(pi.get("description")))
                if sc > best_sc:
                    best_sc = sc
                    best_j = j

            if best_j is None or best_sc < 65.0:
                cat_counts["missing_description_or_row_drop"] += 1
                if len(examples) < 25:
                    examples.append({"record_id": rid, "level": rec.get("level"), "layout": rec.get("layout"), "error": "missing_description_or_row_drop", "gt": gi, "pred_count": len(pred_items)})
                continue

            matched_pred.add(best_j)
            pi = pred_items[best_j]
            row_ok = True

            if gi.get("quantity") is not None:
                if pi.get("quantity") is None:
                    cat_counts["description_ok_qty_missing"] += 1
                    row_ok = False
                elif abs(float(pi["quantity"]) - float(gi["quantity"])) > 0.01:
                    cat_counts["qty_mismatch"] += 1
                    row_ok = False

            if gi.get("rate") is not None:
                if pi.get("unit_price") is None:
                    cat_counts["description_ok_unit_price_missing"] += 1
                    row_ok = False
                elif not _match_amount(pi.get("unit_price"), gi.get("rate"), tol=1.0):
                    cat_counts["unit_price_mismatch"] += 1
                    row_ok = False

            g_lt = gi.get("total") if gi.get("total") is not None else gi.get("taxable_value")
            if g_lt is not None:
                if pi.get("line_total") is None:
                    cat_counts["description_ok_line_total_missing"] += 1
                    row_ok = False
                elif not _match_amount(pi.get("line_total"), g_lt, tol=1.0):
                    cat_counts["line_total_mismatch"] += 1
                    row_ok = False

            if row_ok:
                cat_counts["fully_correct_row"] += 1
            elif len(examples) < 25:
                examples.append({"record_id": rid, "level": rec.get("level"), "layout": rec.get("layout"), "error": "numeric_or_column_error", "gt": gi, "pred": pi})

        extra_fp = max(0, len(pred_items) - len(matched_pred))
        if extra_fp:
            cat_counts["extra_unmatched_pred_rows"] += extra_fp

    # Save gallery images for up to 5 distinct failure docs
    seen_docs = set()
    for ex in examples:
        rid = ex["record_id"]
        if rid in seen_docs or len(seen_docs) >= 5:
            continue
        rec = next((m for m in val_manifest if m["record_id"] == rid), None)
        if rec and Path(rec["image_path"]).exists():
            seen_docs.add(rid)
            shutil.copy2(rec["image_path"], gallery_dir / f"{rid}_{rec.get('level', 'unk')}_{rec.get('layout', 'unk')}.png")

    out_path = Path("ml/reports/phase12/val_error_audit.json")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump({"counts": dict(cat_counts), "examples": examples}, f, indent=2)

    print("Val Error Counts:", json.dumps(dict(cat_counts), indent=2))


if __name__ == "__main__":
    main()

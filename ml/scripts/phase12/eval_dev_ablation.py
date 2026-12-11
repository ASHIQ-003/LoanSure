"""Phase 12 Step 4: Controlled Dev-Split Ablation (V1/V2 table vs V3 Table Intelligence on gst_val_50)."""

import json
from pathlib import Path
from typing import Any, Dict, List

from rapidfuzz import fuzz

from ml.src.evaluation.phase3_eval import _match_amount, _norm_str, _prf
from ml.src.extraction.extraction_pipeline import extract_invoice_from_ocr
from ml.src.ocr.token_schema import PageOCRResult
from ml.src.table_intelligence.table_pipeline import extract_table_v3


def score_line_items(val_manifest: List[Dict[str, Any]], cache: Dict[str, List[PageOCRResult]], use_v3: bool) -> Dict[str, Any]:
    desc_tp = desc_fp = desc_fn = 0
    qty_gt = qty_tp = 0
    up_gt = up_tp = 0
    lt_gt = lt_tp = 0
    total_gt_rows = 0
    complete_rows_ok = 0

    for rec in val_manifest:
        rid = rec["record_id"]
        if rid not in cache:
            continue
        gt_items = (rec.get("label") or {}).get("line_items", [])
        if use_v3:
            pred_items = extract_table_v3(cache[rid], rid)
        else:
            pred_items = extract_invoice_from_ocr(cache[rid], rid)["line_items"]

        matched_pred = set()
        for gi in gt_items:
            total_gt_rows += 1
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
                desc_fn += 1
                continue

            matched_pred.add(best_j)
            desc_tp += 1
            pi = pred_items[best_j]
            row_ok = True

            if gi.get("quantity") is not None:
                qty_gt += 1
                if pi.get("quantity") is not None and abs(float(pi["quantity"]) - float(gi["quantity"])) <= 0.01:
                    qty_tp += 1
                else:
                    row_ok = False

            if gi.get("rate") is not None:
                up_gt += 1
                if _match_amount(pi.get("unit_price"), gi.get("rate"), tol=1.0):
                    up_tp += 1
                else:
                    row_ok = False

            g_lt = gi.get("total") if gi.get("total") is not None else gi.get("taxable_value")
            if g_lt is not None:
                lt_gt += 1
                if _match_amount(pi.get("line_total"), g_lt, tol=1.0):
                    lt_tp += 1
                else:
                    row_ok = False

            if row_ok:
                complete_rows_ok += 1

        desc_fp += max(0, len(pred_items) - len(matched_pred))

    p, r, f1 = _prf(desc_tp, desc_fp, desc_fn)
    return {
        "desc_precision": p,
        "desc_recall": r,
        "desc_f1": f1,
        "qty_acc": round(qty_tp / max(1, qty_gt), 4),
        "qty_tp_gt": f"{qty_tp}/{qty_gt}",
        "unit_price_acc": round(up_tp / max(1, up_gt), 4),
        "unit_price_tp_gt": f"{up_tp}/{up_gt}",
        "line_total_acc": round(lt_tp / max(1, lt_gt), 4),
        "line_total_tp_gt": f"{lt_tp}/{lt_gt}",
        "complete_row_acc": round(complete_rows_ok / max(1, total_gt_rows), 4),
        "complete_rows_ok_total": f"{complete_rows_ok}/{total_gt_rows}",
    }


def main():
    val_manifest = [json.loads(ln) for ln in open("ml/data/interim/gst_val_50.jsonl", encoding="utf-8") if ln.strip()]
    cache = {}
    with open("ml/data/interim/ocr_cache_gst_val_50.jsonl", "r", encoding="utf-8") as f:
        for ln in f:
            if ln.strip():
                obj = json.loads(ln)
                cache[obj["record_id"]] = [PageOCRResult.from_dict(p) for p in obj["pages"]]

    res_v1 = score_line_items(val_manifest, cache, use_v3=False)
    res_v3 = score_line_items(val_manifest, cache, use_v3=True)

    out = {"v1_table_on_val50": res_v1, "v3_table_on_val50": res_v3}
    Path("ml/reports/phase12").mkdir(parents=True, exist_ok=True)
    with open("ml/reports/phase12/dev_ablation_results.json", "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()

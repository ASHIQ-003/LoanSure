"""Phase 12 Step 5: Final Held-Out Evaluation comparing V1 vs V2 vs V3 (Document-Routed + Table Intelligence)."""

import csv
import json
from pathlib import Path
from typing import Any, Dict, List

from datasets import load_from_disk
from rapidfuzz import fuzz

from ml.src.document_quality.quality_assessor import assess_image_quality
from ml.src.evaluation.phase3_eval import _match_amount, _norm_str, _prf
from ml.src.extraction.extraction_pipeline import extract_invoice_from_ocr
from ml.src.ocr.token_schema import PageOCRResult
from ml.src.table_intelligence.document_router import classify_document_type
from ml.src.table_intelligence.table_pipeline import extract_table_v3


def load_cache(path: Path, valid_ids: set) -> Dict[str, List[PageOCRResult]]:
    cache: Dict[str, List[PageOCRResult]] = {}
    with open(path, "r", encoding="utf-8") as f:
        for ln in f:
            if not ln.strip():
                continue
            obj = json.loads(ln)
            rid = obj["record_id"]
            if rid in valid_ids:
                cache[rid] = [PageOCRResult.from_dict(p) for p in obj["pages"]]
    return cache


def eval_slice(
    records: List[Dict[str, Any]],
    cache: Dict[str, List[PageOCRResult]],
    gst_labels: Dict[str, Dict[str, Any]],
    wild_items_gt: Dict[str, List[str]],
    use_v3_table: bool,
) -> Dict[str, Any]:
    desc_tp = desc_fp = desc_fn = 0
    qty_gt = qty_tp = 0
    up_gt = up_tp = 0
    lt_gt = lt_tp = 0
    gt_tot = tp_tot = 0
    total_gt_rows = 0
    complete_rows_ok = 0

    for rec in records:
        rid = rec["record_id"]
        if rid not in cache:
            continue
        pages = cache[rid]
        out_v1 = extract_invoice_from_ocr(pages, rid)
        pred_items = extract_table_v3(pages, rid) if use_v3_table else out_v1["line_items"]

        gt_lbl = gst_labels.get(rid) or {}
        if gt_lbl:
            gt_total = (gt_lbl.get("totals") or {}).get("grand_total")
            if gt_total is not None and str(gt_total).strip():
                gt_tot += 1
                if _match_amount(out_v1["financial_summary"]["grand_total"]["value"], gt_total, tol=1.0):
                    tp_tot += 1

        if gt_lbl and gt_lbl.get("line_items"):
            matched_pred = set()
            for gi in gt_lbl["line_items"]:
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

        elif rid in wild_items_gt:
            gt_total = rec.get("invoice_total")
            if gt_total is not None and str(gt_total).strip():
                gt_tot += 1
                if _match_amount(out_v1["financial_summary"]["grand_total"]["value"], gt_total, tol=1.0):
                    tp_tot += 1
            matched_pred = set()
            for g in wild_items_gt[rid]:
                total_gt_rows += 1
                best_j, best_sc = None, 0.0
                for j, pi in enumerate(pred_items):
                    if j in matched_pred:
                        continue
                    sc = fuzz.token_set_ratio(_norm_str(g), _norm_str(pi.get("description")))
                    if sc > best_sc:
                        best_sc = sc
                        best_j = j
                if best_j is not None and best_sc >= 65.0:
                    matched_pred.add(best_j)
                    desc_tp += 1
                    complete_rows_ok += 1
                else:
                    desc_fn += 1
            desc_fp += max(0, len(pred_items) - len(matched_pred))

    p, r, f1 = _prf(desc_tp, desc_fp, desc_fn)
    return {
        "n_docs": len(records),
        "desc_precision": p,
        "desc_recall": r,
        "desc_f1": f1,
        "qty_acc": round(qty_tp / max(1, qty_gt), 4) if qty_gt else None,
        "qty_tp_gt": f"{qty_tp}/{qty_gt}" if qty_gt else "-",
        "unit_price_acc": round(up_tp / max(1, up_gt), 4) if up_gt else None,
        "unit_price_tp_gt": f"{up_tp}/{up_gt}" if up_gt else "-",
        "line_total_acc": round(lt_tp / max(1, lt_gt), 4) if lt_gt else None,
        "line_total_tp_gt": f"{lt_tp}/{lt_gt}" if lt_gt else "-",
        "complete_row_acc": round(complete_rows_ok / max(1, total_gt_rows), 4),
        "complete_rows": f"{complete_rows_ok}/{total_gt_rows}",
        "grand_total_acc": round(tp_tot / max(1, gt_tot), 4) if gt_tot else None,
    }


def main():
    raw_dir = Path("C:/LoanTrack_data/raw")
    manifest = [json.loads(ln) for ln in open("ml/data/interim/ocr_bench_300.jsonl", encoding="utf-8") if ln.strip()]
    gst_test = [m for m in manifest if m["source_dataset"] == "Divya52/indian-gst-invoices"]
    wild_sample = [m for m in manifest if m["source_dataset"] == "WildReceipt"][:30]
    targets = gst_test + wild_sample
    target_ids = {m["record_id"] for m in targets}

    ds = load_from_disk(str(raw_dir / "indian_gst_invoices" / "synthetic"))["train"]
    gst_labels: Dict[str, Dict[str, Any]] = {}
    gst_levels: Dict[str, str] = {}
    for r in ds:
        rid = f"gst_{r['id']}"
        if rid in target_ids:
            gst_labels[rid] = json.loads(r["label"])
            gst_levels[rid] = str(r.get("level", "unknown"))

    wild_items_gt: Dict[str, List[str]] = {}
    wild_test = raw_dir / "wildreceipt" / "wildreceipt" / "test.txt"
    with open(wild_test, "r", encoding="utf-8") as f:
        for idx, ln in enumerate(f):
            if ln.strip():
                obj = json.loads(ln)
                wild_items_gt[f"wild_{idx}"] = [
                    str(a.get("text", "")).strip() for a in obj.get("annotations", []) if a.get("label") == 11 and str(a.get("text", "")).strip()
                ]

    v1_cache = load_cache(Path("ml/data/interim/ocr_cache_bench_300.jsonl"), target_ids)
    v2_cache = load_cache(Path("ml/data/interim/ocr_cache_v2_deskew_test.jsonl"), target_ids)

    # V3 Routed OCR Cache: uses quality + document_router to select deskew vs original (no GT!)
    v3_cache: Dict[str, List[PageOCRResult]] = {}
    route_counts: Dict[str, int] = {}
    for m in targets:
        rid = m["record_id"]
        q = assess_image_quality(m["image_path"])
        toks = v1_cache[rid][0].tokens if rid in v1_cache and v1_cache[rid] else []
        rt = classify_document_type(q, toks)
        dt = rt["document_type"]
        route_counts[dt] = route_counts.get(dt, 0) + 1
        if dt in ("structured_photo", "flat_scan") and rid in v2_cache:
            v3_cache[rid] = v2_cache[rid]
        else:
            v3_cache[rid] = v1_cache[rid]

    slices = {
        "gst_all": gst_test,
        "gst_clean": [m for m in gst_test if gst_levels.get(m["record_id"]) == "clean"],
        "gst_scan": [m for m in gst_test if gst_levels.get(m["record_id"]) == "scan"],
        "gst_photo": [m for m in gst_test if gst_levels.get(m["record_id"]) == "photo"],
        "wildreceipt_30": wild_sample,
    }

    rows_out = []
    for s_name, s_recs in slices.items():
        m_v1 = eval_slice(s_recs, v1_cache, gst_labels, wild_items_gt, use_v3_table=False)
        m_v2 = eval_slice(s_recs, v2_cache, gst_labels, wild_items_gt, use_v3_table=False)
        m_v3 = eval_slice(s_recs, v3_cache, gst_labels, wild_items_gt, use_v3_table=True)
        for ver, met in [("V1_baseline", m_v1), ("V2_deskew_only", m_v2), ("V3_routed_table", m_v3)]:
            rows_out.append({"slice": s_name, "version": ver, **met})

    out_dir = Path("ml/reports/phase12")
    out_dir.mkdir(parents=True, exist_ok=True)
    with open(out_dir / "v1_v2_v3_comparison.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows_out[0].keys()))
        w.writeheader()
        w.writerows(rows_out)

    summary = {"route_counts": route_counts, "results": rows_out}
    with open(out_dir / "v1_v2_v3_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print("Route counts:", route_counts)
    for r in rows_out:
        print(
            f"{r['slice']:15s} | {r['version']:16s} | descF1={r['desc_f1']:.4f} | "
            f"qty={r['qty_acc']} | up={r['unit_price_acc']} | tot={r['line_total_acc']} | "
            f"completeRow={r['complete_row_acc']:.4f} ({r['complete_rows']})"
        )


if __name__ == "__main__":
    main()

"""Phase 13: V1 vs V2 vs V3 vs V4 (RF Document Router + Receipt Intelligence) Held-Out & Unseen Evaluation."""

import csv
import json
import time
from pathlib import Path
from typing import Any, Dict, List

from datasets import load_from_disk
from rapidfuzz import fuzz
from sklearn.metrics import confusion_matrix, f1_score

from ml.src.document_routing.router_pipeline import route_document
from ml.src.evaluation.phase3_eval import _match_amount, _norm_str, _prf
from ml.src.extraction.extraction_pipeline import extract_invoice_from_ocr
from ml.src.ocr.token_schema import PageOCRResult
from ml.src.receipt_intelligence.receipt_extractor import extract_receipt_items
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


def eval_version(
    records: List[Dict[str, Any]],
    cache_map: Dict[str, List[PageOCRResult]],
    gst_labels: Dict[str, Dict[str, Any]],
    wild_items_gt: Dict[str, List[str]],
    mode: str,
    route_preds: Dict[str, str] | None = None,
) -> Dict[str, Any]:
    desc_tp = desc_fp = desc_fn = 0
    qty_gt = qty_tp = 0
    up_gt = up_tp = 0
    lt_gt = lt_tp = 0
    total_gt_rows = 0
    complete_rows_ok = 0

    for rec in records:
        rid = rec["record_id"]
        if rid not in cache_map:
            continue
        pages = cache_map[rid]

        if mode == "V1" or mode == "V2":
            pred_items = extract_invoice_from_ocr(pages, rid)["line_items"]
        elif mode == "V3":
            pred_items = extract_table_v3(pages, rid)
        elif mode == "V4":
            dt = (route_preds or {}).get(rid, "STRUCTURED_INVOICE")
            if dt == "FOLDED_RECEIPT":
                pred_items = extract_receipt_items(pages)
            else:
                pred_items = extract_table_v3(pages, rid)
        else:
            pred_items = []

        gt_lbl = gst_labels.get(rid) or {}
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
        "unit_price_acc": round(up_tp / max(1, up_gt), 4) if up_gt else None,
        "line_total_acc": round(lt_tp / max(1, lt_gt), 4) if lt_gt else None,
        "complete_row_acc": round(complete_rows_ok / max(1, total_gt_rows), 4),
        "complete_rows": f"{complete_rows_ok}/{total_gt_rows}",
    }


def main():
    raw_dir = Path("C:/LoanTrack_data/raw")
    manifest = [json.loads(ln) for ln in open("ml/data/interim/ocr_bench_300.jsonl", encoding="utf-8") if ln.strip()]
    gst_test = [m for m in manifest if m["source_dataset"] == "Divya52/indian-gst-invoices"]
    wild_30 = [m for m in manifest if m["source_dataset"] == "WildReceipt"][:30]
    wild_unseen_70 = [m for m in manifest if m["source_dataset"] == "WildReceipt"][30:]
    all_recs = gst_test + wild_30 + wild_unseen_70
    all_ids = {m["record_id"] for m in all_recs}

    ds = load_from_disk(str(raw_dir / "indian_gst_invoices" / "synthetic"))["train"]
    gst_labels: Dict[str, Dict[str, Any]] = {}
    gst_levels: Dict[str, str] = {}
    gst_layouts: Dict[str, str] = {}
    for r in ds:
        rid = f"gst_{r['id']}"
        if rid in all_ids:
            gst_labels[rid] = json.loads(r["label"])
            gst_levels[rid] = str(r.get("level", "unknown"))
            gst_layouts[rid] = str(r.get("layout", "unknown"))

    wild_items_gt: Dict[str, List[str]] = {}
    wild_test = raw_dir / "wildreceipt" / "wildreceipt" / "test.txt"
    with open(wild_test, "r", encoding="utf-8") as f:
        for idx, ln in enumerate(f):
            if ln.strip():
                obj = json.loads(ln)
                wild_items_gt[f"wild_{idx}"] = [
                    str(a.get("text", "")).strip() for a in obj.get("annotations", []) if a.get("label") == 11 and str(a.get("text", "")).strip()
                ]

    v1_cache = load_cache(Path("ml/data/interim/ocr_cache_bench_300.jsonl"), all_ids)
    v2_cache = load_cache(Path("ml/data/interim/ocr_cache_v2_deskew_test.jsonl"), all_ids)

    # Run Phase 13 RF Router on all held-out & unseen docs (pure image features, no GT!)
    t0 = time.perf_counter()
    route_preds: Dict[str, str] = {}
    route_true: List[str] = []
    route_pred_list: List[str] = []
    v4_cache: Dict[str, List[PageOCRResult]] = {}

    for m in all_recs:
        rid = m["record_id"]
        rt = route_document(m["image_path"], tokens=None, use_learned=True)
        dt = rt["document_type"]
        route_preds[rid] = dt

        # Ground-truth document type for router held-out evaluation
        if rid.startswith("wild_"):
            true_dt = "FOLDED_RECEIPT"
        else:
            lvl = gst_levels.get(rid, "clean")
            lay = gst_layouts.get(rid, "classic")
            if lay == "thermal" and lvl != "photo":
                true_dt = "THERMAL_RECEIPT"
            elif lvl == "clean":
                true_dt = "STRUCTURED_INVOICE"
            elif lvl == "scan":
                true_dt = "FLAT_SCAN"
            else:
                true_dt = "MOBILE_INVOICE_PHOTO"
        route_true.append(true_dt)
        route_pred_list.append(dt)

        if dt in ("FLAT_SCAN", "MOBILE_INVOICE_PHOTO") and rid in v2_cache:
            v4_cache[rid] = v2_cache[rid]
        else:
            v4_cache[rid] = v1_cache[rid]

    router_ms = round((time.perf_counter() - t0) * 1000.0 / len(all_recs), 2)
    router_f1 = round(float(f1_score(route_true, route_pred_list, average="macro", zero_division=0)), 4)
    labels = sorted(list(set(route_true) | set(route_pred_list)))
    cm = confusion_matrix(route_true, route_pred_list, labels=labels).tolist()

    slices = {
        "gst_all": gst_test,
        "gst_clean": [m for m in gst_test if gst_levels.get(m["record_id"]) == "clean"],
        "gst_scan": [m for m in gst_test if gst_levels.get(m["record_id"]) == "scan"],
        "gst_photo": [m for m in gst_test if gst_levels.get(m["record_id"]) == "photo"],
        "wildreceipt_30": wild_30,
        "wildreceipt_unseen_70": wild_unseen_70,
    }

    rows_out = []
    for s_name, s_recs in slices.items():
        if s_name != "wildreceipt_unseen_70":
            m_v1 = eval_version(s_recs, v1_cache, gst_labels, wild_items_gt, "V1")
            m_v2 = eval_version(s_recs, v2_cache, gst_labels, wild_items_gt, "V2")
            m_v3 = eval_version(s_recs, v4_cache, gst_labels, wild_items_gt, "V3")
            m_v4 = eval_version(s_recs, v4_cache, gst_labels, wild_items_gt, "V4", route_preds=route_preds)
            for ver, met in [("V1", m_v1), ("V2", m_v2), ("V3", m_v3), ("V4", m_v4)]:
                rows_out.append({"slice": s_name, "version": ver, **met})
        else:
            m_v1 = eval_version(s_recs, v1_cache, gst_labels, wild_items_gt, "V1")
            m_v4 = eval_version(s_recs, v4_cache, gst_labels, wild_items_gt, "V4", route_preds=route_preds)
            for ver, met in [("V1", m_v1), ("V4", m_v4)]:
                rows_out.append({"slice": s_name, "version": ver, **met})

    out_dir = Path("ml/reports/phase13")
    out_dir.mkdir(parents=True, exist_ok=True)
    with open(out_dir / "v1_v2_v3_v4_comparison.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows_out[0].keys()))
        w.writeheader()
        w.writerows(rows_out)

    with open(out_dir / "heldout_router_eval.json", "w", encoding="utf-8") as f:
        json.dump({
            "n_docs": len(all_recs),
            "router_macro_f1": router_f1,
            "router_ms_per_doc": router_ms,
            "labels": labels,
            "confusion_matrix": cm,
        }, f, indent=2)

    print(f"Held-out RF Router Macro F1={router_f1} ({router_ms} ms/doc)")
    for r in rows_out:
        print(
            f"{r['slice']:22s} | {r['version']:3s} | descF1={r['desc_f1']:.4f} | "
            f"qty={r['qty_acc']} | up={r['unit_price_acc']} | tot={r['line_total_acc']} | "
            f"completeRow={r['complete_row_acc']:.4f} ({r['complete_rows']})"
        )


if __name__ == "__main__":
    main()

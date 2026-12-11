"""Dataset-specific Phase 3 evaluation for header & line-item extraction."""

import argparse
import csv
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from rapidfuzz import fuzz

from ml.src.extraction.extraction_pipeline import extract_invoice_from_ocr
from ml.src.extraction.field_normalizer import (
    normalize_date,
    normalize_whitespace,
    parse_amount_with_comma_decimal,
)
from ml.src.ocr.token_schema import PageOCRResult


def _norm_str(s: Optional[str]) -> str:
    return normalize_whitespace(str(s or "")).lower()


def _match_vendor(pred: Optional[str], gt: Optional[str]) -> bool:
    p, g = _norm_str(pred), _norm_str(gt)
    if not p or not g:
        return False
    return p == g or g in p or p in g or fuzz.token_set_ratio(p, g) >= 82


def _match_amount(pred: Any, gt: Any, tol: float = 1.0) -> bool:
    p = parse_amount_with_comma_decimal(str(pred)) if pred is not None else None
    g = parse_amount_with_comma_decimal(str(gt)) if gt is not None else None
    if p is None or g is None:
        return False
    return abs(p - g) <= tol


def _prf(tp: int, fp: int, fn: int) -> Tuple[float, float, float]:
    prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = 2 * prec * rec / (prec + rec) if (prec + rec) > 0 else 0.0
    return round(prec, 4), round(rec, 4), round(f1, 4)


def evaluate_records(
    manifest_records: List[Dict[str, Any]],
    ocr_cache: Dict[str, List[PageOCRResult]],
    raw_dir: Path,
) -> Dict[str, Any]:
    # Load extra GT for indian-gst-invoices (line_items, gstin) & wildreceipt (Prod_item_value)
    gst_labels: Dict[str, Dict[str, Any]] = {}
    gst_ds_path = raw_dir / "indian_gst_invoices" / "synthetic"
    if gst_ds_path.exists():
        from datasets import load_from_disk
        ds = load_from_disk(str(gst_ds_path))["train"]
        for r in ds:
            gst_labels[f"gst_{r['id']}"] = json.loads(r["label"])

    wild_items_gt: Dict[str, List[str]] = {}
    wild_test = raw_dir / "wildreceipt" / "wildreceipt" / "test.txt"
    if wild_test.exists():
        with open(wild_test, "r", encoding="utf-8") as f:
            for idx, line in enumerate(f):
                if line.strip():
                    obj = json.loads(line)
                    items = [str(a.get("text", "")).strip() for a in obj.get("annotations", []) if a.get("label") == 11 and str(a.get("text", "")).strip()]
                    wild_items_gt[f"wild_{idx}"] = items

    metrics_rows: List[Dict[str, Any]] = []
    samples: List[Dict[str, Any]] = []
    failures: List[Dict[str, Any]] = []

    by_ds: Dict[str, List[Dict[str, Any]]] = {}
    for rec in manifest_records:
        by_ds.setdefault(rec["source_dataset"], []).append(rec)

    for ds_name, recs in by_ds.items():
        # Field counters: (gt_present, pred_present, exact_or_norm_match)
        stats: Dict[str, Dict[str, int]] = {
            "supplier_name": {"gt": 0, "pred": 0, "tp": 0},
            "supplier_gstin": {"gt": 0, "pred": 0, "tp": 0},
            "invoice_number": {"gt": 0, "pred": 0, "tp": 0},
            "invoice_date": {"gt": 0, "pred": 0, "tp": 0},
            "grand_total": {"gt": 0, "pred": 0, "tp": 0},
            "line_item_desc": {"tp": 0, "fp": 0, "fn": 0},
            "line_item_qty": {"gt": 0, "tp": 0},
            "line_item_unit_price": {"gt": 0, "tp": 0},
            "line_item_total": {"gt": 0, "tp": 0},
        }

        for rec in recs:
            rid = rec["record_id"]
            if rid not in ocr_cache:
                continue
            out = extract_invoice_from_ocr(ocr_cache[rid], rid)
            if len(samples) < 9 and len([s for s in samples if s["source_dataset"] == ds_name]) < 3:
                samples.append({"source_dataset": ds_name, "extraction": out})

            # Ground truth resolution
            gt_lbl = rec.get("label") or gst_labels.get(rid) or {}
            gt_vendor = (gt_lbl.get("supplier") or {}).get("name") if gt_lbl else rec.get("supplier_name")
            gt_gstin = (gt_lbl.get("supplier") or {}).get("gstin") if gt_lbl else rec.get("supplier_gstin")
            gt_inv_no = gt_lbl.get("invoice_number") if gt_lbl else rec.get("invoice_number")
            gt_date = gt_lbl.get("invoice_date") if gt_lbl else rec.get("invoice_date")
            gt_total = (gt_lbl.get("totals") or {}).get("grand_total") if gt_lbl else rec.get("invoice_total")

            pred_vendor = out["supplier"]["name"]["value"]
            pred_gstin = out["supplier"]["gstin"]["value"]
            pred_inv_no = out["invoice"]["number"]["value"]
            pred_date = out["invoice"]["date"]["value"]
            pred_total = out["financial_summary"]["grand_total"]["value"]

            if gt_vendor:
                stats["supplier_name"]["gt"] += 1
                if pred_vendor:
                    stats["supplier_name"]["pred"] += 1
                if _match_vendor(pred_vendor, gt_vendor):
                    stats["supplier_name"]["tp"] += 1
                else:
                    failures.append({"dataset": ds_name, "record_id": rid, "field": "supplier_name", "gt": gt_vendor, "pred": pred_vendor})

            if gt_gstin:
                stats["supplier_gstin"]["gt"] += 1
                if pred_gstin:
                    stats["supplier_gstin"]["pred"] += 1
                if _norm_str(pred_gstin) == _norm_str(gt_gstin):
                    stats["supplier_gstin"]["tp"] += 1
                else:
                    failures.append({"dataset": ds_name, "record_id": rid, "field": "supplier_gstin", "gt": gt_gstin, "pred": pred_gstin})

            if gt_inv_no:
                stats["invoice_number"]["gt"] += 1
                if pred_inv_no:
                    stats["invoice_number"]["pred"] += 1
                if _norm_str(pred_inv_no) == _norm_str(gt_inv_no):
                    stats["invoice_number"]["tp"] += 1
                else:
                    failures.append({"dataset": ds_name, "record_id": rid, "field": "invoice_number", "gt": gt_inv_no, "pred": pred_inv_no})

            if gt_date:
                gt_d_norm = normalize_date(str(gt_date))
                if gt_d_norm:
                    stats["invoice_date"]["gt"] += 1
                    if pred_date:
                        stats["invoice_date"]["pred"] += 1
                    if pred_date == gt_d_norm:
                        stats["invoice_date"]["tp"] += 1
                    else:
                        failures.append({"dataset": ds_name, "record_id": rid, "field": "invoice_date", "gt": gt_d_norm, "pred": pred_date})

            if gt_total is not None and str(gt_total).strip():
                stats["grand_total"]["gt"] += 1
                if pred_total is not None:
                    stats["grand_total"]["pred"] += 1
                if _match_amount(pred_total, gt_total, tol=1.0):
                    stats["grand_total"]["tp"] += 1
                else:
                    failures.append({"dataset": ds_name, "record_id": rid, "field": "grand_total", "gt": gt_total, "pred": pred_total})

            # Line-item evaluation
            if gt_lbl and gt_lbl.get("line_items"):
                gt_items = gt_lbl["line_items"]
                pred_items = out["line_items"]
                matched_pred = set()
                for gi in gt_items:
                    g_desc = _norm_str(gi.get("description"))
                    best_j, best_score = None, 0.0
                    for j, pi in enumerate(pred_items):
                        if j in matched_pred:
                            continue
                        sc = fuzz.token_set_ratio(g_desc, _norm_str(pi.get("description")))
                        if sc > best_score:
                            best_score = sc
                            best_j = j
                    if best_j is not None and best_score >= 65.0:
                        matched_pred.add(best_j)
                        stats["line_item_desc"]["tp"] += 1
                        pi = pred_items[best_j]
                        if gi.get("quantity") is not None:
                            stats["line_item_qty"]["gt"] += 1
                            if pi.get("quantity") is not None and abs(float(pi["quantity"]) - float(gi["quantity"])) <= 0.01:
                                stats["line_item_qty"]["tp"] += 1
                        if gi.get("rate") is not None:
                            stats["line_item_unit_price"]["gt"] += 1
                            if _match_amount(pi.get("unit_price"), gi.get("rate"), tol=1.0):
                                stats["line_item_unit_price"]["tp"] += 1
                        g_lt = gi.get("total") if gi.get("total") is not None else gi.get("taxable_value")
                        if g_lt is not None:
                            stats["line_item_total"]["gt"] += 1
                            if _match_amount(pi.get("line_total"), g_lt, tol=1.0):
                                stats["line_item_total"]["tp"] += 1
                    else:
                        stats["line_item_desc"]["fn"] += 1
                stats["line_item_desc"]["fp"] += max(0, len(pred_items) - len(matched_pred))

            elif ds_name == "WildReceipt" and rid in wild_items_gt:
                gt_descs = wild_items_gt[rid]
                pred_items = out["line_items"]
                matched_pred = set()
                for gd in gt_descs:
                    best_j, best_score = None, 0.0
                    for j, pi in enumerate(pred_items):
                        if j in matched_pred:
                            continue
                        sc = fuzz.token_set_ratio(_norm_str(gd), _norm_str(pi.get("description")))
                        if sc > best_score:
                            best_score = sc
                            best_j = j
                    if best_j is not None and best_score >= 65.0:
                        matched_pred.add(best_j)
                        stats["line_item_desc"]["tp"] += 1
                    else:
                        stats["line_item_desc"]["fn"] += 1
                stats["line_item_desc"]["fp"] += max(0, len(pred_items) - len(matched_pred))

        # Summarize dataset metrics
        for fld in ["supplier_name", "supplier_gstin", "invoice_number", "invoice_date", "grand_total"]:
            s = stats[fld]
            if s["gt"] > 0:
                prec = s["tp"] / s["pred"] if s["pred"] > 0 else 0.0
                rec = s["tp"] / s["gt"]
                f1 = 2 * prec * rec / (prec + rec) if (prec + rec) > 0 else 0.0
                metrics_rows.append({
                    "dataset": ds_name,
                    "field": fld,
                    "gt_count": s["gt"],
                    "pred_count": s["pred"],
                    "exact_or_norm_tp": s["tp"],
                    "norm_accuracy_recall": round(rec, 4),
                    "precision": round(prec, 4),
                    "f1": round(f1, 4),
                })

        li = stats["line_item_desc"]
        if (li["tp"] + li["fn"]) > 0:
            prec, rec, f1 = _prf(li["tp"], li["fp"], li["fn"])
            metrics_rows.append({
                "dataset": ds_name,
                "field": "line_item_description",
                "gt_count": li["tp"] + li["fn"],
                "pred_count": li["tp"] + li["fp"],
                "exact_or_norm_tp": li["tp"],
                "norm_accuracy_recall": rec,
                "precision": prec,
                "f1": f1,
            })

        for fld in ["line_item_qty", "line_item_unit_price", "line_item_total"]:
            s = stats[fld]
            if s["gt"] > 0:
                acc = s["tp"] / s["gt"]
                metrics_rows.append({
                    "dataset": ds_name,
                    "field": fld,
                    "gt_count": s["gt"],
                    "pred_count": s["gt"],
                    "exact_or_norm_tp": s["tp"],
                    "norm_accuracy_recall": round(acc, 4),
                    "precision": round(acc, 4),
                    "f1": round(acc, 4),
                })

    return {"metrics": metrics_rows, "samples": samples, "failures": failures}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--ocr-cache", required=True)
    parser.add_argument("--raw-dir", default="C:/LoanTrack_data/raw")
    parser.add_argument("--out-csv", required=True)
    parser.add_argument("--out-samples", required=True)
    parser.add_argument("--out-failures", required=True)
    args = parser.parse_args()

    manifest_records = [json.loads(ln) for ln in open(args.manifest, encoding="utf-8") if ln.strip()]
    ocr_cache: Dict[str, List[PageOCRResult]] = {}
    with open(args.ocr_cache, "r", encoding="utf-8") as f:
        for ln in f:
            if ln.strip():
                obj = json.loads(ln)
                ocr_cache[obj["record_id"]] = [PageOCRResult.from_dict(p) for p in obj["pages"]]

    res = evaluate_records(manifest_records, ocr_cache, Path(args.raw_dir))

    if res["metrics"]:
        Path(args.out_csv).parent.mkdir(parents=True, exist_ok=True)
        with open(args.out_csv, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(res["metrics"][0].keys()))
            w.writeheader()
            w.writerows(res["metrics"])

    with open(args.out_samples, "w", encoding="utf-8") as f:
        json.dump(res["samples"], f, indent=2, ensure_ascii=False)

    with open(args.out_failures, "w", encoding="utf-8") as f:
        json.dump(res["failures"][:100], f, indent=2, ensure_ascii=False)

    print(json.dumps(res["metrics"], indent=2))


if __name__ == "__main__":
    main()

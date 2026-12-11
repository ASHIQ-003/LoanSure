"""Phase 11: Evaluate V1 (original) vs V2 (deskew_image) on identical held-out test records."""

import csv
import json
from pathlib import Path
from typing import Any, Dict, List

from datasets import load_from_disk

from ml.src.evaluation.phase3_eval import evaluate_records
from ml.src.ocr.token_schema import PageOCRResult


def load_ocr_cache(path: Path, valid_ids: set) -> Dict[str, List[PageOCRResult]]:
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


def main():
    raw_dir = Path("C:/LoanTrack_data/raw")
    manifest = [json.loads(ln) for ln in open("ml/data/interim/ocr_bench_300.jsonl", encoding="utf-8") if ln.strip()]
    gst_test = [m for m in manifest if m["source_dataset"] == "Divya52/indian-gst-invoices"]
    wild_sample = [m for m in manifest if m["source_dataset"] == "WildReceipt"][:30]
    targets = gst_test + wild_sample
    target_ids = {m["record_id"] for m in targets}

    # Load condition/template metadata from Divya52/indian-gst-invoices
    ds = load_from_disk(str(raw_dir / "indian_gst_invoices" / "synthetic"))["train"]
    gst_meta: Dict[str, Dict[str, str]] = {}
    for r in ds:
        rid = f"gst_{r['id']}"
        if rid in target_ids:
            gst_meta[rid] = {
                "condition": str(r.get("level", "unknown")),
                "template": str(r.get("layout", "unknown")),
            }

    v1_cache = load_ocr_cache(Path("ml/data/interim/ocr_cache_bench_300.jsonl"), target_ids)
    v2_cache = load_ocr_cache(Path("ml/data/interim/ocr_cache_v2_deskew_test.jsonl"), target_ids)

    # Also build skew angle summary from V2 cache
    skew_angles = []
    with open("ml/data/interim/ocr_cache_v2_deskew_test.jsonl", "r", encoding="utf-8") as f:
        for ln in f:
            if ln.strip():
                obj = json.loads(ln)
                skew_angles.append(abs(float(obj.get("skew_deg", 0.0))))

    # Evaluate overall (Divya52/indian-gst-invoices n=100 + WildReceipt n=30)
    v1_overall = evaluate_records(targets, v1_cache, raw_dir)["metrics"]
    v2_overall = evaluate_records(targets, v2_cache, raw_dir)["metrics"]

    # Evaluate GST subsets by condition and template
    cond_records = []
    tmpl_records = []
    for m in gst_test:
        rid = m["record_id"]
        meta = gst_meta.get(rid, {"condition": "unknown", "template": "unknown"})
        c_rec = dict(m)
        c_rec["source_dataset"] = f"gst_cond::{meta['condition']}"
        cond_records.append(c_rec)

        t_rec = dict(m)
        t_rec["source_dataset"] = f"gst_tmpl::{meta['template']}"
        tmpl_records.append(t_rec)

    v1_cond = evaluate_records(cond_records, v1_cache, raw_dir)["metrics"]
    v2_cond = evaluate_records(cond_records, v2_cache, raw_dir)["metrics"]

    v1_tmpl = evaluate_records(tmpl_records, v1_cache, raw_dir)["metrics"]
    v2_tmpl = evaluate_records(tmpl_records, v2_cache, raw_dir)["metrics"]

    # Index and combine into comparison table
    def to_map(rows: List[Dict[str, Any]]) -> Dict[tuple, Dict[str, Any]]:
        return {(r["dataset"], r["field"]): r for r in rows}

    v1_all = to_map(v1_overall + v1_cond + v1_tmpl)
    v2_all = to_map(v2_overall + v2_cond + v2_tmpl)

    comparison_rows = []
    for key in sorted(v1_all.keys()):
        r1 = v1_all[key]
        r2 = v2_all.get(key, {})
        comparison_rows.append({
            "dataset_or_slice": key[0],
            "field": key[1],
            "gt_count": r1["gt_count"],
            "v1_tp": r1["exact_or_norm_tp"],
            "v1_recall": r1["norm_accuracy_recall"],
            "v1_precision": r1["precision"],
            "v1_f1": r1["f1"],
            "v2_tp": r2.get("exact_or_norm_tp", 0),
            "v2_recall": r2.get("norm_accuracy_recall", 0.0),
            "v2_precision": r2.get("precision", 0.0),
            "v2_f1": r2.get("f1", 0.0),
            "delta_f1": round(float(r2.get("f1", 0.0)) - float(r1["f1"]), 4),
            "delta_recall": round(float(r2.get("norm_accuracy_recall", 0.0)) - float(r1["norm_accuracy_recall"]), 4),
        })

    out_dir = Path("ml/reports/phase11")
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = out_dir / "v1_vs_v2_comparison.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(comparison_rows[0].keys()))
        w.writeheader()
        w.writerows(comparison_rows)

    summary = {
        "n_gst_test": len(gst_test),
        "n_wild_sample": len(wild_sample),
        "n_v2_cached": len(v2_cache),
        "nonzero_skew_count": sum(1 for a in skew_angles if a >= 0.6),
        "max_abs_skew_deg": max(skew_angles) if skew_angles else 0.0,
        "comparison_rows": comparison_rows,
    }
    json_path = out_dir / "v1_vs_v2_summary.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    # Print key photo/clean/overall line_item_description & grand_total rows
    for row in comparison_rows:
        if row["field"] in {"line_item_description", "line_item_qty", "line_item_unit_price", "line_item_total", "grand_total"}:
            if row["dataset_or_slice"] in {"Divya52/indian-gst-invoices", "WildReceipt", "gst_cond::clean", "gst_cond::scan", "gst_cond::photo"}:
                print(
                    f"{row['dataset_or_slice']:28s} | {row['field']:22s} | "
                    f"V1 F1={row['v1_f1']:.4f} ({row['v1_tp']}/{row['gt_count']}) -> "
                    f"V2 F1={row['v2_f1']:.4f} ({row['v2_tp']}/{row['gt_count']}) | "
                    f"dF1={row['delta_f1']:+.4f}"
                )


if __name__ == "__main__":
    main()

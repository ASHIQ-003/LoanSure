"""Phase 10: Cross-layout & degradation-level audit on held-out OCR/extraction results."""

import json
from collections import defaultdict
from pathlib import Path

from datasets import load_from_disk

from ml.src.evaluation.phase3_eval import _match_amount, _norm_str
from ml.src.extraction.extraction_pipeline import extract_invoice_from_ocr
from ml.src.ocr.token_schema import PageOCRResult


def main():
    ds = load_from_disk("C:/LoanTrack_data/raw/indian_gst_invoices/synthetic")["train"]
    gt_map = {
        "gst_" + r["id"]: (r.get("layout"), r.get("level"), json.loads(r["label"]))
        for r in ds
        if r.get("split") == "test"
    }
    cache = {}
    with open("ml/data/interim/ocr_cache_bench_300.jsonl", "r", encoding="utf-8") as f:
        for ln in f:
            if ln.strip():
                obj = json.loads(ln)
                cache[obj["record_id"]] = [PageOCRResult.from_dict(p) for p in obj["pages"]]

    by_layout = defaultdict(lambda: {"n": 0, "total_ok": 0, "inv_ok": 0, "li_extracted": 0, "li_gt": 0})
    by_level = defaultdict(lambda: {"n": 0, "total_ok": 0, "inv_ok": 0, "li_extracted": 0, "li_gt": 0})

    for rid, (layout, level, lbl) in gt_map.items():
        if rid not in cache:
            continue
        out = extract_invoice_from_ocr(cache[rid], rid)
        t_ok = int(_match_amount(out["financial_summary"]["grand_total"]["value"], lbl["totals"]["grand_total"]))
        i_ok = int(_norm_str(out["invoice"]["number"]["value"]) == _norm_str(lbl["invoice_number"]))
        li_ext = len(out["line_items"])
        li_gt = len(lbl.get("line_items", []))

        for bucket, key in [(by_layout, layout), (by_level, level)]:
            bucket[key]["n"] += 1
            bucket[key]["total_ok"] += t_ok
            bucket[key]["inv_ok"] += i_ok
            bucket[key]["li_extracted"] += li_ext
            bucket[key]["li_gt"] += li_gt

    for bucket in (by_layout, by_level):
        for k, v in bucket.items():
            v["total_acc"] = round(v["total_ok"] / max(1, v["n"]), 4)
            v["inv_acc"] = round(v["inv_ok"] / max(1, v["n"]), 4)

    res = {"by_layout": dict(by_layout), "by_level": dict(by_level)}
    Path("ml/reports/phase10").mkdir(parents=True, exist_ok=True)
    with open("ml/reports/phase10/ocr_layout_audit.json", "w", encoding="utf-8") as f:
        json.dump(res, f, indent=2)
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()

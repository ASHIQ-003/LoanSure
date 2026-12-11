"""Dataset adapters and integrity validator for LoanTrack OCR benchmark."""

import argparse
import json
from pathlib import Path
from typing import Any, Dict, List

from datasets import load_from_disk
from PIL import Image


def safe_save_image(img: Image.Image, out_path: Path) -> bool:
    try:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        if img.mode != "RGB":
            img = img.convert("RGB")
        img.save(out_path, format="JPEG", quality=95)
        return True
    except Exception:
        return False


def adapt_indian_gst_test(raw_dir: Path, img_out_dir: Path, limit: int = 100) -> Dict[str, Any]:
    ds = load_from_disk(str(raw_dir / "indian_gst_invoices" / "synthetic"))["train"]
    test_rows = [r for r in ds if r.get("split") == "test"]
    records: List[Dict[str, Any]] = []
    corrupt = 0
    for idx, row in enumerate(test_rows[:limit]):
        out_img = img_out_dir / "indian_gst" / f"{row['id']}.jpg"
        if not safe_save_image(row["image"], out_img):
            corrupt += 1
            continue
        lbl = json.loads(row["label"])
        records.append({
            "record_id": f"gst_{row['id']}",
            "document_id": row["id"],
            "source_dataset": "Divya52/indian-gst-invoices",
            "origin": "synthetic",
            "split": "test",
            "language": "en",
            "layout": row.get("layout"),
            "level": row.get("level"),
            "image_path": str(out_img),
            "has_full_transcript": False,
            "full_text_gt": None,
            "supplier_name": (lbl.get("supplier") or {}).get("name"),
            "supplier_gstin": (lbl.get("supplier") or {}).get("gstin"),
            "invoice_number": lbl.get("invoice_number"),
            "invoice_date": lbl.get("invoice_date"),
            "invoice_total": (lbl.get("totals") or {}).get("grand_total"),
        })
    return {
        "dataset": "Divya52/indian-gst-invoices",
        "total_test_available": len(test_rows),
        "exported": len(records),
        "corrupt": corrupt,
        "records": records,
    }


def adapt_sroie_test(raw_dir: Path, img_out_dir: Path, limit: int = 100) -> Dict[str, Any]:
    ds = load_from_disk(str(raw_dir / "sroie"))["test"]
    records: List[Dict[str, Any]] = []
    corrupt = 0
    for idx in range(min(limit, len(ds))):
        row = ds[idx]
        key = row.get("key") or f"sroie_{idx}"
        out_img = img_out_dir / "sroie" / f"{key}.jpg"
        if not safe_save_image(row["image"], out_img):
            corrupt += 1
            continue
        words = row.get("words") or []
        ent = row.get("entities") or {}
        full_text = " ".join(str(w) for w in words if str(w).strip())
        records.append({
            "record_id": f"sroie_{key}",
            "document_id": key,
            "source_dataset": "jsdnrs/ICDAR2019-SROIE",
            "origin": "real",
            "split": "test",
            "language": "en",
            "image_path": str(out_img),
            "has_full_transcript": bool(full_text),
            "full_text_gt": full_text,
            "supplier_name": ent.get("company"),
            "supplier_gstin": None,
            "invoice_number": None,
            "invoice_date": ent.get("date"),
            "invoice_total": ent.get("total"),
        })
    return {
        "dataset": "jsdnrs/ICDAR2019-SROIE",
        "total_test_available": len(ds),
        "exported": len(records),
        "corrupt": corrupt,
        "records": records,
    }


def adapt_wildreceipt_test(raw_dir: Path, limit: int = 100) -> Dict[str, Any]:
    base = raw_dir / "wildreceipt" / "wildreceipt"
    test_file = base / "test.txt"
    records: List[Dict[str, Any]] = []
    corrupt = 0
    total_avail = 0
    with open(test_file, "r", encoding="utf-8") as f:
        for idx, line in enumerate(f):
            if not line.strip():
                continue
            total_avail += 1
            if len(records) >= limit:
                continue
            obj = json.loads(line)
            img_path = base / obj["file_name"]
            if not img_path.exists():
                corrupt += 1
                continue
            try:
                with Image.open(img_path) as im:
                    im.verify()
            except Exception:
                corrupt += 1
                continue

            anns = obj.get("annotations", [])
            texts = []
            vendor = None
            date_val = None
            total_val = None
            for a in anns:
                txt = str(a.get("text", "")).strip()
                lbl = a.get("label", 0)
                if lbl != 0 and txt:
                    texts.append(txt)
                if lbl == 1 and not vendor:
                    vendor = txt
                elif lbl == 7 and not date_val:
                    date_val = txt
                elif lbl == 23 and not total_val:
                    total_val = txt

            full_text = " ".join(texts)
            records.append({
                "record_id": f"wild_{idx}",
                "document_id": obj["file_name"],
                "source_dataset": "WildReceipt",
                "origin": "real",
                "split": "test",
                "language": "en",
                "image_path": str(img_path),
                "has_full_transcript": False,
                "full_text_gt": None,
                "supplier_name": vendor,
                "supplier_gstin": None,
                "invoice_number": None,
                "invoice_date": date_val,
                "invoice_total": total_val,
            })
    return {
        "dataset": "WildReceipt",
        "total_test_available": total_avail,
        "exported": len(records),
        "corrupt": corrupt,
        "records": records,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw-dir", default="C:/LoanTrack_data/raw")
    parser.add_argument("--interim-dir", default="C:/LoanTrack_data/interim")
    parser.add_argument("--per-dataset", type=int, default=100)
    args = parser.parse_args()

    raw_dir = Path(args.raw_dir)
    interim_dir = Path(args.interim_dir)
    img_out_dir = interim_dir / "bench_images"
    interim_dir.mkdir(parents=True, exist_ok=True)

    gst_res = adapt_indian_gst_test(raw_dir, img_out_dir, limit=args.per_dataset)
    sroie_res = adapt_sroie_test(raw_dir, img_out_dir, limit=args.per_dataset)
    wild_res = adapt_wildreceipt_test(raw_dir, limit=args.per_dataset)

    all_recs = gst_res["records"] + sroie_res["records"] + wild_res["records"]
    smoke_recs = gst_res["records"][:10] + sroie_res["records"][:10] + wild_res["records"][:10]

    bench_path = interim_dir / "ocr_bench_300.jsonl"
    smoke_path = interim_dir / "ocr_smoke_30.jsonl"

    with open(bench_path, "w", encoding="utf-8") as f:
        for r in all_recs:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    with open(smoke_path, "w", encoding="utf-8") as f:
        for r in smoke_recs:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    summary = {
        "datasets": [
            {k: v for k, v in gst_res.items() if k != "records"},
            {k: v for k, v in sroie_res.items() if k != "records"},
            {k: v for k, v in wild_res.items() if k != "records"},
        ],
        "smoke_count": len(smoke_recs),
        "bench_count": len(all_recs),
        "smoke_path": str(smoke_path),
        "bench_path": str(bench_path),
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

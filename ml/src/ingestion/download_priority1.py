"""Download and verify Priority 1 datasets for LoanTrack Phase D."""

import argparse
import hashlib
import json
import os
import shutil
import tarfile
import urllib.request
from pathlib import Path
from typing import Dict, Any


def get_free_gb(path: Path) -> float:
    usage = shutil.disk_usage(path)
    return round(usage.free / (1024 ** 3), 2)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def download_file(url: str, dest: Path) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 0:
        return dest
    req = urllib.request.Request(url, headers={"User-Agent": "LoanTrack-ML/1.0"})
    with urllib.request.urlopen(req, timeout=120) as resp, open(dest, "wb") as out:
        shutil.copyfileobj(resp, out)
    return dest


def download_hsn_catalogue(raw_dir: Path) -> Dict[str, Any]:
    target = raw_dir / "hsn_catalogue"
    target.mkdir(parents=True, exist_ok=True)
    url = "https://raw.githubusercontent.com/frontlook-admin/HSN-Code-Classifier/master/HSNCodes.csv"
    dest = target / "HSNCodes.csv"
    try:
        download_file(url, dest)
        return {
            "dataset": "Indian HSN & GST Code Catalogues",
            "status": "DOWNLOADED",
            "path": str(dest),
            "size_mb": round(dest.stat().st_size / (1024 ** 2), 3),
            "sha256": sha256_file(dest),
        }
    except Exception as e:
        return {"dataset": "Indian HSN & GST Code Catalogues", "status": "FAILED", "error": str(e)}


def download_hf_dataset(hf_id: str, local_name: str, raw_dir: Path, cache_dir: Path) -> Dict[str, Any]:
    from datasets import load_dataset

    out_dir = raw_dir / local_name
    out_dir.mkdir(parents=True, exist_ok=True)
    try:
        ds = load_dataset(hf_id, cache_dir=str(cache_dir))
        ds.save_to_disk(str(out_dir))
        splits = {k: len(v) for k, v in ds.items()}
        return {
            "dataset": hf_id,
            "status": "DOWNLOADED",
            "path": str(out_dir),
            "splits": splits,
            "total_rows": sum(splits.values()),
        }
    except Exception as e:
        return {"dataset": hf_id, "status": "FAILED", "error": str(e)}


def download_indian_gst(raw_dir: Path, cache_dir: Path) -> Dict[str, Any]:
    from datasets import load_dataset

    out_dir = raw_dir / "indian_gst_invoices"
    out_dir.mkdir(parents=True, exist_ok=True)
    results = {}
    for cfg in ["synthetic", "injection", "regional"]:
        try:
            ds = load_dataset("Divya52/indian-gst-invoices", cfg, cache_dir=str(cache_dir))
            cfg_dir = out_dir / cfg
            ds.save_to_disk(str(cfg_dir))
            results[cfg] = {k: len(v) for k, v in ds.items()}
        except Exception as e:
            results[cfg] = {"error": str(e)}
    return {
        "dataset": "Divya52/indian-gst-invoices",
        "status": "DOWNLOADED" if any("error" not in v for v in results.values()) else "FAILED",
        "path": str(out_dir),
        "configs": results,
    }


def download_wildreceipt(raw_dir: Path) -> Dict[str, Any]:
    target = raw_dir / "wildreceipt"
    target.mkdir(parents=True, exist_ok=True)
    tar_path = target / "wildreceipt.tar"
    url = "https://download.openmmlab.com/mmocr/data/wildreceipt.tar"
    try:
        download_file(url, tar_path)
        with tarfile.open(tar_path, "r") as tf:
            tf.extractall(target)
        return {
            "dataset": "WildReceipt",
            "status": "DOWNLOADED",
            "path": str(target),
            "size_mb": round(tar_path.stat().st_size / (1024 ** 2), 2),
            "sha256": sha256_file(tar_path),
        }
    except Exception as e:
        return {"dataset": "WildReceipt", "status": "FAILED", "error": str(e)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw-dir", default="C:/LoanTrack_data/raw")
    parser.add_argument("--cache-dir", default="C:/LoanTrack_cache/datasets")
    parser.add_argument("--min-free-gb", type=float, default=1.5)
    parser.add_argument("--manifest-out", default="ml/reports/download_manifest.json")
    args = parser.parse_args()

    raw_dir = Path(args.raw_dir)
    cache_dir = Path(args.cache_dir)
    raw_dir.mkdir(parents=True, exist_ok=True)
    cache_dir.mkdir(parents=True, exist_ok=True)

    report = {
        "raw_dir": str(raw_dir),
        "free_gb_before": get_free_gb(raw_dir),
        "downloads": [],
    }

    report["downloads"].append(download_hsn_catalogue(raw_dir))

    if get_free_gb(raw_dir) > args.min_free_gb:
        report["downloads"].append(download_indian_gst(raw_dir, cache_dir))
    else:
        report["downloads"].append({"dataset": "Divya52/indian-gst-invoices", "status": "SKIPPED_LOW_DISK"})

    if get_free_gb(raw_dir) > args.min_free_gb:
        report["downloads"].append(download_hf_dataset("jsdnrs/ICDAR2019-SROIE", "sroie", raw_dir, cache_dir))
    else:
        report["downloads"].append({"dataset": "jsdnrs/ICDAR2019-SROIE", "status": "SKIPPED_LOW_DISK"})

    if get_free_gb(raw_dir) > args.min_free_gb:
        report["downloads"].append(download_wildreceipt(raw_dir))
    else:
        report["downloads"].append({"dataset": "WildReceipt", "status": "SKIPPED_LOW_DISK"})

    if get_free_gb(raw_dir) > args.min_free_gb + 1.5:
        report["downloads"].append(download_hf_dataset("naver-clova-ix/cord-v2", "cord_v2", raw_dir, cache_dir))
    else:
        report["downloads"].append({"dataset": "naver-clova-ix/cord-v2", "status": "SKIPPED_LOW_DISK"})

    report["free_gb_after"] = get_free_gb(raw_dir)
    Path(args.manifest_out).parent.mkdir(parents=True, exist_ok=True)
    with open(args.manifest_out, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()

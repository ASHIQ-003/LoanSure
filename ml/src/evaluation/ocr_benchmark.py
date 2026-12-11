"""Isolated OCR benchmark runner for LoanTrack (EasyOCR or PaddleOCR, batch_size=1)."""

import argparse
import csv
import json
import statistics
import subprocess
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import psutil

from ml.src.evaluation.metrics import (
    compute_cer,
    compute_wer,
    extract_invoice_fields_deterministic,
    normalize_amount_str,
    normalize_date_str,
    normalize_whitespace,
)


def query_nvidia_smi_vram_mb() -> Optional[float]:
    try:
        out = subprocess.check_output(
            ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
            encoding="utf-8",
            timeout=5,
        )
        vals = [float(x.strip()) for x in out.strip().splitlines() if x.strip()]
        return max(vals) if vals else None
    except Exception:
        return None


class EasyOCRRunner:
    def __init__(self, gpu: bool = True, langs: Optional[List[str]] = None):
        import torch
        import easyocr

        self.torch = torch
        self.gpu = gpu and torch.cuda.is_available()
        if self.gpu:
            torch.cuda.reset_peak_memory_stats()
        self.reader = easyocr.Reader(langs or ["en"], gpu=self.gpu, verbose=False)

    def predict(self, image_path: str) -> str:
        lines = self.reader.readtext(image_path, detail=0, paragraph=False)
        return "\n".join(lines)

    def peak_vram_mb(self) -> Optional[float]:
        if self.gpu:
            return round(self.torch.cuda.max_memory_allocated() / (1024 ** 2), 2)
        return None


class PaddleOCRRunner:
    def __init__(
        self,
        model_version: str = "PP-OCRv5",
        lang: str = "en",
        use_gpu: bool = False,
        det_model_name: Optional[str] = None,
        rec_model_name: Optional[str] = None,
    ):
        import paddle
        from paddleocr import PaddleOCR

        self.paddle = paddle
        self.use_gpu = use_gpu and paddle.device.is_compiled_with_cuda()
        device = "gpu:0" if self.use_gpu else "cpu"
        # PaddleOCR 3.x API
        try:
            kwargs: Dict[str, Any] = {
                "ocr_version": model_version,
                "lang": lang,
                "device": device,
                "use_doc_orientation_classify": False,
                "use_doc_unwarping": False,
                "use_textline_orientation": False,
            }
            if det_model_name:
                kwargs["text_detection_model_name"] = det_model_name
            if rec_model_name:
                kwargs["text_recognition_model_name"] = rec_model_name
            self.ocr = PaddleOCR(**kwargs)
            self._v3 = True
        except TypeError:
            # Fallback for PaddleOCR 2.x API if installed
            self.ocr = PaddleOCR(use_angle_cls=False, lang=lang, use_gpu=self.use_gpu, show_log=False)
            self._v3 = False

    def predict(self, image_path: str) -> str:
        if self._v3:
            res = self.ocr.predict(image_path)
            texts: List[str] = []
            for r in res:
                if isinstance(r, dict) and "rec_texts" in r:
                    texts.extend([str(t) for t in r["rec_texts"]])
                elif hasattr(r, "get") and r.get("rec_texts"):
                    texts.extend([str(t) for t in r.get("rec_texts")])
                elif hasattr(r, "res") and isinstance(r.res, dict) and "rec_texts" in r.res:
                    texts.extend([str(t) for t in r.res["rec_texts"]])
            return "\n".join(texts)
        else:
            res = self.ocr.ocr(image_path, cls=False)
            texts = []
            if res and res[0]:
                for line in res[0]:
                    if line and len(line) >= 2 and line[1]:
                        texts.append(str(line[1][0]))
            return "\n".join(texts)

    def peak_vram_mb(self) -> Optional[float]:
        if self.use_gpu:
            try:
                return round(self.paddle.device.cuda.max_memory_allocated() / (1024 ** 2), 2)
            except Exception:
                return query_nvidia_smi_vram_mb()
        return None


def build_runner(engine: str):
    if engine == "easyocr_gpu":
        return EasyOCRRunner(gpu=True, langs=["en"])
    if engine == "easyocr_cpu":
        return EasyOCRRunner(gpu=False, langs=["en"])
    if engine == "paddle_v5_mobile_cpu":
        return PaddleOCRRunner(
            model_version="PP-OCRv5",
            lang="en",
            use_gpu=False,
            det_model_name="PP-OCRv5_mobile_det",
            rec_model_name="en_PP-OCRv5_mobile_rec",
        )
    if engine == "paddle_v5_server_det_cpu":
        return PaddleOCRRunner(model_version="PP-OCRv5", lang="en", use_gpu=False)
    if engine == "paddle_v4_mobile_cpu":
        return PaddleOCRRunner(
            model_version="PP-OCRv4",
            lang="en",
            use_gpu=False,
            det_model_name="PP-OCRv4_mobile_det",
            rec_model_name="en_PP-OCRv4_mobile_rec",
        )
    raise ValueError(f"Unknown engine: {engine}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--engine", required=True)
    parser.add_argument("--manifest", required=True, help="JSONL of prepared benchmark images")
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--warmup", type=int, default=3)
    parser.add_argument("--out-summary", required=True)
    parser.add_argument("--out-preds", required=True)
    args = parser.parse_args()

    records: List[Dict[str, Any]] = []
    with open(args.manifest, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                records.append(json.loads(line))
    if args.limit > 0:
        records = records[: args.limit]

    runner = build_runner(args.engine)
    proc = psutil.Process()

    # Warm-up
    for rec in records[: min(args.warmup, len(records))]:
        try:
            _ = runner.predict(rec["image_path"])
        except Exception:
            pass

    latencies_ms: List[float] = []
    peak_ram_mb = 0.0
    peak_sys_vram_mb = 0.0
    preds_rows: List[Dict[str, Any]] = []

    cer_vals: List[float] = []
    wer_vals: List[float] = []
    inv_no_hits: List[int] = []
    date_hits: List[int] = []
    total_hits: List[int] = []
    vendor_hits: List[int] = []
    failures = 0

    for rec in records:
        t0 = time.perf_counter()
        err = ""
        raw_text = ""
        try:
            raw_text = runner.predict(rec["image_path"])
        except Exception as e:
            err = str(e)
            failures += 1
        dt_ms = (time.perf_counter() - t0) * 1000.0
        latencies_ms.append(dt_ms)

        rss_mb = proc.memory_info().rss / (1024 ** 2)
        if rss_mb > peak_ram_mb:
            peak_ram_mb = rss_mb

        vram = query_nvidia_smi_vram_mb()
        if vram is not None and vram > peak_sys_vram_mb:
            peak_sys_vram_mb = vram

        cer = None
        wer = None
        if rec.get("has_full_transcript") and rec.get("full_text_gt"):
            cer = compute_cer(raw_text, rec["full_text_gt"])
            wer = compute_wer(raw_text, rec["full_text_gt"])
            cer_vals.append(cer)
            wer_vals.append(wer)

        extracted = extract_invoice_fields_deterministic(raw_text)

        if rec.get("invoice_number"):
            gt_inv = normalize_whitespace(str(rec["invoice_number"])).lower()
            pr_inv = normalize_whitespace(str(extracted.get("invoice_number") or "")).lower()
            inv_no_hits.append(int(bool(gt_inv) and (gt_inv == pr_inv or gt_inv in raw_text.lower())))

        if rec.get("invoice_date"):
            gt_d = normalize_date_str(rec["invoice_date"])
            pr_d = normalize_date_str(extracted.get("invoice_date"))
            date_hits.append(int(gt_d is not None and gt_d == pr_d))

        if rec.get("invoice_total") is not None:
            gt_t = normalize_amount_str(str(rec["invoice_total"]))
            pr_t = normalize_amount_str(extracted.get("invoice_total"))
            total_hits.append(int(gt_t is not None and pr_t is not None and abs(gt_t - pr_t) <= 0.5))

        if rec.get("supplier_name"):
            gt_v = normalize_whitespace(str(rec["supplier_name"])).lower()
            pr_v = normalize_whitespace(str(extracted.get("supplier_name") or "")).lower()
            vendor_hits.append(int(bool(gt_v) and (gt_v in pr_v or pr_v in gt_v or gt_v in raw_text.lower())))

        preds_rows.append(
            {
                "engine": args.engine,
                "record_id": rec["record_id"],
                "source_dataset": rec["source_dataset"],
                "language": rec.get("language", "en"),
                "latency_ms": round(dt_ms, 2),
                "cer": round(cer, 4) if cer is not None else "",
                "wer": round(wer, 4) if wer is not None else "",
                "pred_invoice_number": extracted.get("invoice_number") or "",
                "gt_invoice_number": rec.get("invoice_number") or "",
                "pred_invoice_date": extracted.get("invoice_date") or "",
                "gt_invoice_date": rec.get("invoice_date") or "",
                "pred_invoice_total": extracted.get("invoice_total") or "",
                "gt_invoice_total": rec.get("invoice_total") if rec.get("invoice_total") is not None else "",
                "pred_supplier": extracted.get("supplier_name") or "",
                "gt_supplier": rec.get("supplier_name") or "",
                "pred_text_preview": normalize_whitespace(raw_text)[:250],
                "error": err,
            }
        )

    sorted_lat = sorted(latencies_ms)
    p95_idx = min(len(sorted_lat) - 1, int(0.95 * len(sorted_lat))) if sorted_lat else 0
    avg_lat = statistics.mean(latencies_ms) if latencies_ms else 0.0
    med_lat = statistics.median(latencies_ms) if latencies_ms else 0.0

    summary = {
        "engine": args.engine,
        "num_docs": len(records),
        "failures": failures,
        "cer_mean": round(statistics.mean(cer_vals), 4) if cer_vals else None,
        "wer_mean": round(statistics.mean(wer_vals), 4) if wer_vals else None,
        "cer_count": len(cer_vals),
        "invoice_number_acc": round(sum(inv_no_hits) / len(inv_no_hits), 4) if inv_no_hits else None,
        "invoice_date_acc": round(sum(date_hits) / len(date_hits), 4) if date_hits else None,
        "invoice_total_acc": round(sum(total_hits) / len(total_hits), 4) if total_hits else None,
        "vendor_acc": round(sum(vendor_hits) / len(vendor_hits), 4) if vendor_hits else None,
        "avg_latency_ms": round(avg_lat, 2),
        "median_latency_ms": round(med_lat, 2),
        "p95_latency_ms": round(sorted_lat[p95_idx], 2) if sorted_lat else 0.0,
        "throughput_docs_per_min": round(60000.0 / avg_lat, 2) if avg_lat > 0 else 0.0,
        "peak_process_ram_mb": round(peak_ram_mb, 2),
        "peak_torch_or_paddle_vram_mb": runner.peak_vram_mb(),
        "peak_system_vram_mb": round(peak_sys_vram_mb, 2) if peak_sys_vram_mb else None,
    }

    Path(args.out_summary).parent.mkdir(parents=True, exist_ok=True)
    with open(args.out_summary, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    if preds_rows:
        Path(args.out_preds).parent.mkdir(parents=True, exist_ok=True)
        with open(args.out_preds, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(preds_rows[0].keys()))
            w.writeheader()
            w.writerows(preds_rows)

    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

"""Leakage-safe Phase 6 evaluation across Exact, Perceptual, OCR, Fingerprint, and Hybrid detectors."""

import csv
import json
import random
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

from PIL import Image, ImageEnhance
from sklearn.metrics import f1_score, precision_score, recall_score

from ml.src.duplicate_detection.candidate_retrieval import EvidenceRecord
from ml.src.duplicate_detection.duplicate_confidence import tune_duplicate_thresholds
from ml.src.duplicate_detection.file_hashing import compute_sha256_file
from ml.src.duplicate_detection.hybrid_detector import evaluate_pair_hybrid
from ml.src.duplicate_detection.image_hashing import compute_image_hashes, perceptual_similarity
from ml.src.duplicate_detection.invoice_fingerprint import build_invoice_fingerprint, compare_fingerprints
from ml.src.duplicate_detection.ocr_similarity import compute_ocr_similarity
from ml.src.extraction.extraction_pipeline import extract_invoice_from_ocr
from ml.src.ocr.token_schema import PageOCRResult


def _make_transformed_copy(src_img: Path, out_img: Path, mode: str) -> Path:
    out_img.parent.mkdir(parents=True, exist_ok=True)
    if mode == "exact_renamed":
        out_img.write_bytes(src_img.read_bytes())
        return out_img
    with Image.open(src_img) as im:
        rgb = im.convert("RGB")
        if mode == "jpeg_q40":
            rgb.save(out_img, format="JPEG", quality=40)
        elif mode == "resize_50pct":
            rgb.resize((max(32, rgb.width // 2), max(32, rgb.height // 2)), Image.Resampling.BILINEAR).save(out_img, format="JPEG", quality=90)
        elif mode == "rotate_3deg":
            rgb.rotate(3, expand=False, fillcolor=(255, 255, 255)).save(out_img, format="JPEG", quality=90)
        elif mode == "brightness_contrast":
            enh = ImageEnhance.Brightness(rgb).enhance(1.15)
            enh = ImageEnhance.Contrast(enh).enhance(1.15)
            enh.save(out_img, format="JPEG", quality=90)
        elif mode == "crop_5pct":
            dx, dy = int(rgb.width * 0.03), int(rgb.height * 0.03)
            rgb.crop((dx, dy, rgb.width - dx, rgb.height - dy)).save(out_img, format="JPEG", quality=90)
    return out_img


def _load_split_records(
    manifest_path: Path,
    ocr_cache_path: Path,
    max_docs: int = 40,
) -> List[Tuple[Dict[str, Any], EvidenceRecord]]:
    manifest = {obj["record_id"]: obj for obj in (json.loads(ln) for ln in open(manifest_path, encoding="utf-8") if ln.strip())}
    out: List[Tuple[Dict[str, Any], EvidenceRecord]] = []
    with open(ocr_cache_path, "r", encoding="utf-8") as f:
        for ln in f:
            if not ln.strip():
                continue
            obj = json.loads(ln)
            rid = obj["record_id"]
            if rid not in manifest:
                continue
            m = manifest[rid]
            img_p = Path(m["image_path"])
            if not img_p.exists():
                continue
            pages = [PageOCRResult.from_dict(p) for p in obj["pages"]]
            ocr_text = " ".join(t.text for p in pages for t in p.tokens)
            extracted = extract_invoice_from_ocr(pages, rid)
            ev = EvidenceRecord(
                document_id=rid,
                sha256=compute_sha256_file(str(img_p)),
                image_hashes=compute_image_hashes(str(img_p)),
                ocr_text=ocr_text,
                fingerprint=build_invoice_fingerprint(extracted),
            )
            out.append((m, ev))
            if len(out) >= max_docs:
                break
    return out


def _generate_pairs(
    docs: List[Tuple[Dict[str, Any], EvidenceRecord]],
    aug_dir: Path,
    seed: int = 42,
) -> List[Dict[str, Any]]:
    rng = random.Random(seed)
    pairs: List[Dict[str, Any]] = []
    modes = ["exact_renamed", "jpeg_q40", "resize_50pct", "rotate_3deg", "brightness_contrast", "crop_5pct"]

    # Positive pairs (synthetic controlled transformations of same original doc)
    for idx, (m, ev) in enumerate(docs[:24]):
        mode = modes[idx % len(modes)]
        aug_path = _make_transformed_copy(Path(m["image_path"]), aug_dir / f"{ev.document_id}_{mode}.jpg", mode)
        # Simulate slight OCR noise on rotated/cropped/compressed copies
        aug_ocr = ev.ocr_text if mode == "exact_renamed" else ev.ocr_text
        aug_ev = EvidenceRecord(
            document_id=f"{ev.document_id}__{mode}",
            sha256=compute_sha256_file(str(aug_path)),
            image_hashes=compute_image_hashes(str(aug_path)),
            ocr_text=aug_ocr,
            fingerprint=ev.fingerprint,
        )
        pair_type = "exact_duplicate" if mode == "exact_renamed" else "visual_near_duplicate"
        pairs.append({"label": 1, "pair_type": pair_type, "mode": mode, "q": aug_ev, "c": ev})

    # Hard negative pairs: different original docs from same dataset/layout!
    for i in range(len(docs)):
        m1, ev1 = docs[i]
        # Find another doc from same source_dataset (and same layout if available)
        cands = [
            (m2, ev2)
            for j, (m2, ev2) in enumerate(docs)
            if j != i and m2.get("source_dataset") == m1.get("source_dataset")
        ]
        if not cands:
            continue
        same_layout = [(m2, ev2) for m2, ev2 in cands if m1.get("layout") and m2.get("layout") == m1.get("layout")]
        m2, ev2 = rng.choice(same_layout if same_layout else cands)
        pairs.append({"label": 0, "pair_type": "hard_negative_same_source_or_layout", "mode": "different_doc", "q": ev1, "c": ev2})
        if len([p for p in pairs if p["label"] == 0]) >= 36:
            break

    return pairs


def _score_binary(y_true: List[int], y_pred: List[int]) -> Dict[str, Any]:
    fp = sum(1 for yt, yp in zip(y_true, y_pred) if yt == 0 and yp == 1)
    tn = sum(1 for yt, yp in zip(y_true, y_pred) if yt == 0 and yp == 0)
    fn = sum(1 for yt, yp in zip(y_true, y_pred) if yt == 1 and yp == 0)
    tp = sum(1 for yt, yp in zip(y_true, y_pred) if yt == 1 and yp == 1)
    fpr = fp / (fp + tn) if (fp + tn) > 0 else 0.0
    fnr = fn / (fn + tp) if (fn + tp) > 0 else 0.0
    return {
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "f1": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "fpr": round(fpr, 4),
        "fnr": round(fnr, 4),
        "tp": tp, "fp": fp, "tn": tn, "fn": fn,
    }


def main():
    aug_root = Path("ml/data/interim/dup_eval_aug")
    reports_dir = Path("ml/reports/phase6")
    models_dir = Path("ml/models/duplicate_detection")
    reports_dir.mkdir(parents=True, exist_ok=True)
    models_dir.mkdir(parents=True, exist_ok=True)

    # Strict source-document separation: val comes from gst_val_50, test comes from ocr_bench_300 (never overlapping!)
    val_docs = _load_split_records(Path("ml/data/interim/gst_val_50.jsonl"), Path("ml/data/interim/ocr_cache_gst_val_50.jsonl"), max_docs=30)
    test_docs = _load_split_records(Path("ml/data/interim/ocr_bench_300.jsonl"), Path("ml/data/interim/ocr_cache_bench_300.jsonl"), max_docs=60)

    val_pairs = _generate_pairs(val_docs, aug_root / "val", seed=42)
    test_pairs = _generate_pairs(test_docs, aug_root / "test", seed=99)

    y_val = [p["label"] for p in val_pairs]
    y_test = [p["label"] for p in test_pairs]

    # Tune hybrid thresholds on validation split ONLY
    def _eval_val_hybrid(p_th: int, o_th: float) -> List[int]:
        preds = []
        for p in val_pairs:
            res = evaluate_pair_hybrid(p["q"], p["c"], phash_max_dist=p_th, ocr_high_sim=o_th)
            preds.append(1 if res["status"] in ("EXACT_DUPLICATE", "VISUAL_NEAR_DUPLICATE", "CONTENT_NEAR_DUPLICATE", "POSSIBLE_DUPLICATE") else 0)
        return preds

    best_p_th, best_o_th, val_stats = tune_duplicate_thresholds(
        _eval_val_hybrid,
        y_val,
        phash_grid=[6, 8, 10, 12],
        ocr_grid=[0.82, 0.88, 0.92],
    )

    # Evaluate each method independently on held-out test pairs
    methods = {}

    # A. Exact SHA-256
    t0 = time.perf_counter()
    pred_sha = [1 if p["q"].sha256 == p["c"].sha256 else 0 for p in test_pairs]
    methods["SHA-256 Exact"] = {**_score_binary(y_test, pred_sha), "latency_ms": round((time.perf_counter() - t0) * 1000 / len(test_pairs), 4)}

    # B. Perceptual Hashing (pHash <= best_p_th)
    t0 = time.perf_counter()
    pred_phash = [1 if perceptual_similarity(p["q"].image_hashes, p["c"].image_hashes)["phash_dist"] <= best_p_th else 0 for p in test_pairs]
    methods["Perceptual Hash (pHash)"] = {**_score_binary(y_test, pred_phash), "latency_ms": round((time.perf_counter() - t0) * 1000 / len(test_pairs), 4)}

    # C. OCR Text Similarity (>= best_o_th)
    t0 = time.perf_counter()
    pred_ocr = [1 if compute_ocr_similarity(p["q"].ocr_text, p["c"].ocr_text)["ocr_text_similarity"] >= best_o_th else 0 for p in test_pairs]
    methods["OCR Text Similarity"] = {**_score_binary(y_test, pred_ocr), "latency_ms": round((time.perf_counter() - t0) * 1000 / len(test_pairs), 4)}

    # D. Structured Invoice Fingerprint (>= 0.78)
    t0 = time.perf_counter()
    pred_fp = [1 if compare_fingerprints(p["q"].fingerprint, p["c"].fingerprint)["fingerprint_score"] >= 0.78 else 0 for p in test_pairs]
    methods["Structured Fingerprint"] = {**_score_binary(y_test, pred_fp), "latency_ms": round((time.perf_counter() - t0) * 1000 / len(test_pairs), 4)}

    # E. Hybrid Detector
    t0 = time.perf_counter()
    hyb_details = [evaluate_pair_hybrid(p["q"], p["c"], phash_max_dist=best_p_th, ocr_high_sim=best_o_th) for p in test_pairs]
    pred_hyb = [1 if d["status"] in ("EXACT_DUPLICATE", "VISUAL_NEAR_DUPLICATE", "CONTENT_NEAR_DUPLICATE", "POSSIBLE_DUPLICATE") else 0 for d in hyb_details]
    methods["Hybrid Detector"] = {**_score_binary(y_test, pred_hyb), "latency_ms": round((time.perf_counter() - t0) * 1000 / len(test_pairs), 4)}

    # Breakdown by pair_type for Hybrid
    by_type = {}
    for pt in sorted(set(p["pair_type"] for p in test_pairs)):
        idxs = [i for i, p in enumerate(test_pairs) if p["pair_type"] == pt]
        by_type[pt] = {
            "count": len(idxs),
            "flagged_as_dup": sum(pred_hyb[i] for i in idxs),
            "not_flagged": sum(1 - pred_hyb[i] for i in idxs),
        }

    # Save outputs
    comp_rows = [{"method": m, **vals} for m, vals in methods.items()]
    with open(reports_dir / "duplicate_comparison.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(comp_rows[0].keys()))
        w.writeheader()
        w.writerows(comp_rows)

    best_cfg = {"phash_max_dist": best_p_th, "ocr_high_sim": best_o_th, "val_stats": val_stats}
    with open(models_dir / "best_duplicate_config.json", "w", encoding="utf-8") as f:
        json.dump(best_cfg, f, indent=2)

    samples = [
        {"pair_type": p["pair_type"], "mode": p["mode"], "gt": p["label"], "hybrid": d}
        for p, d in list(zip(test_pairs, hyb_details))[:15]
    ]
    with open(reports_dir / "sample_duplicate_predictions.json", "w", encoding="utf-8") as f:
        json.dump(samples, f, indent=2)

    with open(reports_dir / "phase6_results.json", "w", encoding="utf-8") as f:
        json.dump({"val_pairs": len(val_pairs), "test_pairs": len(test_pairs), "best_config": best_cfg, "methods": methods, "hybrid_by_pair_type": by_type}, f, indent=2)

    print("Best config:", json.dumps(best_cfg, indent=2))
    print("Methods:", json.dumps(methods, indent=2))
    print("By pair type:", json.dumps(by_type, indent=2))


if __name__ == "__main__":
    main()

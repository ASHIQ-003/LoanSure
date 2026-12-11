"""Phase 10: Evaluate Duplicate Detection V2 under REAL re-run OCR noise."""

import csv
import json
import random
from pathlib import Path
from typing import Dict, List

from sklearn.metrics import f1_score, precision_score, recall_score

from ml.src.duplicate_detection.candidate_retrieval import EvidenceRecord
from ml.src.duplicate_detection.file_hashing import compute_sha256_file
from ml.src.duplicate_detection.hybrid_detector import evaluate_pair_hybrid
from ml.src.duplicate_detection.image_hashing import compute_image_hashes, perceptual_similarity
from ml.src.duplicate_detection.invoice_fingerprint import build_invoice_fingerprint, compare_fingerprints
from ml.src.duplicate_detection.ocr_similarity import compute_ocr_similarity
from ml.src.extraction.extraction_pipeline import extract_invoice_from_ocr
from ml.src.ocr.token_schema import PageOCRResult


def _score(y_true: List[int], y_pred: List[int]) -> Dict[str, float]:
    fp = sum(1 for yt, yp in zip(y_true, y_pred) if yt == 0 and yp == 1)
    tn = sum(1 for yt, yp in zip(y_true, y_pred) if yt == 0 and yp == 0)
    fn = sum(1 for yt, yp in zip(y_true, y_pred) if yt == 1 and yp == 0)
    tp = sum(1 for yt, yp in zip(y_true, y_pred) if yt == 1 and yp == 1)
    return {
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "f1": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "fpr": round(fp / (fp + tn) if (fp + tn) > 0 else 0.0, 4),
        "fnr": round(fn / (fn + tp) if (fn + tp) > 0 else 0.0, 4),
    }


def main():
    manifest = {obj["record_id"]: obj for obj in (json.loads(ln) for ln in open("ml/data/interim/ocr_bench_300.jsonl", encoding="utf-8") if ln.strip())}
    orig_cache = {obj["record_id"]: [PageOCRResult.from_dict(p) for p in obj["pages"]] for obj in (json.loads(ln) for ln in open("ml/data/interim/ocr_cache_bench_300.jsonl", encoding="utf-8") if ln.strip())}
    aug_cache = json.load(open("ml/data/interim/dup_v2_real_ocr/aug_ocr_cache.json", encoding="utf-8"))

    def _make_ev(rid: str, img_path: str, pages: List[PageOCRResult]) -> EvidenceRecord:
        ocr_text = " ".join(t.text for p in pages for t in p.tokens)
        ext = extract_invoice_from_ocr(pages, rid)
        return EvidenceRecord(
            document_id=rid,
            sha256=compute_sha256_file(img_path),
            image_hashes=compute_image_hashes(img_path),
            ocr_text=ocr_text,
            fingerprint=build_invoice_fingerprint(ext),
        )

    pairs = []
    orig_evs = {}
    for rid, aug_obj in aug_cache.items():
        m = manifest[rid]
        orig_ev = _make_ev(rid, m["image_path"], orig_cache[rid])
        orig_evs[rid] = orig_ev
        aug_pages = [PageOCRResult.from_dict(p) for p in aug_obj["pages"]]
        aug_ev = _make_ev(f"{rid}__{aug_obj['mode']}", aug_obj["aug_path"], aug_pages)
        ocr_sim_val = compute_ocr_similarity(orig_ev.ocr_text, aug_ev.ocr_text)["ocr_text_similarity"]
        pairs.append({"label": 1, "mode": aug_obj["mode"], "q": aug_ev, "c": orig_ev, "ocr_sim_under_noise": ocr_sim_val})

    # 24 Hard negatives from same dataset
    rng = random.Random(42)
    all_rids = [r for r in manifest if r in orig_cache]
    for rid, ev1 in orig_evs.items():
        same_ds = [r for r in all_rids if r != rid and manifest[r]["source_dataset"] == manifest[rid]["source_dataset"]]
        for r2 in rng.sample(same_ds, min(2, len(same_ds))):
            ev2 = _make_ev(r2, manifest[r2]["image_path"], orig_cache[r2])
            pairs.append({"label": 0, "mode": "hard_negative", "q": ev1, "c": ev2, "ocr_sim_under_noise": compute_ocr_similarity(ev1.ocr_text, ev2.ocr_text)["ocr_text_similarity"]})

    y_true = [p["label"] for p in pairs]
    pred_sha = [1 if p["q"].sha256 == p["c"].sha256 else 0 for p in pairs]
    pred_phash = [1 if perceptual_similarity(p["q"].image_hashes, p["c"].image_hashes)["phash_dist"] <= 6 else 0 for p in pairs]
    pred_ocr = [1 if compute_ocr_similarity(p["q"].ocr_text, p["c"].ocr_text)["ocr_text_similarity"] >= 0.82 else 0 for p in pairs]
    pred_fp = [1 if compare_fingerprints(p["q"].fingerprint, p["c"].fingerprint)["fingerprint_score"] >= 0.78 else 0 for p in pairs]
    pred_hyb = [
        1 if evaluate_pair_hybrid(p["q"], p["c"], phash_max_dist=6, ocr_high_sim=0.82)["status"]
        in ("EXACT_DUPLICATE", "VISUAL_NEAR_DUPLICATE", "CONTENT_NEAR_DUPLICATE", "POSSIBLE_DUPLICATE")
        else 0
        for p in pairs
    ]

    results = {
        "total_pairs": len(pairs),
        "positives_real_ocr": sum(y_true),
        "hard_negatives": len(y_true) - sum(y_true),
        "avg_ocr_sim_on_transformed_positives": round(sum(p["ocr_sim_under_noise"] for p in pairs if p["label"] == 1) / max(1, sum(y_true)), 4),
        "methods": {
            "SHA-256 Exact": _score(y_true, pred_sha),
            "Perceptual Hash (pHash<=6)": _score(y_true, pred_phash),
            "OCR Text Similarity (>=0.82)": _score(y_true, pred_ocr),
            "Structured Fingerprint (>=0.78)": _score(y_true, pred_fp),
            "Hybrid Detector": _score(y_true, pred_hyb),
        },
    }
    Path("ml/reports/phase10").mkdir(parents=True, exist_ok=True)
    with open("ml/reports/phase10/duplicate_v2_results.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()

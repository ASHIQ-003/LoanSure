"""Phase 10: Duplicate Detection V2 benchmark with REAL re-run PaddleOCR on transformed images."""

import json
from pathlib import Path

from PIL import Image, ImageEnhance

from ml.src.ocr.paddle_cache import CachedPaddleOCR


def _transform(src: Path, dst: Path, mode: str) -> Path:
    dst.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(src) as im:
        rgb = im.convert("RGB")
        if mode == "jpeg_q40":
            rgb.save(dst, format="JPEG", quality=40)
        elif mode == "resize_50pct":
            rgb.resize((max(32, rgb.width // 2), max(32, rgb.height // 2)), Image.Resampling.BILINEAR).save(dst, format="JPEG", quality=90)
        elif mode == "rotate_3deg":
            rgb.rotate(3, expand=False, fillcolor=(255, 255, 255)).save(dst, format="JPEG", quality=90)
        elif mode == "brightness_contrast":
            enh = ImageEnhance.Brightness(rgb).enhance(1.15)
            ImageEnhance.Contrast(enh).enhance(1.15).save(dst, format="JPEG", quality=90)
        elif mode == "crop_5pct":
            dx, dy = int(rgb.width * 0.03), int(rgb.height * 0.03)
            rgb.crop((dx, dy, rgb.width - dx, rgb.height - dy)).save(dst, format="JPEG", quality=90)
    return dst


def main():
    # Step 1: Prepare transformed images & re-run real PaddleOCR on them (runs in loantrack-paddle)
    manifest = [json.loads(ln) for ln in open("ml/data/interim/ocr_bench_300.jsonl", encoding="utf-8") if ln.strip()]
    gst_docs = [m for m in manifest if m["source_dataset"] == "Divya52/indian-gst-invoices"][:6]
    sroie_docs = [m for m in manifest if m["source_dataset"] == "jsdnrs/ICDAR2019-SROIE"][:6]
    selected = gst_docs + sroie_docs

    modes = ["jpeg_q40", "resize_50pct", "rotate_3deg", "brightness_contrast", "crop_5pct"]
    aug_dir = Path("ml/data/interim/dup_v2_real_ocr")
    aug_dir.mkdir(parents=True, exist_ok=True)

    paddle_eng = CachedPaddleOCR()
    aug_cache = {}
    for idx, m in enumerate(selected):
        mode = modes[idx % len(modes)]
        dst = _transform(Path(m["image_path"]), aug_dir / f"{m['record_id']}_{mode}.jpg", mode)
        pages = paddle_eng.run_document(str(dst))
        aug_cache[m["record_id"]] = {
            "mode": mode,
            "aug_path": str(dst),
            "pages": [p.to_dict() for p in pages],
        }

    with open(aug_dir / "aug_ocr_cache.json", "w", encoding="utf-8") as f:
        json.dump(aug_cache, f)
    print(f"Re-ran real PaddleOCR on {len(aug_cache)} transformed images.")


if __name__ == "__main__":
    main()

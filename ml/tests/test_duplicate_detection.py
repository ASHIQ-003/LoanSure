"""Unit tests for LoanTrack Phase 6 Duplicate Evidence Detection."""

from pathlib import Path
from PIL import Image, ImageDraw, ImageEnhance

from ml.src.duplicate_detection.inference import DuplicateEvidenceDetector


def _make_invoice_img(path: Path, text: str, bg=(255, 255, 255)) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGB", (600, 400), bg)
    d = ImageDraw.Draw(img)
    d.text((30, 30), text, fill=(0, 0, 0))
    img.save(path, format="JPEG", quality=95)
    return path


def test_exact_renamed_resized_compressed_rotated(tmp_path: Path):
    orig = _make_invoice_img(tmp_path / "orig.jpg", "DEMO SEWING\nINV-001\nRs 40000")
    renamed = tmp_path / "renamed.jpg"
    renamed.write_bytes(orig.read_bytes())

    resized = tmp_path / "resized.jpg"
    with Image.open(orig) as im:
        im.resize((300, 200)).save(resized, format="JPEG", quality=90)

    compressed = tmp_path / "compressed.jpg"
    with Image.open(orig) as im:
        im.save(compressed, format="JPEG", quality=35)

    rotated = tmp_path / "rotated.jpg"
    with Image.open(orig) as im:
        im.rotate(2).save(rotated, format="JPEG", quality=90)

    det = DuplicateEvidenceDetector()
    ext = {"supplier": {"name": {"value": "DEMO SEWING"}, "gstin": {"value": "29ABCDE1234F1Z5"}}, "invoice": {"number": {"value": "INV-001"}, "date": {"value": "2026-01-10"}}, "financial_summary": {"grand_total": {"value": 40000}}}
    ocr = "DEMO SEWING GSTIN 29ABCDE1234F1Z5 INV-001 10/01/2026 Industrial Sewing Machine 40000"

    r0 = det.check_and_register("DOC-1", str(orig), ocr, ext)
    assert r0["status"] == "NO_MATCH_FOUND"

    r_ren = det.check_and_register("DOC-2", str(renamed), ocr, ext, register=False)
    assert r_ren["status"] == "EXACT_DUPLICATE"
    assert r_ren["matched_document_id"] == "DOC-1"

    r_res = det.check_and_register("DOC-3", str(resized), ocr, ext, register=False)
    assert r_res["status"] in ("VISUAL_NEAR_DUPLICATE", "CONTENT_NEAR_DUPLICATE")

    r_cmp = det.check_and_register("DOC-4", str(compressed), ocr, ext, register=False)
    assert r_cmp["status"] in ("VISUAL_NEAR_DUPLICATE", "CONTENT_NEAR_DUPLICATE")

    r_rot = det.check_and_register("DOC-5", str(rotated), ocr, ext, register=False)
    assert r_rot["status"] in ("VISUAL_NEAR_DUPLICATE", "CONTENT_NEAR_DUPLICATE", "POSSIBLE_DUPLICATE")


def test_hard_negatives_same_vendor_amount_template(tmp_path: Path):
    inv1 = _make_invoice_img(tmp_path / "inv1.jpg", "DEMO SEWING\nINV-001\nSewing Machine 40000")
    inv2 = _make_invoice_img(tmp_path / "inv2.jpg", "DEMO SEWING\nINV-002\nSewing Machine 40000")

    det = DuplicateEvidenceDetector()
    ext1 = {"supplier": {"name": {"value": "DEMO SEWING"}, "gstin": {"value": "29ABCDE1234F1Z5"}}, "invoice": {"number": {"value": "INV-001"}, "date": {"value": "2026-01-10"}}, "financial_summary": {"grand_total": {"value": 40000}}}
    ext2 = {"supplier": {"name": {"value": "DEMO SEWING"}, "gstin": {"value": "29ABCDE1234F1Z5"}}, "invoice": {"number": {"value": "INV-002"}, "date": {"value": "2026-01-10"}}, "financial_summary": {"grand_total": {"value": 40000}}}

    det.check_and_register("DOC-1", str(inv1), "DEMO SEWING INV-001 10/01/2026 Sewing Machine 40000", ext1)
    res2 = det.check_and_register("DOC-2", str(inv2), "DEMO SEWING INV-002 10/01/2026 Sewing Machine 40000", ext2)
    # Different invoice numbers -> must NOT be auto-flagged as EXACT or CONTENT_NEAR_DUPLICATE
    assert res2["status"] in ("NO_MATCH_FOUND", "POSSIBLE_DUPLICATE")


def test_incomplete_and_missing_invoice_number():
    det = DuplicateEvidenceDetector()
    res = det.check_and_register("DOC-EMPTY", None, "bad", {})
    assert res["status"] == "INSUFFICIENT_INFORMATION"
    assert res["human_review_required"] is True

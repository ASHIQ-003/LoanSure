"""Experiment B: Perceptual image hashing (pHash, dHash, aHash) for near-duplicate detection."""

from typing import Dict, Optional
import imagehash
from PIL import Image


def compute_image_hashes(image_path: str, hash_size: int = 8) -> Optional[Dict[str, str]]:
    try:
        with Image.open(image_path) as im:
            rgb = im.convert("RGB")
            return {
                "phash": str(imagehash.phash(rgb, hash_size=hash_size)),
                "dhash": str(imagehash.dhash(rgb, hash_size=hash_size)),
                "ahash": str(imagehash.average_hash(rgb, hash_size=hash_size)),
            }
    except Exception:
        return None


def hamming_distance(hex1: str, hex2: str) -> int:
    return int(imagehash.hex_to_hash(hex1) - imagehash.hex_to_hash(hex2))


def perceptual_similarity(hashes1: Dict[str, str], hashes2: Dict[str, str], hash_size: int = 8) -> Dict[str, float]:
    max_bits = float(hash_size * hash_size)
    p_dist = hamming_distance(hashes1["phash"], hashes2["phash"])
    d_dist = hamming_distance(hashes1["dhash"], hashes2["dhash"])
    a_dist = hamming_distance(hashes1["ahash"], hashes2["ahash"])
    p_sim = 1.0 - (p_dist / max_bits)
    d_sim = 1.0 - (d_dist / max_bits)
    a_sim = 1.0 - (a_dist / max_bits)
    return {
        "phash_dist": p_dist,
        "dhash_dist": d_dist,
        "ahash_dist": a_dist,
        "phash_sim": round(p_sim, 4),
        "dhash_sim": round(d_sim, 4),
        "ahash_sim": round(a_sim, 4),
        "combined_visual_sim": round(0.5 * p_sim + 0.3 * d_sim + 0.2 * a_sim, 4),
    }

"""Text normalization and synonym helpers for Phase 5 Loan-Purpose Matching."""

import re
import unicodedata
from typing import Dict, List, Optional, Set

from ml.src.classification.preprocess import normalize_description


SYNONYM_GROUPS: List[Set[str]] = [
    {"sewing machine", "lockstitch", "stitching machine", "overlock", "tailoring machine"},
    {"fabric", "cloth", "textile", "cotton roll", "poplin", "denim", "silk"},
    {"scissors", "shears", "cutter", "cutting equipment"},
    {"thread", "bobbin", "zipper", "button", "interlining", "buckram"},
    {"cattle feed", "fodder", "animal feed", "mineral mixture", "hay"},
    {"poultry feed", "broiler feed", "layer mash", "chick feed"},
    {"chaff cutter", "fodder cutter"},
    {"milking machine", "cream separator", "milk analyzer", "milk can"},
    {"spanner", "wrench", "screwdriver", "pliers", "multimeter", "tool kit"},
    {"welding machine", "arc welder", "welding electrodes"},
    {"flour mill", "atta chakki", "dough kneader", "mixer grinder"},
    {"fertilizer", "urea", "dap", "seeds", "pesticide", "sprayer"},
    {"rack", "shelf", "shelving", "almirah", "cabinet", "display counter", "table", "chair", "stool"},
    {"television", "tv", "smart tv", "display screen", "digital signage"},
    {"electricity", "power bill", "water bill", "rent", "lease", "lpg", "internet"},
    {"freight", "tempo", "lorry", "truck", "delivery", "transport", "courier"},
]


def normalize_for_matching(text: Optional[str]) -> str:
    return normalize_description(text)


def expand_synonyms(text: str) -> Set[str]:
    norm = normalize_for_matching(text)
    expanded = {norm}
    for grp in SYNONYM_GROUPS:
        if any(term in norm for term in grp):
            expanded.update(grp)
    return expanded


def is_informative_text(text: Optional[str]) -> bool:
    norm = normalize_for_matching(text)
    if len(norm) < 3:
        return False
    generic_uninformative = {
        "misc", "misc item", "general goods", "item 1", "goods", "unknown",
        "sundry charges", "cash purchase", "other charges", "special order",
        "material supply", "hardware item", "commercial machine component",
    }
    if norm in generic_uninformative:
        return False
    return bool(re.search(r"[a-z]{2,}", norm))

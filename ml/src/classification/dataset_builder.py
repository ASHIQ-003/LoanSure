"""Build labelled, leakage-safe purchase classification dataset for LoanTrack Phase 4."""

import argparse
import csv
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd
from datasets import load_from_disk
from sklearn.model_selection import StratifiedGroupKFold

from ml.src.classification.preprocess import is_valid_description, normalize_description

# Transparent mapping for the 25 unique items in Divya52/indian-gst-invoices (train split)
GST_TRAIN_MAPPING: Dict[str, Tuple[str, float]] = {
    "Laptop 14 inch i5": ("machinery_equipment", 0.90),
    "Split AC 1.5 Ton": ("machinery_equipment", 0.90),
    "Corrugated Carton Box": ("transportation_logistics", 0.85),
    "Freight Charges (GTA)": ("transportation_logistics", 0.95),
    "Cement OPC 53 Grade 50kg": ("raw_materials_inventory", 0.85),
    "Cotton Shirt": ("raw_materials_inventory", 0.85),
    "Masala Tea 1kg": ("raw_materials_inventory", 0.90),
    "Toor Dal": ("raw_materials_inventory", 0.95),
    "Leather Shoes": ("raw_materials_inventory", 0.85),
    "TMT Steel Bar 12mm": ("raw_materials_inventory", 0.85),
    "PVC Pipe 4 inch 6m": ("raw_materials_inventory", 0.80),
    "Basmati Rice 25kg Bag": ("raw_materials_inventory", 0.95),
    "Refined Sunflower Oil 15L": ("raw_materials_inventory", 0.95),
    "Paracetamol 500mg Strip": ("raw_materials_inventory", 0.85),
    "Ceiling Fan 1200mm": ("furniture_fixtures", 0.85),
    "Office Table": ("furniture_fixtures", 0.95),
    "Plastic Chair": ("furniture_fixtures", 0.95),
    "Wireless Mouse": ("tools_accessories", 0.90),
    "Copper Wire 1.5 sq mm 90m": ("tools_accessories", 0.80),
    "Annual Maintenance Contract": ("repairs_maintenance", 0.95),
    "Housekeeping Services": ("repairs_maintenance", 0.80),
    "Consulting Services": ("marketing_services", 0.90),
    "Hand Sanitizer 500ml": ("other_approved_expenses", 0.85),
    "A4 Copier Paper 75 GSM": ("other_approved_expenses", 0.90),
    "Ball Pen (Box of 50)": ("other_approved_expenses", 0.90),
}

# Curated, domain-diverse LoanTrack synthetic purchase descriptions across 8+ MSME activities
# Tuple: (description, family_group, expense_category, confidence)
LOANTRACK_CURATED_ITEMS: List[Tuple[str, str, str, float]] = [
    # 1. machinery_equipment
    ("Industrial sewing machine 550W", "sewing_machine", "machinery_equipment", 0.98),
    ("Single needle lockstitch sewing machine", "sewing_machine", "machinery_equipment", 0.98),
    ("4-thread overlock machine Juki", "overlock_machine", "machinery_equipment", 0.98),
    ("Electric cloth cutting machine 8 inch", "cloth_cutter", "machinery_equipment", 0.95),
    ("Steam iron press with boiler 2000W", "steam_press", "machinery_equipment", 0.95),
    ("Automatic milking machine single bucket", "milking_machine", "machinery_equipment", 0.98),
    ("Chaff cutter machine 2 HP electric", "chaff_cutter", "machinery_equipment", 0.98),
    ("Milk cream separator 100 LPH", "cream_separator", "machinery_equipment", 0.95),
    ("Commercial deep freezer 300L", "deep_freezer", "machinery_equipment", 0.95),
    ("Digital milk analyzer fat tester", "milk_analyzer", "machinery_equipment", 0.95),
    ("Poultry incubator 500 eggs automatic", "incubator", "machinery_equipment", 0.98),
    ("Feed pelletizer machine 3 HP", "pelletizer", "machinery_equipment", 0.98),
    ("Air compressor 50L 2 HP", "air_compressor", "machinery_equipment", 0.98),
    ("Inverter arc welding machine 250A", "welding_machine", "machinery_equipment", 0.98),
    ("Hydraulic two-wheeler lift ramp", "hydraulic_lift", "machinery_equipment", 0.95),
    ("Bench drill machine 13mm", "drill_machine", "machinery_equipment", 0.95),
    ("Commercial atta chakki flour mill 3 HP", "flour_mill", "machinery_equipment", 0.98),
    ("Dough kneader machine 15kg SS", "dough_kneader", "machinery_equipment", 0.98),
    ("Commercial 2-burner gas stove range", "commercial_stove", "machinery_equipment", 0.95),
    ("Electric sugarcane juice extractor", "juice_extractor", "machinery_equipment", 0.95),
    ("Submersible water pump 1.5 HP", "water_pump", "machinery_equipment", 0.95),
    ("Power tiller 7 HP diesel", "power_tiller", "machinery_equipment", 0.98),
    ("Knapsack battery sprayer 16L", "agri_sprayer", "machinery_equipment", 0.92),
    ("POS billing machine thermal printer", "pos_terminal", "machinery_equipment", 0.92),
    ("Electronic barcode scanner and billing PC", "pos_terminal", "machinery_equipment", 0.92),
    ("Heavy duty mixer grinder 1500W commercial", "commercial_mixer", "machinery_equipment", 0.95),
    ("Refrigerated display chiller 400L", "display_chiller", "machinery_equipment", 0.95),
    ("Woodworking planer machine 12 inch", "wood_planer", "machinery_equipment", 0.95),
    ("Embroidery machine computerized single head", "embroidery_machine", "machinery_equipment", 0.98),
    ("Cold press oil expeller machine", "oil_expeller", "machinery_equipment", 0.98),

    # 2. raw_materials_inventory
    ("Cotton fabric rolls 100m", "fabric_cotton", "raw_materials_inventory", 0.98),
    ("Poplin cloth bundle assorted colors", "fabric_cotton", "raw_materials_inventory", 0.95),
    ("Polyester sewing thread cones box of 24", "sewing_thread", "raw_materials_inventory", 0.95),
    ("Denim fabric roll 50m", "fabric_denim", "raw_materials_inventory", 0.98),
    ("Button and zipper assortment pack", "garment_trims", "raw_materials_inventory", 0.92),
    ("Interlining buckram roll 25m", "garment_trims", "raw_materials_inventory", 0.92),
    ("Cattle feed pellets 50kg bag", "cattle_feed", "raw_materials_inventory", 0.98),
    ("Mineral mixture supplement 10kg cattle", "cattle_feed", "raw_materials_inventory", 0.95),
    ("Dry fodder hay bales", "fodder", "raw_materials_inventory", 0.95),
    ("Broiler starter poultry feed 50kg", "poultry_feed", "raw_materials_inventory", 0.98),
    ("Day-old broiler chicks 200 nos", "poultry_chicks", "raw_materials_inventory", 0.95),
    ("Layer mash feed 50kg bag", "poultry_feed", "raw_materials_inventory", 0.98),
    ("Wheat flour maida 50kg sack", "flour_stock", "raw_materials_inventory", 0.95),
    ("Sugar 50kg wholesale bag", "sugar_stock", "raw_materials_inventory", 0.95),
    ("Mustard oil 15L tin", "cooking_oil", "raw_materials_inventory", 0.95),
    ("Pulses moong dal 30kg bag", "pulses_stock", "raw_materials_inventory", 0.95),
    ("Biscuits and snacks retail stock", "fmcg_stock", "raw_materials_inventory", 0.92),
    ("Packaged milk pouches wholesale lot", "dairy_stock", "raw_materials_inventory", 0.92),
    ("Hybrid paddy seeds 25kg bag", "agri_seeds", "raw_materials_inventory", 0.98),
    ("DAP fertilizer 50kg bag", "fertilizer", "raw_materials_inventory", 0.98),
    ("Neem coated urea 45kg bag", "fertilizer", "raw_materials_inventory", 0.98),
    ("Engine oil 20W40 1L bottles 20 pcs", "lubricants_stock", "raw_materials_inventory", 0.92),
    ("Two-wheeler brake shoes and clutch plates stock", "auto_spares_stock", "raw_materials_inventory", 0.92),
    ("Welding electrodes 3.15mm box", "welding_consumables", "raw_materials_inventory", 0.92),
    ("Plywood sheets 18mm 8x4", "plywood_raw", "raw_materials_inventory", 0.95),
    ("Fresh vegetables and spices bulk purchase", "food_ingredients", "raw_materials_inventory", 0.95),
    ("Paneer and butter wholesale block", "dairy_ingredients", "raw_materials_inventory", 0.95),
    ("Silk saree blouse piece wholesale lot", "fabric_silk", "raw_materials_inventory", 0.95),

    # 3. furniture_fixtures
    ("Tailoring cutting table 6x3 ft", "cutting_table", "furniture_fixtures", 0.98),
    ("Wooden workstation table with drawers", "work_table", "furniture_fixtures", 0.95),
    ("Slotted angle steel storage rack 5 shelves", "storage_rack", "furniture_fixtures", 0.98),
    ("Glass display counter 5 ft", "display_counter", "furniture_fixtures", 0.98),
    ("Shop cash counter wooden", "cash_counter", "furniture_fixtures", 0.95),
    ("Heavy duty workbench steel top", "workbench", "furniture_fixtures", 0.95),
    ("Customer waiting chairs 4 seater", "chairs", "furniture_fixtures", 0.95),
    ("Ergonomic sewing operator stool", "stools", "furniture_fixtures", 0.95),
    ("Wall mounted garment display stand", "display_stand", "furniture_fixtures", 0.92),
    ("Stainless steel dining table 4 seater", "dining_table", "furniture_fixtures", 0.95),
    ("LED shop tube lights and fixtures 10 pcs", "shop_lighting", "furniture_fixtures", 0.88),
    ("Aluminum glass partition for shop", "shop_partition", "furniture_fixtures", 0.90),
    ("Iron almirah storage cabinet", "storage_cabinet", "furniture_fixtures", 0.95),
    ("Poultry drinker and feeder stand", "poultry_fixtures", "furniture_fixtures", 0.88),
    ("Dairy milk can storage stand", "dairy_stand", "furniture_fixtures", 0.90),

    # 4. tools_accessories
    ("Heavy duty tailoring scissors 10 inch", "scissors", "tools_accessories", 0.98),
    ("Pinking shears zigzag scissors", "scissors", "tools_accessories", 0.98),
    ("Measuring tape and French curve ruler set", "measuring_tools", "tools_accessories", 0.98),
    ("Sewing machine bobbins and needles pack", "sewing_accessories", "tools_accessories", 0.95),
    ("Tailor chalk and seam ripper kit", "tailor_kit", "tools_accessories", 0.95),
    ("Chrome vanadium spanner set 12 pcs", "spanner_set", "tools_accessories", 0.98),
    ("Socket wrench set 46 pcs", "wrench_set", "tools_accessories", 0.98),
    ("Digital multimeter clamp meter", "multimeter", "tools_accessories", 0.95),
    ("Soldering iron station 60W", "soldering_iron", "tools_accessories", 0.95),
    ("Electronic platform weighing scale 100kg", "weighing_scale", "tools_accessories", 0.95),
    ("Digital kitchen weighing scale 10kg", "weighing_scale", "tools_accessories", 0.95),
    ("Stainless steel milk cans 40L 2 pcs", "milk_cans", "tools_accessories", 0.92),
    ("Lactometer and thermometer kit", "dairy_tools", "tools_accessories", 0.95),
    ("Screwdriver and pliers tool kit", "hand_tools", "tools_accessories", 0.98),
    ("Angle grinder cutting discs 10 pcs", "grinder_accessories", "tools_accessories", 0.92),
    ("Chef knives and chopping board set", "kitchen_tools", "tools_accessories", 0.95),
    ("Agricultural hand hoe and sickle set", "agri_hand_tools", "tools_accessories", 0.95),

    # 5. rent_utilities
    ("Shop monthly rent January 2026", "shop_rent", "rent_utilities", 0.98),
    ("Workshop premises lease rent", "shop_rent", "rent_utilities", 0.98),
    ("Commercial electricity bill BESCOM", "electricity_bill", "rent_utilities", 0.98),
    ("Three phase power connection bill", "electricity_bill", "rent_utilities", 0.98),
    ("Municipal water supply charges", "water_bill", "rent_utilities", 0.98),
    ("Commercial LPG cylinder refill 19kg", "commercial_gas", "rent_utilities", 0.95),
    ("Broadband internet monthly bill", "internet_bill", "rent_utilities", 0.95),
    ("Diesel generator fuel for shop backup", "generator_fuel", "rent_utilities", 0.90),
    ("Cold storage monthly rental charges", "cold_storage_rent", "rent_utilities", 0.95),
    ("Market stall monthly fee", "stall_rent", "rent_utilities", 0.95),

    # 6. transportation_logistics
    ("Tempo hire for machinery delivery", "tempo_hire", "transportation_logistics", 0.98),
    ("Mini truck freight charges", "truck_freight", "transportation_logistics", 0.98),
    ("Loading and unloading labour charges", "loading_charges", "transportation_logistics", 0.95),
    ("Courier and parcel dispatch charges", "courier_charges", "transportation_logistics", 0.95),
    ("Transport bill for cattle feed delivery", "feed_transport", "transportation_logistics", 0.95),
    ("Lorry transport charges Mumbai to Pune", "lorry_freight", "transportation_logistics", 0.98),
    ("Packing crates and bubble wrap for transit", "transit_packing", "transportation_logistics", 0.88),
    ("E-rickshaw local goods delivery fare", "local_delivery", "transportation_logistics", 0.95),
    ("Railway parcel freight charges", "rail_freight", "transportation_logistics", 0.95),

    # 7. repairs_maintenance
    ("Sewing machine motor rewinding and repair", "machine_repair", "repairs_maintenance", 0.98),
    ("Overlock machine servicing and oil change", "machine_servicing", "repairs_maintenance", 0.98),
    ("Shop electrical wiring repair", "electrical_repair", "repairs_maintenance", 0.95),
    ("Deep freezer compressor gas refill", "freezer_repair", "repairs_maintenance", 0.95),
    ("Scissors and blade sharpening service", "blade_sharpening", "repairs_maintenance", 0.95),
    ("Water pump bearing replacement", "pump_repair", "repairs_maintenance", 0.95),
    ("Shop shutter welding and painting repair", "shutter_repair", "repairs_maintenance", 0.92),
    ("Generator annual maintenance service", "generator_service", "repairs_maintenance", 0.95),
    ("Poultry shed roof sheet repair", "shed_repair", "repairs_maintenance", 0.92),
    ("Air compressor valve replacement", "compressor_repair", "repairs_maintenance", 0.95),

    # 8. marketing_services
    ("LED glow sign board for tailoring shop", "shop_signage", "marketing_services", 0.98),
    ("Flex banner and hoarding printing", "banner_printing", "marketing_services", 0.98),
    ("Visiting cards and pamphlet printing 1000 pcs", "print_marketing", "marketing_services", 0.98),
    ("GST registration and accounting fee", "accounting_service", "marketing_services", 0.95),
    ("Udyam MSME registration consultancy", "consultancy_service", "marketing_services", 0.95),
    ("Local newspaper advertisement charges", "ad_charges", "marketing_services", 0.95),
    ("Google Business profile setup service", "digital_marketing", "marketing_services", 0.95),
    ("Logo design and packaging label printing", "branding_design", "marketing_services", 0.92),
    ("FSSAI food license consultancy fee", "license_service", "marketing_services", 0.92),

    # 9. other_approved_expenses
    ("ABC dry powder fire extinguisher 4kg", "fire_safety", "other_approved_expenses", 0.95),
    ("Wall mounted first aid medical box", "first_aid", "other_approved_expenses", 0.95),
    ("Bill book and cash memo pads 10 nos", "stationery_pads", "other_approved_expenses", 0.92),
    ("Biodegradable carry bags 500 pcs", "carry_bags", "other_approved_expenses", 0.88),
    ("Shop CCTV camera 2 unit kit", "security_cctv", "other_approved_expenses", 0.90),
    ("Heavy duty padlock and security latch", "security_locks", "other_approved_expenses", 0.90),
    ("Waste bin and cleaning broom set", "sanitation_supplies", "other_approved_expenses", 0.90),
    ("Plastic apron and safety gloves pack", "safety_ppe", "other_approved_expenses", 0.90),
    ("Pest control treatment for grocery store", "pest_control", "other_approved_expenses", 0.90),

    # 10. unknown_unclear
    ("Misc item", "misc_generic", "unknown_unclear", 0.95),
    ("General goods", "misc_generic", "unknown_unclear", 0.95),
    ("Item 1", "misc_generic", "unknown_unclear", 0.95),
    ("Commercial machine component", "ambiguous_component", "unknown_unclear", 0.90),
    ("Assorted items as per list", "misc_generic", "unknown_unclear", 0.95),
    ("Sundry charges", "misc_generic", "unknown_unclear", 0.95),
    ("Cash purchase", "misc_generic", "unknown_unclear", 0.95),
    ("Material supply", "ambiguous_material", "unknown_unclear", 0.90),
    ("Service charge", "ambiguous_service", "unknown_unclear", 0.85),
    ("Hardware item", "ambiguous_hardware", "unknown_unclear", 0.85),
    ("XYZ-9941-AB", "garbled_code", "unknown_unclear", 0.95),
    ("Special order", "misc_generic", "unknown_unclear", 0.95),
    ("Balance amount", "misc_generic", "unknown_unclear", 0.95),
    ("Other charges", "misc_generic", "unknown_unclear", 0.95),
]

WILDRECEIPT_UNAMBIGUOUS_FOOD = {
    "bananas", "coffee", "espresso", "water", "coke", "frenchfries",
    "garlicnaan", "lattemacchiato", "icecream", "milk", "bread", "eggs",
    "chicken", "rice", "tea", "juice", "pizza", "burger", "salad", "sandwich",
}


def make_family_group(desc: str, explicit_group: str = "") -> str:
    if explicit_group:
        return explicit_group
    n = normalize_description(desc)
    # Strip trailing numbers/units so variants stay together
    base = re.sub(r"\b\d+(?:\.\d+)?\s*(?:kg|g|l|ml|w|pcs|m|mm|hp|ft|lph|ton|inch)?\b", "", n)
    base = re.sub(r"\s+", " ", base).strip()
    return base[:40] if base else n[:40]


def build_dataset(raw_dir: Path, out_dir: Path, seed: int = 42) -> Dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    records: List[Dict[str, Any]] = []
    seen_norm = set()

    # 1. Indian GST train split (unique items only)
    gst_path = raw_dir / "indian_gst_invoices" / "synthetic"
    if gst_path.exists():
        ds = load_from_disk(str(gst_path))["train"]
        tr_rows = [r for r in ds if r.get("split") == "train"]
        for r in tr_rows:
            lbl = json.loads(r["label"])
            for li in lbl.get("line_items", []):
                orig = str(li.get("description", "")).strip()
                norm = normalize_description(orig)
                if not norm or norm in seen_norm or orig not in GST_TRAIN_MAPPING:
                    continue
                cat, conf = GST_TRAIN_MAPPING[orig]
                seen_norm.add(norm)
                records.append({
                    "record_id": f"gst_tr_{len(records):04d}",
                    "original_description": orig,
                    "normalised_description": norm,
                    "family_group": make_family_group(orig),
                    "expense_category": cat,
                    "source_dataset": "Divya52/indian-gst-invoices (train)",
                    "source_document_id": r["id"],
                    "original_hsn_code": str(li.get("hsn_sac") or ""),
                    "annotation_method": "hsn_and_description_mapping",
                    "reviewer_status": "WEAK_LABEL",
                    "label_confidence": conf,
                    "is_synthetic": True,
                })

    # 2. WildReceipt train.txt (only unambiguous food/grocery stock + cryptic POS codes as unknown_unclear)
    wild_train = raw_dir / "wildreceipt" / "wildreceipt" / "train.txt"
    if wild_train.exists():
        wild_added_food = 0
        wild_added_unk = 0
        with open(wild_train, "r", encoding="utf-8") as f:
            for doc_idx, ln in enumerate(f):
                if not ln.strip():
                    continue
                obj = json.loads(ln)
                for a in obj.get("annotations", []):
                    if a.get("label") != 11:
                        continue
                    orig = str(a.get("text", "")).strip()
                    norm = normalize_description(orig)
                    if not norm or norm in seen_norm or not is_valid_description(orig):
                        continue
                    compact = norm.replace(" ", "")
                    if compact in WILDRECEIPT_UNAMBIGUOUS_FOOD and wild_added_food < 25:
                        seen_norm.add(norm)
                        wild_added_food += 1
                        records.append({
                            "record_id": f"wild_tr_{len(records):04d}",
                            "original_description": orig,
                            "normalised_description": norm,
                            "family_group": f"wild_{compact}",
                            "expense_category": "raw_materials_inventory",
                            "source_dataset": "WildReceipt (train)",
                            "source_document_id": obj.get("file_name", str(doc_idx)),
                            "original_hsn_code": "",
                            "annotation_method": "wildreceipt_unambiguous_food_mapping",
                            "reviewer_status": "WEAK_LABEL",
                            "label_confidence": 0.85,
                            "is_synthetic": False,
                        })
                    elif re.match(r"^[A-Z0-9\-]{4,14}$", orig) and not any(w in norm for w in ["tea", "milk", "rice", "water", "coke", "egg"]) and wild_added_unk < 20:
                        seen_norm.add(norm)
                        wild_added_unk += 1
                        records.append({
                            "record_id": f"wild_tr_{len(records):04d}",
                            "original_description": orig,
                            "normalised_description": norm,
                            "family_group": f"wild_pos_{wild_added_unk}",
                            "expense_category": "unknown_unclear",
                            "source_dataset": "WildReceipt (train)",
                            "source_document_id": obj.get("file_name", str(doc_idx)),
                            "original_hsn_code": "",
                            "annotation_method": "cryptic_pos_code_unknown",
                            "reviewer_status": "WEAK_LABEL",
                            "label_confidence": 0.90,
                            "is_synthetic": False,
                        })

    # 3. LoanTrack Curated Synthetic MSME Items
    for orig, fam, cat, conf in LOANTRACK_CURATED_ITEMS:
        norm = normalize_description(orig)
        if not norm or norm in seen_norm:
            continue
        seen_norm.add(norm)
        records.append({
            "record_id": f"lt_syn_{len(records):04d}",
            "original_description": orig,
            "normalised_description": norm,
            "family_group": fam,
            "expense_category": cat,
            "source_dataset": "LoanTrack_Custom_Synthetic",
            "source_document_id": f"syn_plan_{fam}",
            "original_hsn_code": "",
            "annotation_method": "curated_loantrack_synthetic",
            "reviewer_status": "SYNTHETIC_LABEL",
            "label_confidence": conf,
            "is_synthetic": True,
        })

    df = pd.DataFrame(records)

    # Leakage-safe grouped stratified split (~70% train / ~15% val / ~15% test)
    # 7 folds: 5 folds train (~71%), 1 fold val (~14.3%), 1 fold test (~14.3%)
    sgkf = StratifiedGroupKFold(n_splits=7, shuffle=True, random_state=seed)
    df["split"] = "train"
    folds = list(sgkf.split(df, df["expense_category"], df["family_group"]))
    val_idx = folds[0][1]
    test_idx = folds[1][1]
    df.loc[val_idx, "split"] = "val"
    df.loc[test_idx, "split"] = "test"

    dataset_csv = out_dir / "purchase_classification_dataset.csv"
    df.to_csv(dataset_csv, index=False)

    # Export human-review queue CSV (prioritizing WEAK_LABEL and lower-confidence items)
    review_df = df[df["reviewer_status"].isin(["WEAK_LABEL", "UNREVIEWED"]) | (df["label_confidence"] < 0.92)].copy()
    review_df["human_corrected_category"] = ""
    review_df["human_reviewer_notes"] = ""
    review_csv = out_dir / "human_review_queue.csv"
    review_df.to_csv(review_csv, index=False)

    summary = {
        "total_records": int(len(df)),
        "splits": df["split"].value_counts().to_dict(),
        "categories": df["expense_category"].value_counts().to_dict(),
        "sources": df["source_dataset"].value_counts().to_dict(),
        "is_synthetic_counts": df["is_synthetic"].value_counts().to_dict(),
        "human_review_queue_count": int(len(review_df)),
        "dataset_csv": str(dataset_csv),
        "review_csv": str(review_csv),
    }
    return summary


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw-dir", default="C:/LoanTrack_data/raw")
    parser.add_argument("--out-dir", default="ml/data/annotations/purchase_classification")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    summary = build_dataset(Path(args.raw_dir), Path(args.out_dir), seed=args.seed)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

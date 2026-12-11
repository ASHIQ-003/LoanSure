"""Custom LoanTrack Phase 5 loan-purpose matching dataset builder with grouped splits."""

import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Tuple

import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold

from ml.src.matching.text_normalizer import normalize_for_matching


# 8+ diverse MSME business activities with realistic approved plans & test scenarios
# Each activity defines: (approved_activity, approved_lines_list, scenario_cases)
# Scenario case: (purchase_desc, amount, predicted_cat, cls_conf, ocr_conf, match_label, template_group, note)
BUSINESS_SCENARIOS: List[Dict[str, Any]] = [
    {
        "activity": "Tailoring business",
        "lines": [
            {"line_id": "TL-1", "description": "Industrial sewing machines", "category": "machinery_equipment", "approved_amount": 50000, "restrictions": ["no domestic consumer electronics"]},
            {"line_id": "TL-2", "description": "Fabric and tailoring raw materials", "category": "raw_materials_inventory", "approved_amount": 30000, "restrictions": []},
            {"line_id": "TL-3", "description": "Cutting table and operator stools", "category": "furniture_fixtures", "approved_amount": 15000, "restrictions": []},
            {"line_id": "TL-4", "description": "Cutting equipment and tailoring scissors", "category": "tools_accessories", "approved_amount": 10000, "restrictions": []},
        ],
        "cases": [
            ("Industrial sewing machine 550W", 40000, "machinery_equipment", 0.91, 0.94, "ALIGNED", "tl_sewing", "Direct match"),
            ("Single needle lockstitch stitching machine", 32000, "machinery_equipment", 0.89, 0.92, "ALIGNED", "tl_lockstitch", "Synonym match"),
            ("4-thread overlock machine Juki", 26000, "machinery_equipment", 0.88, 0.93, "ALIGNED", "tl_overlock", "Tailoring machinery"),
            ("Cotton fabric rolls 100m", 18000, "raw_materials_inventory", 0.92, 0.95, "ALIGNED", "tl_fabric", "Direct raw material"),
            ("Polyester sewing thread cones box of 24", 4500, "raw_materials_inventory", 0.85, 0.91, "ALIGNED", "tl_thread", "Tailoring input"),
            ("Tailoring cutting table 6x3 ft", 9500, "furniture_fixtures", 0.90, 0.94, "ALIGNED", "tl_table", "Direct furniture"),
            ("Heavy duty tailoring scissors 10 inch", 1800, "tools_accessories", 0.93, 0.96, "ALIGNED", "tl_scissors", "Direct tool"),
            ("Steam iron press with boiler 2000W", 12000, "machinery_equipment", 0.80, 0.92, "POSSIBLY_ALIGNED", "tl_iron", "Plausible garment finishing equipment, not explicitly named"),
            ("LED glow sign board for tailoring shop", 6500, "marketing_services", 0.86, 0.91, "POSSIBLY_ALIGNED", "tl_signage", "Related to shop setup, category not in plan"),
            ("Sewing machine motor rewinding and repair", 1500, "repairs_maintenance", 0.84, 0.90, "POSSIBLY_ALIGNED", "tl_repair", "Maintenance of approved asset"),
            ("LED Smart Television 43 inch", 30000, "machinery_equipment", 0.62, 0.95, "NOT_MATCHED_TO_PROVIDED_PLAN", "unrel_tv", "Consumer electronics / restricted"),
            ("Gold jewelry bangles", 45000, "raw_materials_inventory", 0.45, 0.93, "NOT_MATCHED_TO_PROVIDED_PLAN", "unrel_jewelry", "Unrelated personal item"),
            ("Two-wheeler motorcycle helmet", 2200, "tools_accessories", 0.55, 0.94, "NOT_MATCHED_TO_PROVIDED_PLAN", "unrel_helmet", "Unrelated item"),
            ("Commercial machine component", 5500, "unknown_unclear", 0.35, 0.90, "INSUFFICIENT_INFORMATION", "ambig_comp", "Ambiguous description"),
            ("Misc item", 1200, "unknown_unclear", 0.25, 0.88, "INSUFFICIENT_INFORMATION", "ambig_misc", "Generic description"),
            ("Cotton fabric rolls 100m", 18000, "raw_materials_inventory", 0.92, 0.42, "INSUFFICIENT_INFORMATION", "tl_fabric_lowocr", "Low OCR confidence"),
        ],
    },
    {
        "activity": "Small grocery store",
        "lines": [
            {"line_id": "GR-1", "description": "Grocery inventory grains oil pulses and FMCG stock", "category": "raw_materials_inventory", "approved_amount": 80000, "restrictions": ["no alcohol or tobacco"]},
            {"line_id": "GR-2", "description": "Display racks and storage shelves", "category": "furniture_fixtures", "approved_amount": 25000, "restrictions": []},
            {"line_id": "GR-3", "description": "Commercial deep freezer and POS billing machine", "category": "machinery_equipment", "approved_amount": 40000, "restrictions": []},
            {"line_id": "GR-4", "description": "Electronic weighing scale", "category": "tools_accessories", "approved_amount": 6000, "restrictions": []},
        ],
        "cases": [
            ("Basmati Rice 25kg Bag", 12000, "raw_materials_inventory", 0.95, 0.96, "ALIGNED", "gr_rice", "Direct grocery stock"),
            ("Refined Sunflower Oil 15L", 9500, "raw_materials_inventory", 0.93, 0.94, "ALIGNED", "gr_oil", "Direct grocery stock"),
            ("Toor Dal 30kg bag", 8400, "raw_materials_inventory", 0.94, 0.95, "ALIGNED", "gr_dal", "Direct grocery stock"),
            ("Slotted angle steel storage rack 5 shelves", 14000, "furniture_fixtures", 0.91, 0.93, "ALIGNED", "gr_rack", "Direct fixture"),
            ("Commercial deep freezer 300L", 28000, "machinery_equipment", 0.90, 0.94, "ALIGNED", "gr_freezer", "Direct equipment"),
            ("Electronic platform weighing scale 100kg", 4800, "tools_accessories", 0.89, 0.92, "ALIGNED", "gr_scale", "Direct weighing tool"),
            ("Biodegradable carry bags 500 pcs", 1800, "other_approved_expenses", 0.78, 0.91, "POSSIBLY_ALIGNED", "gr_bags", "Plausible grocery packaging"),
            ("Shop monthly rent January 2026", 8000, "rent_utilities", 0.92, 0.94, "POSSIBLY_ALIGNED", "gr_rent", "Operating cost not listed in plan"),
            ("Beer and liquor bottles case", 15000, "raw_materials_inventory", 0.70, 0.95, "NOT_MATCHED_TO_PROVIDED_PLAN", "gr_alcohol_restr", "Explicitly restricted alcohol"),
            ("Industrial arc welding machine 250A", 22000, "machinery_equipment", 0.92, 0.95, "NOT_MATCHED_TO_PROVIDED_PLAN", "unrel_welder", "Machinery for different trade"),
            ("General goods", 3400, "unknown_unclear", 0.28, 0.89, "INSUFFICIENT_INFORMATION", "ambig_goods", "Uninformative description"),
        ],
    },
    {
        "activity": "Dairy business",
        "lines": [
            {"line_id": "DY-1", "description": "Milking machine and milk cream separator", "category": "machinery_equipment", "approved_amount": 60000, "restrictions": []},
            {"line_id": "DY-2", "description": "Cattle feed pellets and dry fodder", "category": "raw_materials_inventory", "approved_amount": 40000, "restrictions": []},
            {"line_id": "DY-3", "description": "Stainless steel milk cans and lactometer", "category": "tools_accessories", "approved_amount": 12000, "restrictions": []},
        ],
        "cases": [
            ("Automatic milking machine single bucket", 35000, "machinery_equipment", 0.94, 0.95, "ALIGNED", "dy_milking", "Direct dairy equipment"),
            ("Milk cream separator 100 LPH", 18000, "machinery_equipment", 0.88, 0.93, "ALIGNED", "dy_separator", "Direct dairy equipment"),
            ("Cattle feed pellets 50kg bag", 16000, "raw_materials_inventory", 0.95, 0.96, "ALIGNED", "dy_feed", "Direct cattle feed"),
            ("Dry fodder hay bales", 9000, "raw_materials_inventory", 0.91, 0.92, "ALIGNED", "dy_fodder", "Direct fodder"),
            ("Stainless steel milk cans 40L 2 pcs", 7200, "tools_accessories", 0.87, 0.93, "ALIGNED", "dy_cans", "Direct dairy accessories"),
            ("Chaff cutter machine 2 HP electric", 21000, "machinery_equipment", 0.90, 0.94, "POSSIBLY_ALIGNED", "dy_chaff", "Related dairy fodder equipment, not explicitly named"),
            ("Transport bill for cattle feed delivery", 2500, "transportation_logistics", 0.89, 0.91, "POSSIBLY_ALIGNED", "dy_transport", "Logistics for approved feed"),
            ("Embroidery machine computerized single head", 55000, "machinery_equipment", 0.93, 0.95, "NOT_MATCHED_TO_PROVIDED_PLAN", "unrel_embroid", "Tailoring equipment"),
            ("Gaming console PS5", 49000, "machinery_equipment", 0.60, 0.96, "NOT_MATCHED_TO_PROVIDED_PLAN", "unrel_console", "Unrelated consumer item"),
            ("Material supply", 4200, "unknown_unclear", 0.30, 0.85, "INSUFFICIENT_INFORMATION", "ambig_mat", "Ambiguous"),
        ],
    },
    {
        "activity": "Poultry business",
        "lines": [
            {"line_id": "PL-1", "description": "Poultry incubator and feed pelletizer", "category": "machinery_equipment", "approved_amount": 55000, "restrictions": []},
            {"line_id": "PL-2", "description": "Day-old broiler chicks and poultry feed", "category": "raw_materials_inventory", "approved_amount": 45000, "restrictions": []},
            {"line_id": "PL-3", "description": "Poultry drinker and feeder stand", "category": "furniture_fixtures", "approved_amount": 10000, "restrictions": []},
        ],
        "cases": [
            ("Poultry incubator 500 eggs automatic", 38000, "machinery_equipment", 0.95, 0.95, "ALIGNED", "pl_incubator", "Direct poultry equipment"),
            ("Broiler starter poultry feed 50kg", 22000, "raw_materials_inventory", 0.94, 0.96, "ALIGNED", "pl_feed", "Direct poultry feed"),
            ("Day-old broiler chicks 200 nos", 12000, "raw_materials_inventory", 0.92, 0.93, "ALIGNED", "pl_chicks", "Direct poultry stock"),
            ("Poultry drinker and feeder stand", 8500, "furniture_fixtures", 0.86, 0.92, "ALIGNED", "pl_fixtures", "Direct fixtures"),
            ("Poultry shed roof sheet repair", 6000, "repairs_maintenance", 0.85, 0.91, "POSSIBLY_ALIGNED", "pl_shed", "Facility maintenance for poultry"),
            ("Split AC 1.5 Ton", 36000, "machinery_equipment", 0.82, 0.95, "NOT_MATCHED_TO_PROVIDED_PLAN", "unrel_ac", "Not in poultry plan"),
            ("Cash purchase", 2800, "unknown_unclear", 0.22, 0.90, "INSUFFICIENT_INFORMATION", "ambig_cash", "No item detail"),
        ],
    },
    {
        "activity": "Repair workshop",
        "lines": [
            {"line_id": "RW-1", "description": "Air compressor welding machine and hydraulic lift", "category": "machinery_equipment", "approved_amount": 70000, "restrictions": []},
            {"line_id": "RW-2", "description": "Spanner set socket wrench multimeter and hand tools", "category": "tools_accessories", "approved_amount": 25000, "restrictions": []},
            {"line_id": "RW-3", "description": "Engine oil and spare parts stock", "category": "raw_materials_inventory", "approved_amount": 30000, "restrictions": []},
        ],
        "cases": [
            ("Air compressor 50L 2 HP", 24000, "machinery_equipment", 0.93, 0.95, "ALIGNED", "rw_comp", "Direct workshop machine"),
            ("Inverter arc welding machine 250A", 19000, "machinery_equipment", 0.94, 0.94, "ALIGNED", "rw_weld", "Direct workshop machine"),
            ("Chrome vanadium spanner set 12 pcs", 4200, "tools_accessories", 0.95, 0.96, "ALIGNED", "rw_spanner", "Direct hand tools"),
            ("Digital multimeter clamp meter", 2600, "tools_accessories", 0.92, 0.95, "ALIGNED", "rw_meter", "Direct diagnostic tool"),
            ("Engine oil 20W40 1L bottles 20 pcs", 7500, "raw_materials_inventory", 0.90, 0.93, "ALIGNED", "rw_oil", "Direct workshop consumables"),
            ("Heavy duty workbench steel top", 11000, "furniture_fixtures", 0.88, 0.92, "POSSIBLY_ALIGNED", "rw_bench", "Useful workshop furniture, not in plan"),
            ("Basmati Rice 25kg Bag", 3000, "raw_materials_inventory", 0.94, 0.95, "NOT_MATCHED_TO_PROVIDED_PLAN", "unrel_rice", "Grocery item in repair workshop"),
            ("Hardware item", 1900, "unknown_unclear", 0.35, 0.88, "INSUFFICIENT_INFORMATION", "ambig_hw", "Too vague"),
        ],
    },
    {
        "activity": "Small food business",
        "lines": [
            {"line_id": "FB-1", "description": "Commercial gas stove dough kneader and flour mill", "category": "machinery_equipment", "approved_amount": 60000, "restrictions": []},
            {"line_id": "FB-2", "description": "Wheat flour sugar cooking oil and spices", "category": "raw_materials_inventory", "approved_amount": 35000, "restrictions": []},
            {"line_id": "FB-3", "description": "Stainless steel dining tables and display counter", "category": "furniture_fixtures", "approved_amount": 25000, "restrictions": []},
        ],
        "cases": [
            ("Dough kneader machine 15kg SS", 28000, "machinery_equipment", 0.93, 0.94, "ALIGNED", "fb_kneader", "Direct bakery machine"),
            ("Commercial 2-burner gas stove range", 16000, "machinery_equipment", 0.91, 0.95, "ALIGNED", "fb_stove", "Direct kitchen equipment"),
            ("Wheat flour maida 50kg sack", 4200, "raw_materials_inventory", 0.94, 0.96, "ALIGNED", "fb_flour", "Direct food ingredient"),
            ("Glass display counter 5 ft", 15000, "furniture_fixtures", 0.90, 0.93, "ALIGNED", "fb_counter", "Direct fixture"),
            ("Commercial LPG cylinder refill 19kg", 2100, "rent_utilities", 0.89, 0.92, "POSSIBLY_ALIGNED", "fb_lpg", "Fuel utility for approved stove"),
            ("FSSAI food license consultancy fee", 3500, "marketing_services", 0.87, 0.91, "POSSIBLY_ALIGNED", "fb_fssai", "Regulatory compliance for food business"),
            ("Power tiller 7 HP diesel", 65000, "machinery_equipment", 0.94, 0.95, "NOT_MATCHED_TO_PROVIDED_PLAN", "unrel_tiller", "Agricultural machinery"),
            ("Item 1", 900, "unknown_unclear", 0.20, 0.87, "INSUFFICIENT_INFORMATION", "ambig_item1", "Uninformative"),
        ],
    },
    {
        "activity": "Agricultural activity",
        "lines": [
            {"line_id": "AG-1", "description": "Power tiller water pump and battery sprayer", "category": "machinery_equipment", "approved_amount": 85000, "restrictions": []},
            {"line_id": "AG-2", "description": "Hybrid paddy seeds urea and DAP fertilizer", "category": "raw_materials_inventory", "approved_amount": 30000, "restrictions": []},
            {"line_id": "AG-3", "description": "Agricultural hand hoe and sickle set", "category": "tools_accessories", "approved_amount": 5000, "restrictions": []},
        ],
        "cases": [
            ("Power tiller 7 HP diesel", 62000, "machinery_equipment", 0.95, 0.96, "ALIGNED", "ag_tiller", "Direct agri machinery"),
            ("Submersible water pump 1.5 HP", 18000, "machinery_equipment", 0.92, 0.94, "ALIGNED", "ag_pump", "Direct irrigation pump"),
            ("Hybrid paddy seeds 25kg bag", 5500, "raw_materials_inventory", 0.94, 0.95, "ALIGNED", "ag_seeds", "Direct seeds"),
            ("DAP fertilizer 50kg bag", 4200, "raw_materials_inventory", 0.95, 0.96, "ALIGNED", "ag_fert", "Direct fertilizer"),
            ("Agricultural hand hoe and sickle set", 2200, "tools_accessories", 0.91, 0.93, "ALIGNED", "ag_tools", "Direct hand tools"),
            ("Mini truck freight charges", 3000, "transportation_logistics", 0.90, 0.92, "POSSIBLY_ALIGNED", "ag_freight", "Transport for approved inputs"),
            ("Office Table", 8500, "furniture_fixtures", 0.92, 0.94, "NOT_MATCHED_TO_PROVIDED_PLAN", "unrel_desk", "Office furniture not in farm plan"),
            ("Sundry charges", 1500, "unknown_unclear", 0.25, 0.90, "INSUFFICIENT_INFORMATION", "ambig_sundry", "Vague"),
        ],
    },
    {
        "activity": "Digital signage and electronics shop",
        "lines": [
            {"line_id": "EL-1", "description": "Commercial display television and digital signage screens", "category": "machinery_equipment", "approved_amount": 60000, "restrictions": []},
            {"line_id": "EL-2", "description": "Shop counter and display stand", "category": "furniture_fixtures", "approved_amount": 20000, "restrictions": []},
        ],
        "cases": [
            ("LED Smart Television 43 inch", 30000, "machinery_equipment", 0.85, 0.95, "ALIGNED", "el_tv_aligned", "Same TV item is ALIGNED here because plan explicitly approves display television!"),
            ("Wall mounted garment display stand", 6000, "furniture_fixtures", 0.82, 0.93, "POSSIBLY_ALIGNED", "el_stand", "Display fixture"),
            ("Cattle feed pellets 50kg bag", 5000, "raw_materials_inventory", 0.95, 0.95, "NOT_MATCHED_TO_PROVIDED_PLAN", "unrel_cattle", "Unrelated dairy feed"),
        ],
    },
]


def build_matching_dataset(out_dir: Path, seed: int = 42) -> Dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    records: List[Dict[str, Any]] = []
    idx = 0

    for b_idx, biz in enumerate(BUSINESS_SCENARIOS):
        act = biz["activity"]
        plan_lines = biz["lines"]
        plan_text = " | ".join(f"{l['line_id']}: {l['description']} ({l['category']}, Rs.{l['approved_amount']})" for l in plan_lines)
        for p_desc, amt, pred_cat, cls_conf, ocr_conf, label, tmpl_grp, note in biz["cases"]:
            idx += 1
            # Pick best matching approved line for metadata reference (if aligned/possibly aligned)
            best_line = next((l for l in plan_lines if l["category"] == pred_cat), plan_lines[0])
            records.append({
                "scenario_id": f"MATCH-{idx:04d}",
                "approved_activity": act,
                "approved_plan_json": json.dumps({"loan_id": f"SYN-{b_idx+1:03d}", "approved_activity": act, "approved_expense_lines": plan_lines}),
                "approved_plan_text": plan_text,
                "approved_expense_category": best_line["category"],
                "approved_expense_description": best_line["description"],
                "purchase_description": p_desc,
                "normalised_purchase_description": normalize_for_matching(p_desc),
                "purchase_amount": amt,
                "predicted_category": pred_cat,
                "classification_confidence": cls_conf,
                "ocr_confidence": ocr_conf,
                "matching_status": label,
                "template_group": tmpl_grp,
                "annotation_source": "LoanTrack_Synthetic_Matching_v1",
                "annotation_note": note,
                "is_synthetic": True,
                "reviewer_status": "SYNTHETIC_LABEL",
            })

    # Add incomplete-plan edge cases (plan has empty lines -> INSUFFICIENT_INFORMATION)
    records.append({
        "scenario_id": f"MATCH-{idx+1:04d}",
        "approved_activity": "Tailoring business",
        "approved_plan_json": json.dumps({"loan_id": "SYN-INCOMPLETE", "approved_activity": "Tailoring business", "approved_expense_lines": []}),
        "approved_plan_text": "",
        "approved_expense_category": "",
        "approved_expense_description": "",
        "purchase_description": "Industrial sewing machine 550W",
        "normalised_purchase_description": "industrial sewing machine 550w",
        "purchase_amount": 40000,
        "predicted_category": "machinery_equipment",
        "classification_confidence": 0.91,
        "ocr_confidence": 0.94,
        "matching_status": "INSUFFICIENT_INFORMATION",
        "template_group": "incomplete_plan_1",
        "annotation_source": "LoanTrack_Synthetic_Matching_v1",
        "annotation_note": "Approved plan has no expense lines",
        "is_synthetic": True,
        "reviewer_status": "SYNTHETIC_LABEL",
    })

    df = pd.DataFrame(records)
    # Leakage-safe grouped split (~70% train / ~15% val / ~15% test) by template_group
    sgkf = StratifiedGroupKFold(n_splits=6, shuffle=True, random_state=seed)
    df["split"] = "train"
    folds = list(sgkf.split(df, df["matching_status"], df["template_group"]))
    df.loc[folds[0][1], "split"] = "val"
    df.loc[folds[1][1], "split"] = "test"

    ds_path = out_dir / "purpose_matching_dataset.csv"
    df.to_csv(ds_path, index=False)

    # Human review queue
    rev_df = df[["scenario_id", "approved_activity", "approved_plan_text", "purchase_description", "purchase_amount", "matching_status", "annotation_note", "is_synthetic", "reviewer_status"]].copy()
    rev_df["human_verified_status"] = ""
    rev_df["human_notes"] = ""
    rev_path = out_dir / "human_review_queue.csv"
    rev_df.to_csv(rev_path, index=False)

    return {
        "total_scenarios": int(len(df)),
        "splits": df["split"].value_counts().to_dict(),
        "labels": df["matching_status"].value_counts().to_dict(),
        "activities": df["approved_activity"].value_counts().to_dict(),
        "dataset_csv": str(ds_path),
        "review_csv": str(rev_path),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out-dir", default="ml/data/annotations/purpose_matching")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    summary = build_matching_dataset(Path(args.out_dir), seed=args.seed)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

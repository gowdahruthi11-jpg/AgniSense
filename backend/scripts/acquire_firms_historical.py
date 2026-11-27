"""
AgniSense AI — Historical FIRMS Ingestion & Independent Label Construction Pipeline (Phase 4A.2)
Processes multi-year, multi-region historical FIRMS observations (2020-2025 across Gujarat,
Maharashtra, Odisha, Jharkhand, Chhattisgarh), enforces strict t < T temporal lookahead protection,
runs deterministic reference label matching, detects conflicts, and exports 5 segregated ML dataset versions.
"""

import os
import sys
import json
import csv
import hashlib
from datetime import datetime, timezone
from typing import List, Dict, Any, Tuple
import pandas as pd

# Add backend directory to path
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from app.services.firms import parse_firms_csv_row, generate_deterministic_event_id
from app.ml.features import (
    build_feature_vector,
    calculate_leak_free_persistence,
    calculate_leak_free_baseline_deviation,
    calculate_facility_proximity_features
)
from app.ml.feature_schema import FEATURE_REGISTRY, TARGET_CLASSES, validate_feature_dict
from app.ml.label_matching import match_and_reconcile_labels
from app.ml.dataset import (
    MLRecord,
    filter_evaluation_ready_records,
    filter_weak_labeled_records,
    filter_conflicted_records
)


def load_json_file(filepath: str) -> List[Dict[str, Any]]:
    if not os.path.exists(filepath):
        print(f"[WARN] Reference file not found: {filepath}")
        return []
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)


def run_pipeline() -> Tuple[List[MLRecord], Dict[str, Any]]:
    print("=" * 85)
    print("AGNISENSE AI — HISTORICAL INGESTION & INDEPENDENT LABEL CONSTRUCTION (2020-2025)")
    print("=" * 85)

    # 1. Paths
    raw_dir = os.path.join(backend_dir, "data", "training", "raw")
    india_csv = os.path.join(raw_dir, "firms_india_historical.csv")
    gujarat_csv = os.path.join(raw_dir, "firms_gujarat_historical.csv")
    raw_csv_path = india_csv if os.path.exists(india_csv) else gujarat_csv

    labels_dir = os.path.join(backend_dir, "data", "training", "labels")
    processed_dir = os.path.join(backend_dir, "data", "training", "processed")
    training_fac_path = os.path.join(labels_dir, "training_facilities.json")
    demo_fac_path = os.path.join(backend_dir, "data", "demo", "demo_facilities.json")
    facilities_path = training_fac_path if os.path.exists(training_fac_path) else demo_fac_path
    os.makedirs(processed_dir, exist_ok=True)

    # Calculate raw file hash
    with open(raw_csv_path, "rb") as f:
        raw_file_sha256 = hashlib.sha256(f.read()).hexdigest()
    raw_file_name = os.path.basename(raw_csv_path)

    # 2. Load Reference Catalogs
    vnf_flares = load_json_file(os.path.join(labels_dir, "vnf_gas_flares.json"))
    industrial_incidents = load_json_file(os.path.join(labels_dir, "industrial_incidents.json"))
    mining_footprints = load_json_file(os.path.join(labels_dir, "mining_footprints.json"))
    wildfire_perimeters = load_json_file(os.path.join(labels_dir, "wildfire_perimeters.json"))
    facilities = load_json_file(facilities_path)

    print(f"Loaded Reference Catalogs:")
    print(f"  - VNF Gas Flares: {len(vnf_flares)} clusters across Gujarat & Maharashtra")
    print(f"  - Industrial Incidents: {len(industrial_incidents)} verified incidents (2020-2025)")
    print(f"  - Mining Footprints: {len(mining_footprints)} open-cast mines (Gujarat, Odisha, Jharkhand, Chhattisgarh)")
    print(f"  - Wildfire Perimeters: {len(wildfire_perimeters)} burned area perimeters (Similipal, Satpura, Shoolpaneshwar)")
    print(f"  - Registered Facilities: {len(facilities)} regional infrastructure assets")

    # 3. Read and Parse Raw FIRMS Observations
    print(f"\nParsing raw historical FIRMS observations from: {raw_file_name}")
    raw_rows: List[Dict[str, Any]] = []
    with open(raw_csv_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for idx, row in enumerate(reader):
            satellite = row.get("satellite", "VIIRS")
            source_name = f"VIIRS_{satellite}_ARCHIVE"
            parsed = parse_firms_csv_row(row, source_name=source_name)
            if parsed:
                lat = parsed["latitude"]
                lon = parsed["longitude"]

                # Assign land cover context based on geographical ground truth
                if lat > 21.8 and lon > 73.0 and lon < 73.4:
                    parsed["land_cover_code"] = 40  # Cropland (rural Gujarat agricultural belt)
                elif (21.65 < lat < 21.72 and 73.45 < lon < 73.55) or (21.80 < lat < 21.90 and 86.30 < lon < 86.40) or (22.40 < lat < 22.50 and 78.20 < lon < 78.30):
                    parsed["land_cover_code"] = 10  # Tree cover / Reserve Forest
                elif parsed.get("bright_t31") is None:
                    if "bright_ti5" in row and row["bright_ti5"]:
                        parsed["bright_t31"] = float(row["bright_ti5"])

                parsed["raw_file_name"] = raw_file_name
                parsed["raw_file_sha256"] = raw_file_sha256
                parsed["raw_row_idx"] = idx
                raw_rows.append(parsed)

    print(f"Parsed {len(raw_rows)} valid thermal observations.")

    # 4. Feature Engineering with Strict Temporal Lookahead Protection (t < T)
    print("\nComputing features with strict temporal lookahead protection (t < T)...")
    records: List[MLRecord] = []
    
    # Sort events chronologically to allow causal leak-free feature calculation
    sorted_raw = sorted(raw_rows, key=lambda x: x["acq_datetime"])

    for i, event in enumerate(sorted_raw):
        event_dt = event["acq_datetime"]
        lat = float(event["latitude"])
        lon = float(event["longitude"])
        frp = float(event["frp"])

        # Prior history strictly before event_dt (t < T)
        prior_events = [e for e in sorted_raw if e["acq_datetime"] < event_dt]

        # Leak-free persistence (7-day, 30-day, night ratio within 1km radius strictly t < T)
        leak_free_persistence = calculate_leak_free_persistence(
            event_lat=lat,
            event_lon=lon,
            event_dt=event_dt,
            historical_events=prior_events,
            spatial_radius_km=1.0
        )

        # Proximity
        prox = calculate_facility_proximity_features(lat, lon, facilities)
        fac_id = prox["nearest_facility_id"]

        # Leak-free baseline deviation (prior facility detections strictly t < T)
        leak_free_dev = calculate_leak_free_baseline_deviation(
            event_frp=frp,
            event_dt=event_dt,
            facility_id=fac_id,
            facility_detections_history=prior_events
        )

        # Build feature dictionary
        event_copy = dict(event)
        event_copy["persistence_7d"] = leak_free_persistence["persistence_7d"]
        event_copy["persistence_30d"] = leak_free_persistence["persistence_30d"]
        event_copy["night_ratio"] = leak_free_persistence["night_ratio"]
        event_copy["baseline_deviation"] = leak_free_dev
        event_copy["facility_distance_km"] = prox["facility_distance_km"]
        event_copy["is_within_facility"] = prox["is_within_facility"]

        features = build_feature_vector(event_copy, facilities)

        # Match against independent reference sources
        match_result = match_and_reconcile_labels(
            event=event,
            vnf_clusters=vnf_flares,
            incidents=industrial_incidents,
            mines=mining_footprints,
            wildfires=wildfire_perimeters,
            allow_weak_agricultural=True
        )

        event_id = event["source_event_id"]
        if fac_id and prox["is_within_facility"]:
            split_group = f"facility_{fac_id}"
        else:
            lat_cell = round(lat * 10) / 10.0
            lon_cell = round(lon * 10) / 10.0
            split_group = f"grid_{lat_cell}_{lon_cell}"

        record = MLRecord(
            event_id=event_id,
            source=event["source"],
            source_event_id=event["source_event_id"],
            features=features,
            label=match_result["label"],
            label_source=match_result["label_source"],
            label_type=match_result["label_type"],
            label_confidence=match_result["label_confidence"],
            split_group=split_group,
            acq_datetime=event["acq_datetime"],
            match_distance_km=match_result["match_distance_km"],
            match_time_delta_hours=match_result["match_time_delta_hours"],
            reference_id=match_result["reference_id"],
            reference_version=match_result["reference_version"],
            label_conflict=match_result["label_conflict"],
            conflicting_references=match_result["conflicting_references"],
            raw_file_name=event["raw_file_name"],
            raw_file_sha256=event["raw_file_sha256"],
            raw_row_idx=event["raw_row_idx"]
        )
        records.append(record)

    # 5. Export 5 Segregated CSV Datasets
    print("\nExporting segregated CSV datasets...")

    def records_to_dataframe(rec_list: List[MLRecord]) -> pd.DataFrame:
        rows = []
        for r in rec_list:
            row_dict = {
                "event_id": r.event_id,
                "source": r.source,
                "source_event_id": r.source_event_id,
                "acq_datetime": r.acq_datetime.isoformat() if r.acq_datetime else None,
                "label": r.label,
                "label_source": r.label_source,
                "label_type": r.label_type,
                "label_confidence": r.label_confidence,
                "label_conflict": r.label_conflict,
                "split_group": r.split_group,
                "match_distance_km": r.match_distance_km,
                "match_time_delta_hours": r.match_time_delta_hours,
                "reference_id": r.reference_id,
                "reference_version": r.reference_version,
                "raw_file_name": r.raw_file_name,
                "raw_file_sha256": r.raw_file_sha256,
                "raw_row_idx": r.raw_row_idx
            }
            # Add features
            for f_name in FEATURE_REGISTRY.keys():
                row_dict[f_name] = r.features.get(f_name)
            rows.append(row_dict)
        return pd.DataFrame(rows)

    df_all = records_to_dataframe(records)
    df_all.to_csv(os.path.join(processed_dir, "dataset_all.csv"), index=False)

    ref_records = [r for r in records if r.label_type == "REFERENCE_LABEL"]
    df_ref = records_to_dataframe(ref_records)
    df_ref.to_csv(os.path.join(processed_dir, "dataset_reference_labels.csv"), index=False)

    eval_records = filter_evaluation_ready_records(records)
    df_eval = records_to_dataframe(eval_records)
    df_eval.to_csv(os.path.join(processed_dir, "dataset_evaluation_ready.csv"), index=False)

    weak_records = filter_weak_labeled_records(records)
    df_weak = records_to_dataframe(weak_records)
    df_weak.to_csv(os.path.join(processed_dir, "dataset_weak_labels.csv"), index=False)

    conflict_records = filter_conflicted_records(records)
    df_conflict = records_to_dataframe(conflict_records)
    df_conflict.to_csv(os.path.join(processed_dir, "dataset_conflicted.csv"), index=False)

    print(f"Exported:")
    print(f"  - dataset_all.csv: {len(df_all)} records")
    print(f"  - dataset_reference_labels.csv: {len(df_ref)} records")
    print(f"  - dataset_evaluation_ready.csv: {len(df_eval)} records")
    print(f"  - dataset_weak_labels.csv: {len(df_weak)} records")
    print(f"  - dataset_conflicted.csv: {len(df_conflict)} records")

    return records, {
        "total": len(df_all),
        "reference": len(df_ref),
        "evaluation_ready": len(df_eval),
        "weak": len(df_weak),
        "conflicted": len(df_conflict)
    }


if __name__ == "__main__":
    run_pipeline()

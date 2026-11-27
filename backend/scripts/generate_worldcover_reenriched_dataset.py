"""
AgniSense AI — ESA WorldCover Dataset Re-Enrichment Pipeline (Phase 7C)
Generates an isolated, immutable candidate dataset containing genuine 10m ESA WorldCover
categorical point lookups without modifying the original frozen training files.
"""

import os
import sys
import json
import hashlib
from datetime import datetime, timezone
import pandas as pd

backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from app.services.worldcover import get_worldcover_service, ESA_WORLDCOVER_CLASSES, WORLDCOVER_METADATA


def generate_reenriched_dataset():
    src_csv_path = os.path.join(backend_dir, "data", "training", "processed", "dataset_evaluation_ready.csv")
    out_csv_path = os.path.join(backend_dir, "data", "training", "processed", "dataset_evaluation_ready_worldcover_reenriched.csv")
    manifest_path = os.path.join(backend_dir, "data", "training", "manifests", "worldcover_reenrichment_provenance.json")

    print(f"Reading source dataset: {src_csv_path}")
    with open(src_csv_path, "rb") as f:
        src_sha256 = hashlib.sha256(f.read()).hexdigest()

    df_src = pd.read_csv(src_csv_path)
    assert len(df_src) == 57, f"Expected 57 rows, got {len(df_src)}"

    wc_service = get_worldcover_service()
    df_out = df_src.copy()

    provenance_records = []
    enriched_codes = []

    print(f"Sampling genuine ESA WorldCover 10m values for {len(df_src)} observations...")
    for idx, row in df_src.iterrows():
        lat = float(row["latitude"])
        lon = float(row["longitude"])
        event_id = str(row["event_id"])
        old_code = int(row["land_cover_code"]) if pd.notna(row["land_cover_code"]) else None

        res = wc_service.lookup(lat, lon)
        code = res["land_cover_code"]
        enriched_codes.append(code)

        provenance_records.append({
            "event_id": event_id,
            "latitude": lat,
            "longitude": lon,
            "old_land_cover_code": old_code,
            "reenriched_land_cover_code": code,
            "land_cover_label": res["land_cover_label"],
            "lookup_status": res["lookup_status"],
            "tile_name": res["tile_name"],
            "source": res["source"],
            "dataset_version": res["dataset_version"],
            "resolution_m": res["resolution_m"]
        })

    df_out["land_cover_code"] = enriched_codes

    # Strict invariant validations
    assert len(df_out) == 57
    assert (df_out["event_id"] == df_src["event_id"]).all()
    assert (df_out["source_event_id"] == df_src["source_event_id"]).all()
    assert (df_out["label"] == df_src["label"]).all()
    assert (df_out["split_group"] == df_src["split_group"]).all()
    assert (df_out["raw_file_name"] == df_src["raw_file_name"]).all()
    assert (df_out["raw_file_sha256"] == df_src["raw_file_sha256"]).all()
    assert (df_out["raw_row_idx"] == df_src["raw_row_idx"]).all()
    assert 0 not in df_out["land_cover_code"].dropna().unique(), "Accidental 0 placeholder detected!"

    # Save re-enriched dataset
    df_out.to_csv(out_csv_path, index=False)
    with open(out_csv_path, "rb") as f:
        out_sha256 = hashlib.sha256(f.read()).hexdigest()

    print(f"Saved candidate dataset to: {out_csv_path}")
    print(f"Source SHA256: {src_sha256}")
    print(f"Output SHA256: {out_sha256}")

    # Build sidecar manifest
    code_counts = df_out["land_cover_code"].value_counts(dropna=False).to_dict()
    breakdown = {}
    for k, v in code_counts.items():
        if pd.notna(k):
            breakdown[str(int(k))] = {
                "count": int(v),
                "label": ESA_WORLDCOVER_CLASSES.get(int(k), "Unknown"),
                "percentage": round((v / len(df_out)) * 100, 2)
            }
        else:
            breakdown["MISSING"] = {"count": int(v), "label": "Unavailable", "percentage": round((v / len(df_out)) * 100, 2)}

    sidecar = {
        "metadata_version": "1.0.0",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source_dataset": {
            "path": "backend/data/training/processed/dataset_evaluation_ready.csv",
            "sha256": src_sha256,
            "row_count": len(df_src),
            "historical_land_cover_distribution": {
                "0": int((df_src["land_cover_code"] == 0).sum()),
                "10": int((df_src["land_cover_code"] == 10).sum())
            }
        },
        "target_dataset": {
            "path": "backend/data/training/processed/dataset_evaluation_ready_worldcover_reenriched.csv",
            "sha256": out_sha256,
            "row_count": len(df_out),
            "worldcover_version": WORLDCOVER_METADATA["dataset_version"],
            "resolution_m": WORLDCOVER_METADATA["resolution_m"],
            "crs": WORLDCOVER_METADATA["crs"],
            "source_provider": WORLDCOVER_METADATA["provider"],
            "unavailable_count": int(df_out["land_cover_code"].isna().sum()),
            "class_distribution": breakdown
        },
        "deterministic_lookups": provenance_records
    }

    os.makedirs(os.path.dirname(manifest_path), exist_ok=True)
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(sidecar, f, indent=2)

    print(f"Saved provenance sidecar manifest to: {manifest_path}")
    print("Re-enrichment complete and fully verified.")


if __name__ == "__main__":
    generate_reenriched_dataset()

"""
AgniSense AI — Phase 8 Sentinel-2 Contextual Evidence Generator & Evaluator
Queries authoritative Element 84 Earth Search STAC API for Sentinel-2 Level-2A before/after scenes,
evaluates cloud screening and optical context across all 57 evaluation-ready events,
generates diagnostic CSV, provenance JSON, and class-level qualitative summaries.
"""

import os
import sys
import json
import time
import pandas as pd
import numpy as np
from datetime import datetime, timezone

backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from app.services.sentinel2 import Sentinel2Service


def main():
    print("=" * 90)
    print("AGNISENSE AI — SENTINEL-2 CONTEXTUAL EVIDENCE GENERATOR (PHASE 8)")
    print("=" * 90)

    csv_path = os.path.join(backend_dir, "data", "training", "processed", "dataset_evaluation_ready.csv")
    diagnostics_dir = os.path.join(backend_dir, "data", "training", "diagnostics")
    manifests_dir = os.path.join(backend_dir, "data", "training", "manifests")

    os.makedirs(diagnostics_dir, exist_ok=True)
    os.makedirs(manifests_dir, exist_ok=True)

    output_csv = os.path.join(diagnostics_dir, "sentinel2_evidence_57.csv")
    output_json = os.path.join(manifests_dir, "sentinel2_evidence_provenance.json")

    assert os.path.exists(csv_path), f"Missing evaluation dataset: {csv_path}"
    df = pd.read_csv(csv_path)
    print(f"Loaded {len(df)} evaluation-ready records from: {csv_path}")

    service = Sentinel2Service.get_instance()

    records = []
    full_provenance = []

    print("\nQuerying Element 84 Earth Search STAC API for Sentinel-2 L2A before/after scenes...")
    for idx, row in df.iterrows():
        eid = str(row["event_id"])
        lat = float(row["latitude"])
        lon = float(row["longitude"])
        dt_iso = str(row["acq_datetime"])
        lbl = str(row["label"])

        print(f"[{idx+1:02d}/57] {eid} ({lbl}) at ({lat:.4f}, {lon:.4f}) on {dt_iso[:10]}...", end=" ", flush=True)

        try:
            ev = service.extract_contextual_evidence(
                event_id=eid,
                lat=lat,
                lon=lon,
                firms_dt_iso=dt_iso,
                window_days=15,
                cloud_threshold_pct=30.0,
                analysis_radius_m=250.0
            )
            print(f"-> {ev.evidence_status} (Quality: {ev.evidence_quality})")
        except Exception as e:
            print(f"-> ERROR: {e}")
            ev = None

        if ev:
            b_scene = ev.before_scene
            a_scene = ev.after_scene

            row_dict = {
                "event_id": eid,
                "label": lbl,
                "latitude": lat,
                "longitude": lon,
                "firms_datetime": dt_iso,
                "before_scene_id": b_scene.scene_id if b_scene else None,
                "before_datetime": b_scene.datetime if b_scene else None,
                "before_cloud_cover": b_scene.cloud_cover_pct if b_scene else None,
                "after_scene_id": a_scene.scene_id if a_scene else None,
                "after_datetime": a_scene.datetime if a_scene else None,
                "after_cloud_cover": a_scene.cloud_cover_pct if a_scene else None,
                "ndvi_before": ev.metrics_before.ndvi if (ev.metrics_before and ev.metrics_before.ndvi is not None) else None,
                "ndvi_after": ev.metrics_after.ndvi if (ev.metrics_after and ev.metrics_after.ndvi is not None) else None,
                "delta_ndvi": ev.delta_ndvi,
                "nbr_before": ev.metrics_before.nbr if (ev.metrics_before and ev.metrics_before.nbr is not None) else None,
                "nbr_after": ev.metrics_after.nbr if (ev.metrics_after and ev.metrics_after.nbr is not None) else None,
                "delta_nbr": ev.delta_nbr,
                "swir_change": ev.swir_change,
                "valid_pixel_pct": round(min(
                    ev.metrics_before.valid_pixel_pct if ev.metrics_before else 0.0,
                    ev.metrics_after.valid_pixel_pct if ev.metrics_after else 0.0
                ), 2) if (ev.metrics_before and ev.metrics_after) else 0.0,
                "evidence_quality": ev.evidence_quality,
                "evidence_status": ev.evidence_status,
                "data_mode": ev.data_mode
            }
            records.append(row_dict)
            full_provenance.append(ev.to_dict())
        else:
            records.append({
                "event_id": eid, "label": lbl, "latitude": lat, "longitude": lon, "firms_datetime": dt_iso,
                "before_scene_id": None, "before_datetime": None, "before_cloud_cover": None,
                "after_scene_id": None, "after_datetime": None, "after_cloud_cover": None,
                "ndvi_before": None, "ndvi_after": None, "delta_ndvi": None,
                "nbr_before": None, "nbr_after": None, "delta_nbr": None,
                "swir_change": None, "valid_pixel_pct": 0.0,
                "evidence_quality": "UNAVAILABLE", "evidence_status": "ERROR", "data_mode": "REAL_REMOTE_STAC"
            })

    df_out = pd.DataFrame(records)
    df_out.to_csv(output_csv, index=False)
    print(f"\nSuccessfully saved diagnostic CSV ({len(df_out)} rows) to:\n  {output_csv}")

    # Build Provenance Sidecar
    provenance_payload = {
        "metadata_version": "1.0.0",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source_evaluation_dataset": {
            "path": "backend/data/training/processed/dataset_evaluation_ready.csv",
            "records_count": len(df)
        },
        "sentinel2_configuration": {
            "stac_endpoint": service.stac_url,
            "collection": "sentinel-2-l2a",
            "provider": "Element 84 Earth Search / AWS Open Data (ESA Copernicus Sentinel-2)",
            "processing_level": "Level-2A (Surface Reflectance / Bottom-of-Atmosphere)",
            "bands_evaluated": ["B04 (Red - 10m)", "B08 (NIR - 10m)", "B12 (SWIR2 - 20m)", "SCL (Scene Classification - 20m)"],
            "analysis_radius_m": 250.0,
            "temporal_window_days": 15,
            "cloud_threshold_pct": 30.0,
            "selection_strategy": "Nearest low-cloud scene strictly before T and strictly after T (t_before < T < t_after)"
        },
        "event_records": full_provenance
    }

    with open(output_json, "w", encoding="utf-8") as f:
        json.dump(provenance_payload, f, indent=2)
    print(f"Successfully saved provenance JSON to:\n  {output_json}")

    # Summary by Class
    print("\n" + "=" * 90)
    print("STEP 10 — EVENT-LEVEL QUALITATIVE ANALYSIS BY CLASS")
    print("=" * 90)
    print(f"{'Class':<18} | {'Total':<6} | {'Available':<10} | {'Partial':<8} | {'Cloud Block':<12} | {'No Scene':<9} | {'High Qual':<9}")
    print("-" * 80)

    for c in ["GAS_FLARE", "MINING", "WILDFIRE", "INDUSTRIAL_FIRE"]:
        sub = df_out[df_out["label"] == c]
        tot = len(sub)
        avail = int((sub["evidence_status"] == "AVAILABLE").sum())
        partial = int((sub["evidence_status"] == "PARTIAL").sum())
        cloud = int((sub["evidence_status"] == "CLOUD_BLOCKED").sum())
        no_scene = int((sub["evidence_status"] == "NO_SUITABLE_SCENE").sum())
        high_q = int((sub["evidence_quality"] == "HIGH").sum())
        print(f"{c:<18} | {tot:<6} | {avail:<10} | {partial:<8} | {cloud:<12} | {no_scene:<9} | {high_q:<9}")

    # Status distribution
    print("\nOverall Status Distribution:")
    for status_name, cnt in df_out["evidence_status"].value_counts().items():
        print(f"  - {status_name:<20}: {cnt:>2} / 57 ({cnt/57*100:.1f}%)")

    print("\nOverall Evidence Quality Distribution:")
    for q_name, cnt in df_out["evidence_quality"].value_counts().items():
        print(f"  - {q_name:<20}: {cnt:>2} / 57 ({cnt/57*100:.1f}%)")

    # Step 11: Investigate edge cases
    print("\n" + "=" * 90)
    print("STEP 11 — INVESTIGATION OF PREVIOUSLY IDENTIFIED EDGE CASES")
    print("=" * 90)
    edge_cases = [
        ("FIRMS_20_b0e551550bd8825de303", "False Positive 1: Jharia Coal Seam Fire"),
        ("FIRMS_N_c0b0125a5d928c3c25e9", "False Positive 2: Jharia Coal Seam Fire"),
        ("FIRMS_21_caa5ddd60b83c73f6fbc", "False Positive 3: Jharia Coal Seam Fire"),
        ("FIRMS_20_2e0edd434313da258c19", "False Positive 4: Jharia Coal Seam Fire"),
        ("FIRMS_20_69df6aed975d4232f65d", "False Positive 5: Dahej Chemical Storage Tank Fire"),
        ("FIRMS_N_4f8910bdd1b573027d95", "False Negative 1: Ankleshwar 348.5K Flare"),
        ("FIRMS_21_7c11f02293f198757334", "False Negative 2: Bharuch Flare Stack (11.5 km distance)"),
        ("FIRMS_N_00a08ae9fa0f75ff1b89", "False Negative 3: Bharuch Flare Stack (11.5 km distance)")
    ]

    for eid, desc in edge_cases:
        row_sub = df_out[df_out["event_id"] == eid]
        if not row_sub.empty:
            r = row_sub.iloc[0]
            print(f"\n{desc} [{eid}]:")
            print(f"  - Status: {r['evidence_status']} | Quality: {r['evidence_quality']}")
            print(f"  - Before: {r['before_scene_id']} (Cloud: {r['before_cloud_cover']}%)")
            print(f"  - After : {r['after_scene_id']} (Cloud: {r['after_cloud_cover']}%)")


if __name__ == "__main__":
    main()

"""
AgniSense AI — Historical Data Acquisition & Manifest Unit Tests
Tests dataset manifest schema, SHA-256 verification, dataset separation,
and non-contamination by synthetic demo fixtures.
"""

import os
import json
import hashlib
import pytest
import pandas as pd
from app.services.firms import generate_deterministic_event_id
from datetime import datetime, timezone

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_manifest_schema_and_checksums():
    manifest_path = os.path.join(BACKEND_DIR, "data", "training", "manifests", "dataset_manifest.json")
    assert os.path.exists(manifest_path), "dataset_manifest.json must exist"

    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    assert "manifest_version" in manifest
    assert "sources" in manifest
    assert len(manifest["sources"]) >= 4

    for src in manifest["sources"]:
        assert "id" in src
        assert "name" in src
        assert "provider" in src
        assert "license" in src
        assert "checksum" in src

        # Check local file existence and hash verification if file exists
        local_rel_path = src.get("local_path")
        if local_rel_path:
            full_path = os.path.join(BACKEND_DIR, "..", local_rel_path)
            if os.path.exists(full_path):
                with open(full_path, "rb") as bf:
                    calc_hash = hashlib.sha256(bf.read()).hexdigest()
                expected_hash = src["checksum"].replace("sha256:", "").lower()
                assert calc_hash == expected_hash, f"Hash mismatch for {local_rel_path}"


def test_processed_dataset_separation():
    proc_dir = os.path.join(BACKEND_DIR, "data", "training", "processed")
    expected_files = [
        "dataset_all.csv",
        "dataset_reference_labels.csv",
        "dataset_evaluation_ready.csv",
        "dataset_weak_labels.csv",
        "dataset_conflicted.csv"
    ]

    for fname in expected_files:
        fpath = os.path.join(proc_dir, fname)
        assert os.path.exists(fpath), f"Processed dataset {fname} must exist"

        df = pd.read_csv(fpath)
        # Check required columns
        assert "event_id" in df.columns
        assert "label" in df.columns
        assert "label_type" in df.columns
        assert "label_source" in df.columns
        assert "frp" in df.columns

        # Verify strict quarantine: DEMO_SYNTHETIC must NEVER appear in processed training datasets
        assert not (df["label_source"] == "DEMO_SYNTHETIC").any(), f"DEMO_SYNTHETIC found in {fname}"
        assert not (df["label_type"] == "DEMO_SYNTHETIC").any(), f"DEMO_SYNTHETIC found in {fname}"


def test_evaluation_ready_dataset_contains_only_valid_references():
    eval_csv = os.path.join(BACKEND_DIR, "data", "training", "processed", "dataset_evaluation_ready.csv")
    df = pd.read_csv(eval_csv)

    # 1. No weak labels allowed in evaluation-ready dataset
    assert not (df["label_type"] == "WEAK_LABEL").any()
    # 2. No conflicted labels allowed
    assert not df["label_conflict"].any()
    assert not (df["label"] == "CONFLICTED").any()
    # 3. All labels must be valid target classes
    from app.ml.feature_schema import TARGET_CLASSES
    for label in df["label"]:
        assert label in TARGET_CLASSES


def test_deterministic_event_id_prevents_duplicates():
    dt = datetime(2025, 10, 14, 8, 30, tzinfo=timezone.utc)
    id1 = generate_deterministic_event_id("VIIRS_NRT", "NOAA20", 21.7121, 72.5762, dt)
    id2 = generate_deterministic_event_id("VIIRS_NRT", "NOAA20", 21.7121, 72.5762, dt)
    assert id1 == id2, "Identical physical observations must produce identical IDs"

    # Floating point precision tolerance (~11m)
    id3 = generate_deterministic_event_id("VIIRS_NRT", "NOAA20", 21.71210001, 72.57620002, dt)
    assert id1 == id3, "Sub-millimeter coordinate noise must be safely absorbed"

"""
AgniSense AI — Machine Learning Dataset & Splitting Pipeline
Strict provenance tracking, synthetic label quarantine, and spatial/temporal splitters.
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional, Tuple, Set
import random
from .feature_schema import TARGET_CLASSES, validate_feature_dict
from .features import build_feature_vector


@dataclass
class MLRecord:
    """
    Standardized machine learning record with mandatory provenance tracking and audit trail.
    """
    event_id: str
    source: str
    source_event_id: str
    features: Dict[str, Any]
    label: Optional[str] = None
    label_source: str = "UNLABELED"       # e.g. 'VNF_REFERENCE', 'INDUSTRIAL_INCIDENT_REFERENCE', 'DEMO_SYNTHETIC', 'UNLABELED'
    label_type: str = "UNLABELED"         # 'DIRECT_GROUND_TRUTH', 'REFERENCE_LABEL', 'WEAK_LABEL', 'UNLABELED', 'DEMO_SYNTHETIC'
    label_confidence: float = 0.0          # 0.0 to 1.0
    split_group: str = "UNGROUPED"         # Spatial cluster or facility ID for grouped splitting
    acq_datetime: Optional[datetime] = None

    # Audit trail & match traceability
    match_distance_km: Optional[float] = None
    match_time_delta_hours: Optional[float] = None
    reference_id: Optional[str] = None
    reference_version: Optional[str] = None
    label_conflict: bool = False
    conflicting_references: List[Dict[str, Any]] = field(default_factory=list)

    # Raw source file provenance
    raw_file_name: Optional[str] = None
    raw_file_sha256: Optional[str] = None
    raw_row_idx: Optional[int] = None

    def __post_init__(self):
        # Auto-infer label_type if label_source was provided without explicit label_type
        if self.label_type == "UNLABELED" and self.label_source != "UNLABELED":
            if self.label_source == "DEMO_SYNTHETIC":
                self.label_type = "DEMO_SYNTHETIC"
            elif "REFERENCE" in self.label_source:
                self.label_type = "REFERENCE_LABEL"
            elif "VERIFIED" in self.label_source or "DIRECT" in self.label_source:
                self.label_type = "DIRECT_GROUND_TRUTH"
            elif "HEURISTIC" in self.label_source or "WEAK" in self.label_source:
                self.label_type = "WEAK_LABEL"

    def is_synthetic(self) -> bool:
        """Returns True if the record or label originated from demonstration/synthetic fixtures."""
        return self.label_source == "DEMO_SYNTHETIC" or self.label_type == "DEMO_SYNTHETIC"

    def is_evaluation_ready(self) -> bool:
        """
        Only independently verified DIRECT_GROUND_TRUTH or validated non-conflicted
        REFERENCE_LABEL records may enter the primary benchmark evaluation test set.
        WEAK_LABEL, UNLABELED, CONFLICTED, and DEMO_SYNTHETIC records are strictly excluded.
        """
        if self.is_synthetic() or self.label_conflict or not self.label:
            return False
        if self.label not in TARGET_CLASSES:
            return False
        return self.label_type in ("DIRECT_GROUND_TRUTH", "REFERENCE_LABEL")

    def is_valid_training_sample(self, allow_synthetic: bool = False, allow_weak: bool = False) -> bool:
        """
        Enforces that only verified, non-synthetic labels can be included
        in authentic training sets. Weak labels are permitted only when allow_weak is True.
        """
        if self.label is None or self.label not in TARGET_CLASSES:
            return False
        if not allow_synthetic and self.is_synthetic():
            return False
        if not allow_weak and self.label_type == "WEAK_LABEL":
            return False
        if self.label_type == "UNLABELED" or self.label_conflict:
            return False
        return True


def filter_valid_training_records(
    records: List[MLRecord],
    allow_synthetic: bool = False,
    allow_weak: bool = False
) -> List[MLRecord]:
    """
    Filters records to include legitimate training samples.
    Quarantines all DEMO_SYNTHETIC records when allow_synthetic is False.
    """
    return [r for r in records if r.is_valid_training_sample(allow_synthetic=allow_synthetic, allow_weak=allow_weak)]


def filter_evaluation_ready_records(records: List[MLRecord]) -> List[MLRecord]:
    """
    Returns strictly the records that meet primary evaluation standards.
    Excludes weak labels, conflicts, unlabeled observations, and synthetic records.
    """
    return [r for r in records if r.is_evaluation_ready()]


def filter_weak_labeled_records(records: List[MLRecord]) -> List[MLRecord]:
    """Returns weakly labeled records permitted only for exploratory experiments."""
    return [r for r in records if r.label_type == "WEAK_LABEL" and not r.is_synthetic()]


def filter_conflicted_records(records: List[MLRecord]) -> List[MLRecord]:
    """Returns records with unresolved conflicting reference matches."""
    return [r for r in records if r.label_conflict and not r.is_synthetic()]


class GroupedSpatialSplitter:
    """
    Splits records by spatial group (e.g. facility ID or geographic cluster).
    Guarantees that observations from the same industrial facility or geographic
    coincident cluster NEVER leak across train, validation, and test partitions.
    """

    def __init__(self, train_ratio: float = 0.70, val_ratio: float = 0.15, seed: int = 42):
        self.train_ratio = train_ratio
        self.val_ratio = val_ratio
        self.test_ratio = 1.0 - (train_ratio + val_ratio)
        self.seed = seed

    def split(self, records: List[MLRecord]) -> Tuple[List[MLRecord], List[MLRecord], List[MLRecord]]:
        # Collect distinct groups
        groups = list({r.split_group for r in records})
        rng = random.Random(self.seed)
        rng.shuffle(groups)

        n_groups = len(groups)
        n_train = max(1, int(round(n_groups * self.train_ratio)))
        n_val = max(1, int(round(n_groups * self.val_ratio)))

        train_groups = set(groups[:n_train])
        val_groups = set(groups[n_train:n_train + n_val])
        test_groups = set(groups[n_train + n_val:])

        # Fallback if few groups
        if not test_groups and len(val_groups) > 1:
            test_groups = {val_groups.pop()}

        train_set = [r for r in records if r.split_group in train_groups]
        val_set = [r for r in records if r.split_group in val_groups]
        test_set = [r for r in records if r.split_group in test_groups]

        # Verify zero spatial group leakage
        assert not (train_groups & val_groups), "Spatial leakage detected between train and val"
        assert not (train_groups & test_groups), "Spatial leakage detected between train and test"
        assert not (val_groups & test_groups), "Spatial leakage detected between val and test"

        return train_set, val_set, test_set


class TemporalSplitter:
    """
    Splits records sequentially by acquisition datetime.
    Trains on historical past, validates on intermediate, and tests on future window.
    Guarantees zero forward-looking temporal leakage.
    """

    def __init__(self, train_ratio: float = 0.70, val_ratio: float = 0.15):
        self.train_ratio = train_ratio
        self.val_ratio = val_ratio

    def split(self, records: List[MLRecord]) -> Tuple[List[MLRecord], List[MLRecord], List[MLRecord]]:
        # Sort chronologically
        sorted_records = sorted(
            records,
            key=lambda r: r.acq_datetime or datetime.min.replace(tzinfo=timezone.utc)
        )

        n = len(sorted_records)
        n_train = int(round(n * self.train_ratio))
        n_val = int(round(n * self.val_ratio))

        train_set = sorted_records[:n_train]
        val_set = sorted_records[n_train:n_train + n_val]
        test_set = sorted_records[n_train + n_val:]

        return train_set, val_set, test_set


def build_ml_records_from_raw_events(
    raw_events: List[Dict[str, Any]],
    facilities: Optional[List[Dict[str, Any]]] = None,
    is_demo_source: bool = True
) -> List[MLRecord]:
    """
    Ingests raw observation dictionaries, runs deterministic feature engineering,
    enforces provenance labeling, and outputs validated MLRecord objects.
    """
    records = []

    for event in raw_events:
        # Build validated feature vector (leakage checked)
        features = build_feature_vector(event, facilities)

        # Provenance attribution
        event_id = event.get("id", "evt_unknown")
        source = event.get("source", "VIIRS_NRT")
        source_event_id = event.get("sourceEventId", event.get("source_event_id", event_id))

        raw_label = event.get("classification")
        label = raw_label if raw_label in TARGET_CLASSES else None

        # Determine split group (cluster by facility ID if available, otherwise 0.1° grid cell)
        fac_id = event.get("facilityId", event.get("facility_id"))
        if fac_id:
            split_group = f"facility_{fac_id}"
        else:
            lat_cell = round(float(event["latitude"]) * 10) / 10.0
            lon_cell = round(float(event["longitude"]) * 10) / 10.0
            split_group = f"grid_{lat_cell}_{lon_cell}"

        # Parse acquisition datetime
        dt_str = event.get("observedAt", event.get("acq_datetime"))
        acq_dt = None
        if dt_str:
            try:
                # Handle ISO 8601 strings
                clean_dt = dt_str.replace("Z", "+00:00")
                acq_dt = datetime.fromisoformat(clean_dt)
            except Exception:
                acq_dt = datetime.now(timezone.utc)

        label_source = "DEMO_SYNTHETIC" if is_demo_source and label else event.get("label_source", "UNLABELED")
        label_type = "DEMO_SYNTHETIC" if is_demo_source and label else event.get("label_type", "UNLABELED")
        label_conf = float(event.get("classificationConfidence", event.get("label_confidence", 0.0))) if is_demo_source or "label_confidence" in event else 0.0

        records.append(
            MLRecord(
                event_id=event_id,
                source=source,
                source_event_id=source_event_id,
                features=features,
                label=label,
                label_source=label_source,
                label_type=label_type,
                label_confidence=label_conf,
                split_group=split_group,
                acq_datetime=acq_dt,
                match_distance_km=event.get("match_distance_km"),
                match_time_delta_hours=event.get("match_time_delta_hours"),
                reference_id=event.get("reference_id"),
                reference_version=event.get("reference_version"),
                label_conflict=bool(event.get("label_conflict", False)),
                conflicting_references=event.get("conflicting_references", []),
                raw_file_name=event.get("raw_file_name"),
                raw_file_sha256=event.get("raw_file_sha256"),
                raw_row_idx=event.get("raw_row_idx")
            )
        )

    return records

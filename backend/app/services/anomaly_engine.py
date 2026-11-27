"""
AgniSense AI — Deterministic Anomaly Engine (Python Service)
Faithful Python port of the Phase 2 deterministic anomaly engine from src/lib/anomaly/anomalyEngine.ts.
Computes empirical baseline ratios, deviation multiples, and statistical z-scores.
STRICTLY SEPARATED from ML classification probabilities and TreeSHAP attributions.
"""

from typing import Dict, Any, Optional, List, Tuple
import math

EPSILON = 1e-4

ANOMALY_THRESHOLDS = {
    "NORMAL_MAX": 1.5,
    "ELEVATED_MAX": 2.0,
    "ANOMALOUS_MAX": 3.0,
}


def calculate_mean_and_std(values: List[float]) -> Tuple[float, float]:
    """
    Calculates sample mean and sample standard deviation (Bessel's correction n-1).
    Handles edge cases: empty list, single observation, identical values.
    """
    n = len(values)
    if n == 0:
        return 0.0, 0.0
    if n == 1:
        return float(values[0]), 0.0

    mean_val = sum(values) / n
    sum_sq_diff = sum((x - mean_val) ** 2 for x in values)
    sample_variance = sum_sq_diff / (n - 1)
    std_val = math.sqrt(max(0.0, sample_variance))
    return float(mean_val), float(std_val)


def calculate_facility_baseline(
    historical_counts: List[float],
    current_rate: float
) -> Dict[str, Any]:
    """
    Evaluates facility-level anomaly status by comparing current observation rate
    against historical weekly detection counts.
    Faithful Python port of calculateFacilityBaseline from anomalyEngine.ts.
    """
    valid_history = [
        float(v) for v in (historical_counts or [])
        if v is not None and not math.isnan(v) and v >= 0
    ]
    safe_current_rate = float(max(0.0, current_rate)) if (current_rate is not None and not math.isnan(current_rate)) else 0.0

    # Edge case 1: No historical data available
    if len(valid_history) == 0:
        return {
            "baseline_mean": 0.0,
            "baseline_std": 0.0,
            "current_rate": safe_current_rate,
            "deviation_multiple": 1.0 if safe_current_rate > 0 else 0.0,
            "z_score": None,
            "status": "NO_BASELINE",
            "is_anomaly": False,
            "observation_count": 0,
        }

    baseline_mean, baseline_std = calculate_mean_and_std(valid_history)

    # Deviation multiple calculation with epsilon guard
    effective_baseline = max(baseline_mean, EPSILON)
    raw_multiple = safe_current_rate / effective_baseline
    deviation_multiple = round(raw_multiple, 2)

    # Z-Score calculation (only valid when at least 2 observations exist and std > epsilon)
    z_score: Optional[float] = None
    if len(valid_history) >= 2:
        if baseline_std > EPSILON:
            z_score = round((safe_current_rate - baseline_mean) / baseline_std, 2)
        else:
            z_score = 0.0 if safe_current_rate == baseline_mean else (9.99 if safe_current_rate > baseline_mean else -9.99)

    # Determine anomaly status using conservative thresholds
    if deviation_multiple < ANOMALY_THRESHOLDS["NORMAL_MAX"]:
        status = "NORMAL"
    elif deviation_multiple < ANOMALY_THRESHOLDS["ELEVATED_MAX"]:
        status = "ELEVATED"
    elif deviation_multiple < ANOMALY_THRESHOLDS["ANOMALOUS_MAX"]:
        status = "ANOMALOUS"
    else:
        status = "CRITICAL_ANOMALY"

    is_anomaly = deviation_multiple >= ANOMALY_THRESHOLDS["ELEVATED_MAX"]

    return {
        "baseline_mean": round(baseline_mean, 2),
        "baseline_std": round(baseline_std, 2),
        "current_rate": safe_current_rate,
        "deviation_multiple": deviation_multiple,
        "z_score": z_score,
        "status": status,
        "is_anomaly": is_anomaly,
        "observation_count": len(valid_history),
    }


def calculate_event_anomaly(
    event: Dict[str, Any],
    facility: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Evaluates anomaly status for an individual thermal event given facility context.
    Faithful Python port of calculateEventAnomaly from anomalyEngine.ts.
    """
    event_id = event.get("id", "")
    facility_id = event.get("facility_id") or event.get("facilityId")
    facility_name = event.get("facility_name") or event.get("facilityName")

    # If no facility linked or mismatch
    fac_obj_id = facility.get("id") if facility else None
    if not facility_id or not facility or fac_obj_id != facility_id:
        return {
            "event_id": event_id,
            "facility_id": facility_id,
            "facility_name": facility_name,
            "facility_baseline": None,
            "status": "NO_BASELINE",
            "is_anomaly": False,
            "explanation": "No registered industrial facility baseline associated with this spatial coordinate."
        }

    # Extract historical counts
    historical_counts: List[float] = []
    current_rate: float = 0.0

    history = facility.get("history")
    if history and len(history) > 0:
        counts = [h.get("detections_count", h.get("detectionsCount", 0)) for h in history]
        if len(counts) >= 2:
            historical_counts = counts[:-1]
            current_rate = float(counts[-1])
        else:
            historical_counts = counts
            current_rate = float(counts[0])
    elif "baseline_detections_per_week" in facility or "baselineDetectionsPerWeek" in facility:
        base_rate = facility.get("baseline_detections_per_week", facility.get("baselineDetectionsPerWeek", 0))
        cur_rate = facility.get("current_detections_per_week", facility.get("currentDetectionsPerWeek", 0))
        historical_counts = [float(base_rate)]
        current_rate = float(cur_rate)

    baseline_result = calculate_facility_baseline(historical_counts, current_rate)

    status = baseline_result["status"]
    if status == "CRITICAL_ANOMALY":
        explanation = f"Severe surge: Detection rate ({baseline_result['current_rate']:.0f}/wk) is {baseline_result['deviation_multiple']}x the historical facility baseline ({baseline_result['baseline_mean']:.0f}/wk)."
    elif status == "ANOMALOUS":
        explanation = f"Substantial anomaly: Detection rate ({baseline_result['current_rate']:.0f}/wk) exceeds 2x historical facility baseline ({baseline_result['baseline_mean']:.0f}/wk)."
    elif status == "ELEVATED":
        explanation = f"Elevated activity: Detection rate ({baseline_result['current_rate']:.0f}/wk) is {baseline_result['deviation_multiple']}x baseline; within watch limits."
    elif status == "NORMAL":
        explanation = f"Normal operation: Detection rate ({baseline_result['current_rate']:.0f}/wk) aligns with historical baseline ({baseline_result['baseline_mean']:.0f}/wk)."
    else:
        explanation = "Baseline history insufficient for deviation analysis."

    return {
        "event_id": event_id,
        "facility_id": facility.get("id"),
        "facility_name": facility.get("name"),
        "facility_baseline": baseline_result,
        "status": status,
        "is_anomaly": baseline_result["is_anomaly"],
        "explanation": explanation
    }


def evaluate_event_anomaly_from_baseline(
    baseline_deviation: Optional[float] = None,
    frp: Optional[float] = None,
    facility_distance_km: Optional[float] = None,
    baseline_available: bool = True,
    baseline_status: str = "AVAILABLE"
) -> Dict[str, Any]:
    """
    Evaluates anomaly status given historical baseline deviation ratio.
    If baseline_deviation is available, assigns status according to documented domain thresholds:
      - < 1.5:  NORMAL
      - < 2.0:  ELEVATED
      - < 3.0:  ANOMALOUS
      - >= 3.0: CRITICAL_ANOMALY
    """
    if baseline_deviation is None or math.isnan(baseline_deviation):
        return {
            "status": "UNASSOCIATED",
            "is_anomaly": False,
            "baseline_deviation": None,
            "baseline_available": False,
            "baseline_status": "UNASSOCIATED",
            "method": "historical_baseline",
            "message": "Event is not co-located with a registered facility baseline."
        }

    ratio = float(baseline_deviation)

    if ratio < ANOMALY_THRESHOLDS["NORMAL_MAX"]:
        status = "NORMAL"
        is_anomaly = False
        desc = f"Observation rate is within normal facility baseline operating range ({ratio:.2f}x)."
    elif ratio < ANOMALY_THRESHOLDS["ELEVATED_MAX"]:
        status = "ELEVATED"
        is_anomaly = False
        desc = f"Observation rate is elevated above baseline ({ratio:.2f}x), but within operational tolerance."
    elif ratio < ANOMALY_THRESHOLDS["ANOMALOUS_MAX"]:
        status = "ANOMALOUS"
        is_anomaly = True
        desc = f"Significant surge detected ({ratio:.2f}x normal facility baseline)."
    else:
        status = "CRITICAL_ANOMALY"
        is_anomaly = True
        desc = f"Severe abnormal thermal surge detected ({ratio:.2f}x normal baseline)."

    if not baseline_available:
        desc += " (Note: baseline_deviation=1.0 is a compatibility fallback due to insufficient history, not a genuine historical observation.)"

    return {
        "status": status,
        "is_anomaly": is_anomaly,
        "baseline_deviation": round(ratio, 3),
        "baseline_available": baseline_available,
        "baseline_status": baseline_status,
        "method": "historical_baseline",
        "description": desc
    }


# Convenience alias for incident intelligence pipelines
calculate_historical_anomaly = evaluate_event_anomaly_from_baseline

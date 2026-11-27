"""
AgniSense AI — Deterministic Risk Engine (Python Service)
Faithful Python port of the Phase 2 deterministic risk engine from src/lib/risk/riskEngine.ts.
Computes transparent, explainable 0–100 operational risk scores using multi-factor
normalization and dynamic weight renormalization.
STRICTLY SEPARATED from ML classification probabilities and TreeSHAP attributions.
"""

from typing import Dict, Any, Optional, List
import math

RISK_WEIGHTS = {
    "thermal_intensity": 0.25,
    "baseline_deviation": 0.25,
    "facility_proximity": 0.15,
    "persistence": 0.20,
    "classification_confidence": 0.15,
}

RISK_LEVEL_BOUNDARIES = {
    "LOW_MAX": 30,
    "MODERATE_MAX": 60,
    "HIGH_MAX": 80,
}


def clamp(val: float, min_val: float, max_val: float) -> float:
    """Clamps a floating point value between min_val and max_val."""
    return max(min_val, min(val, max_val))


def normalize_frp(frp: Optional[float]) -> float:
    """
    Normalizes Fire Radiative Power (MW).
    Range: [0.0 MW, 150.0 MW] -> [0.0, 1.0]
    """
    if frp is None or math.isnan(frp) or frp <= 0:
        return 0.0
    return clamp(frp / 150.0, 0.0, 1.0)


def normalize_baseline_deviation(deviation: Optional[float]) -> Optional[float]:
    """
    Normalizes historical baseline deviation multiple.
    Range: [1.0x, 4.0x] -> [0.0, 1.0]. Returns None if unassociated/unavailable.
    """
    if deviation is None or math.isnan(deviation):
        return None
    if deviation <= 1.0:
        return 0.0
    return clamp((deviation - 1.0) / (4.0 - 1.0), 0.0, 1.0)


def normalize_facility_proximity(distance_km: Optional[float]) -> Optional[float]:
    """
    Normalizes spatial proximity to nearest industrial infrastructure.
    Range: <=0.1 km -> 1.0, >=5.0 km -> 0.0. Returns None if unassociated.
    """
    if distance_km is None or math.isnan(distance_km) or distance_km < 0:
        return None
    if distance_km <= 0.1:
        return 1.0
    if distance_km >= 5.0:
        return 0.0
    return clamp((5.0 - distance_km) / (5.0 - 0.1), 0.0, 1.0)


def normalize_persistence(days_7d: Optional[float]) -> float:
    """
    Normalizes 7-day temporal detection persistence.
    Range: [0 days, 7 days] -> [0.0, 1.0]
    """
    if days_7d is None or math.isnan(days_7d) or days_7d <= 0:
        return 0.0
    return clamp(days_7d / 7.0, 0.0, 1.0)


def normalize_confidence(confidence: Optional[float]) -> float:
    """
    Normalizes classification confidence certainty.
    Range: [0.0, 1.0] -> [0.0, 1.0]
    """
    if confidence is None or math.isnan(confidence) or confidence <= 0:
        return 0.0
    return clamp(confidence, 0.0, 1.0)


def get_risk_level_from_score(score: int) -> str:
    """Maps a numeric 0–100 score to the standard categorical RiskLevel."""
    if score <= RISK_LEVEL_BOUNDARIES["LOW_MAX"]:
        return "LOW"
    if score <= RISK_LEVEL_BOUNDARIES["MODERATE_MAX"]:
        return "MODERATE"
    if score <= RISK_LEVEL_BOUNDARIES["HIGH_MAX"]:
        return "HIGH"
    return "CRITICAL"


def calculate_deterministic_risk(
    frp: float,
    baseline_deviation: Optional[float] = None,
    facility_distance_km: Optional[float] = None,
    persistence_7d: int = 0,
    classification_confidence: float = 0.5
) -> Dict[str, Any]:
    """
    Calculates the explainable 0–100 risk score and factor contributions.
    Dynamically renormalizes factor weights when optional features (like baseline deviation)
    are missing or unassociated.
    """
    norm_frp = normalize_frp(frp)
    norm_baseline = normalize_baseline_deviation(baseline_deviation)
    norm_proximity = normalize_facility_proximity(facility_distance_km)
    norm_persistence = normalize_persistence(persistence_7d)
    norm_confidence = normalize_confidence(classification_confidence)

    factor_candidates = [
        {
            "key": "thermal_intensity",
            "factor": "Thermal Intensity (FRP)",
            "raw_value": f"{frp:.1f} MW",
            "normalized_value": norm_frp,
            "base_weight": RISK_WEIGHTS["thermal_intensity"],
        },
        {
            "key": "baseline_deviation",
            "factor": "Baseline Deviation",
            "raw_value": f"{baseline_deviation:.2f}x" if baseline_deviation is not None else "No baseline",
            "normalized_value": norm_baseline,
            "base_weight": RISK_WEIGHTS["baseline_deviation"],
        },
        {
            "key": "facility_proximity",
            "factor": "Facility Proximity",
            "raw_value": f"{facility_distance_km:.2f} km" if facility_distance_km is not None else "Unassociated",
            "normalized_value": norm_proximity,
            "base_weight": RISK_WEIGHTS["facility_proximity"],
        },
        {
            "key": "persistence",
            "factor": "Temporal Persistence",
            "raw_value": f"{persistence_7d} / 7 days",
            "normalized_value": norm_persistence,
            "base_weight": RISK_WEIGHTS["persistence"],
        },
        {
            "key": "classification_confidence",
            "factor": "Classification Certainty",
            "raw_value": f"{classification_confidence * 100:.1f}%",
            "normalized_value": norm_confidence,
            "base_weight": RISK_WEIGHTS["classification_confidence"],
        },
    ]

    # Dynamic Weight Renormalization
    available_factors = [f for f in factor_candidates if f["normalized_value"] is not None]
    total_available_weight = sum(f["base_weight"] for f in available_factors)

    if total_available_weight <= 0:
        return {
            "score": 0,
            "level": "LOW",
            "method": "deterministic_risk_engine",
            "contributions": []
        }

    raw_composite = 0.0
    contributions = []

    for f in available_factors:
        effective_weight = f["base_weight"] / total_available_weight
        norm_val = f["normalized_value"]
        points_contrib = norm_val * effective_weight * 100.0
        raw_composite += norm_val * effective_weight

        contributions.append({
            "factor": f["factor"],
            "raw_value": f["raw_value"],
            "normalized_value": round(norm_val, 4),
            "effective_weight": round(effective_weight, 4),
            "points_contribution": round(points_contrib, 2),
            "description": f"Contributes {points_contrib:.1f} pts to operational risk."
        })

    final_score = int(round(clamp(raw_composite * 100.0, 0.0, 100.0)))
    risk_level = get_risk_level_from_score(final_score)

    return {
        "score": final_score,
        "level": risk_level,
        "risk_score": final_score,
        "risk_level": risk_level,
        "method": "deterministic_risk_engine",
        "contributions": contributions,
        "factor_breakdown": contributions
    }


# Convenience alias for parity with calculateEventRisk
calculate_event_risk = calculate_deterministic_risk

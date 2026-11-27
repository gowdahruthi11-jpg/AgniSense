/**
 * AgniSense AI — Deterministic Risk Engine
 * 
 * Computes transparent, explainable 0–100 risk scores for thermal events
 * using multi-factor normalization and dynamic weight renormalization.
 * 
 * No AI/ML or black-box predictions are involved at this layer.
 */

import { RiskLevel } from '../../types';
import { EventRiskInput, EventRiskAssessment, RiskFactorContribution } from './riskTypes';

/**
 * Transparent, documented base weights for the 5 core physical/contextual risk factors.
 * Must sum to 1.00.
 */
export const RISK_WEIGHTS = {
  /** Thermal Intensity / Fire Radiative Power (FRP) */
  thermalIntensity: 0.25,
  /** Historical baseline surge multiple from Anomaly Engine */
  baselineDeviation: 0.25,
  /** Spatial proximity to monitored industrial infrastructure */
  facilityProximity: 0.15,
  /** 7-day temporal persistence */
  persistence: 0.20,
  /** Classification confidence certainty */
  classificationConfidence: 0.15,
} as const;

/** Categorical risk boundaries defined by the AgniSense AI specification */
export const RISK_LEVEL_BOUNDARIES = {
  LOW_MAX: 30,
  MODERATE_MAX: 60,
  HIGH_MAX: 80,
} as const;

/** Utility clamp helper */
function clamp(val: number, min: number, max: number): number {
  return Math.min(Math.max(val, min), max);
}

// ============================================================================
// EXPLICIT NORMALIZATION FUNCTIONS (with documented domain ranges)
// ============================================================================

/**
 * Normalizes Fire Radiative Power (FRP) in MW.
 * 
 * Domain Rationale:
 * NASA FIRMS VIIRS 375m observations report FRP typically ranging between 1 MW
 * and 150+ MW for industrial combustion. Routine flare stacks operate at 15–30 MW;
 * extreme off-gas flaring and major petrochemical surges reach 90–120+ MW.
 * Values above 150 MW represent maximum regional thermal intensity.
 * 
 * Range: [0.0 MW, 150.0 MW] -> [0.0, 1.0]
 */
export function normalizeFrp(frp: number): number {
  if (typeof frp !== 'number' || isNaN(frp) || frp <= 0) return 0;
  return clamp(frp / 150.0, 0, 1);
}

/**
 * Normalizes baseline deviation multiple.
 * 
 * Domain Rationale:
 * A deviation of 1.0x represents normal facility operating baseline (0 risk addition).
 * 1.5x is elevated, 2.0x is anomalous, and 3.0x to 4.0x represents severe industrial
 * surge. Any deviation at or above 4.0x is saturated at maximum risk contribution (1.0).
 * 
 * If null or undefined (e.g. event has no facility baseline), returns null
 * so the engine renormalizes weights without fabricating a baseline score.
 * 
 * Range: [1.0x, 4.0x] -> [0.0, 1.0] (or null)
 */
export function normalizeBaselineDeviation(deviation: number | null | undefined): number | null {
  if (deviation === null || deviation === undefined || isNaN(deviation)) {
    return null;
  }
  if (deviation <= 1.0) return 0;
  return clamp((deviation - 1.0) / (4.0 - 1.0), 0, 1);
}

/**
 * Normalizes proximity to registered industrial facility.
 * 
 * Domain Rationale:
 * Thermal events directly coincident with industrial infrastructure (<100m) pose
 * severe operational and safety hazards (maximum score 1.0). Risk decays linearly
 * with distance up to 5.0 km (outside industrial buffer zones), where proximity
 * risk reaches 0.0.
 * 
 * Range: <=0.1 km -> 1.0, >=5.0 km -> 0.0 (or null if unassociated)
 */
export function normalizeFacilityProximity(distanceKm: number | null | undefined): number | null {
  if (distanceKm === null || distanceKm === undefined || isNaN(distanceKm) || distanceKm < 0) {
    return null;
  }
  if (distanceKm <= 0.1) return 1.0;
  if (distanceKm >= 5.0) return 0.0;
  return clamp((5.0 - distanceKm) / (5.0 - 0.1), 0, 1);
}

/**
 * Normalizes 7-day temporal persistence.
 * 
 * Domain Rationale:
 * VIIRS 7-day persistence counts the number of distinct days within the past week
 * where thermal activity was detected at this location. A 1-day detection may be
 * a routine test burn or short transient; continuous activity over 6–7 days indicates
 * sustained combustion or entrenched flare escalation.
 * 
 * Range: [0 days, 7 days] -> [0.0, 1.0]
 */
export function normalizePersistence(days7d: number): number {
  if (typeof days7d !== 'number' || isNaN(days7d) || days7d <= 0) return 0;
  return clamp(days7d / 7.0, 0, 1);
}

/**
 * Normalizes classification confidence.
 * 
 * Domain Rationale:
 * Classification confidence is natively in [0.0, 1.0]. Higher confidence provides
 * greater statistical certainty in the event's hazard profile.
 * 
 * Range: [0.0, 1.0] -> [0.0, 1.0]
 */
export function normalizeConfidence(confidence: number): number {
  if (typeof confidence !== 'number' || isNaN(confidence) || confidence <= 0) return 0;
  return clamp(confidence, 0, 1);
}

/**
 * Maps a numeric 0–100 score to the standard categorical RiskLevel.
 */
export function getRiskLevelFromScore(score: number): RiskLevel {
  if (score <= RISK_LEVEL_BOUNDARIES.LOW_MAX) return 'LOW';
  if (score <= RISK_LEVEL_BOUNDARIES.MODERATE_MAX) return 'MODERATE';
  if (score <= RISK_LEVEL_BOUNDARIES.HIGH_MAX) return 'HIGH';
  return 'CRITICAL';
}

// ============================================================================
// CORE RISK CALCULATION ENGINE
// ============================================================================

/**
 * Evaluates deterministic risk for an event from raw observable features.
 * Dynamically renormalizes weights when optional features (such as facility baseline)
 * are unavailable.
 * 
 * @param input Raw event observations and facility context
 * @returns EventRiskAssessment
 */
export function calculateEventRisk(input: EventRiskInput): EventRiskAssessment {
  // 1. Compute normalized values for all 5 factors
  const normFrp = normalizeFrp(input.thermalIntensity);
  const normBaseline = normalizeBaselineDeviation(input.baselineDeviation);
  const normProximity = normalizeFacilityProximity(input.facilityDistanceKm);
  const normPersistence = normalizePersistence(input.persistence7d);
  const normConfidence = normalizeConfidence(input.classificationConfidence);

  // 2. Identify available factors for dynamic weight renormalization
  interface RawFactorCandidate {
    key: keyof typeof RISK_WEIGHTS;
    factor: string;
    rawValue: number | string | null;
    normalizedValue: number | null;
    baseWeight: number;
  }

  const factorCandidates: RawFactorCandidate[] = [
    {
      key: 'thermalIntensity',
      factor: 'Thermal Intensity (FRP)',
      rawValue: `${input.thermalIntensity} MW`,
      normalizedValue: normFrp,
      baseWeight: RISK_WEIGHTS.thermalIntensity,
    },
    {
      key: 'baselineDeviation',
      factor: 'Baseline Deviation',
      rawValue: input.baselineDeviation != null ? `${input.baselineDeviation}×` : 'No baseline',
      normalizedValue: normBaseline,
      baseWeight: RISK_WEIGHTS.baselineDeviation,
    },
    {
      key: 'facilityProximity',
      factor: 'Facility Proximity',
      rawValue: input.facilityDistanceKm != null ? `${input.facilityDistanceKm} km` : 'Unassociated',
      normalizedValue: normProximity,
      baseWeight: RISK_WEIGHTS.facilityProximity,
    },
    {
      key: 'persistence',
      factor: 'Temporal Persistence',
      rawValue: `${input.persistence7d} / 7 days`,
      normalizedValue: normPersistence,
      baseWeight: RISK_WEIGHTS.persistence,
    },
    {
      key: 'classificationConfidence',
      factor: 'Classification Confidence',
      rawValue: `${Math.round(input.classificationConfidence * 100)}%`,
      normalizedValue: normConfidence,
      baseWeight: RISK_WEIGHTS.classificationConfidence,
    },
  ];

  // Filter to available factors (non-null normalized value)
  const availableFactors = factorCandidates.filter((f) => f.normalizedValue !== null);

  // Calculate sum of base weights for available factors
  const sumAvailableWeights = availableFactors.reduce((sum, f) => sum + f.baseWeight, 0);
  const safeWeightSum = sumAvailableWeights > 0 ? sumAvailableWeights : 1.0;

  // 3. Compute effective weights and individual contribution points
  let rawWeightedSum = 0;
  const factorBreakdown: RiskFactorContribution[] = [];

  for (const factor of availableFactors) {
    const norm = factor.normalizedValue!;
    // Renormalize weight so sum of effective weights equals exactly 1.0
    const effectiveWeight = factor.baseWeight / safeWeightSum;
    const contributionPoints = effectiveWeight * norm * 100;
    rawWeightedSum += contributionPoints;

    factorBreakdown.push({
      factor: factor.factor,
      key: factor.key,
      rawValue: factor.rawValue,
      normalizedValue: Math.round(norm * 100) / 100,
      baseWeight: factor.baseWeight,
      effectiveWeight: Math.round(effectiveWeight * 1000) / 1000,
      contributionPoints: Math.round(contributionPoints * 10) / 10,
      percentage: Math.round(norm * 100),
    });
  }

  // 4. Final clamped score (0 <= riskScore <= 100)
  const finalRiskScore = Math.round(clamp(rawWeightedSum, 0, 100));
  const riskLevel = getRiskLevelFromScore(finalRiskScore);

  // 5. Build legacy RiskContributions map for existing UI components
  // Scales normalized values to 0-100 percentage for clear bar chart visualization
  const legacyContributions = {
    thermalIntensity: Math.round(normFrp * 100),
    persistence: Math.round(normPersistence * 100),
    baselineDeviation: normBaseline !== null ? Math.round(normBaseline * 100) : 0,
    facilityProximity: normProximity !== null ? Math.round(normProximity * 100) : 0,
    spatialExpansion: Math.min(100, Math.round(normPersistence * 80 + normFrp * 20)),
    satelliteEvidence: Math.round(normConfidence * 90),
    classifierConfidence: Math.round(normConfidence * 100),
  };

  return {
    riskScore: finalRiskScore,
    riskLevel,
    factorBreakdown,
    legacyContributions,
  };
}

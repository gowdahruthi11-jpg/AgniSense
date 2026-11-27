/**
 * AgniSense AI — Risk Engine Domain Types
 * Deterministic multi-factor risk scoring for industrial thermal events.
 */

import { RiskLevel, RiskContributions } from '../../types';

export interface RiskFactorContribution {
  /** Display label for the risk factor */
  factor: string;
  /** Internal key identifier */
  key: string;
  /** Unnormalized raw input value */
  rawValue: number | string | null;
  /** Normalized value in range [0.0, 1.0] */
  normalizedValue: number;
  /** Configured base weight (before renormalizing for missing features) */
  baseWeight: number;
  /** Effective weight applied after renormalizing available features (sums to 1.0) */
  effectiveWeight: number;
  /** Contribution points to the final 0–100 risk score */
  contributionPoints: number;
  /** Formatted contribution percentage for bar charts */
  percentage: number;
}

export interface EventRiskInput {
  /** Fire Radiative Power in MW (from VIIRS 375m) */
  thermalIntensity: number;
  /** Baseline deviation multiple (from Anomaly Engine, or null if no facility) */
  baselineDeviation?: number | null;
  /** Distance to nearest registered industrial facility in km (or null/undefined) */
  facilityDistanceKm?: number | null;
  /** Temporal persistence count within 7-day window (0 to 7 days) */
  persistence7d: number;
  /** Classification confidence score (0.0 to 1.0) */
  classificationConfidence: number;
  /** Optional VIIRS I-4 brightness temperature in Kelvin */
  brightnessTemperature?: number | null;
}

export interface EventRiskAssessment {
  /** Final calculated risk score clamped to [0, 100] (integer) */
  riskScore: number;
  /** Categorical risk tier: LOW (0–30), MODERATE (31–60), HIGH (61–80), CRITICAL (81–100) */
  riskLevel: RiskLevel;
  /** Detailed breakdown of each evaluated factor contribution */
  factorBreakdown: RiskFactorContribution[];
  /** Legacy RiskContributions object for backward compatibility with existing UI components */
  legacyContributions: RiskContributions;
}

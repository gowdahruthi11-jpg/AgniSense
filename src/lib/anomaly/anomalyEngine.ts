/**
 * AgniSense AI — Deterministic Anomaly Engine
 * 
 * Computes historical facility baselines, deviation multiples, and statistical z-scores
 * based on empirical observation history rather than hardcoded assumptions.
 */

import { AnomalyStatus, FacilityBaselineResult, EventAnomalyResult } from './anomalyTypes';

/** Epsilon to prevent division by zero in baseline ratios and z-scores */
export const EPSILON = 1e-4;

/** Documented anomaly status thresholds based on ratio of current rate to historical mean */
export const ANOMALY_THRESHOLDS = {
  NORMAL_MAX: 1.5,
  ELEVATED_MAX: 2.0,
  ANOMALOUS_MAX: 3.0,
} as const;

/**
 * Calculates the mean and sample standard deviation of a dataset.
 * Handles edge cases: empty array, single observation, identical values.
 */
export function calculateMeanAndStd(values: number[]): { mean: number; std: number } {
  const n = values.length;
  if (n === 0) {
    return { mean: 0, std: 0 };
  }
  if (n === 1) {
    return { mean: values[0], std: 0 };
  }

  const sum = values.reduce((acc, val) => acc + val, 0);
  const mean = sum / n;

  // Sample variance using Bessel's correction (n - 1)
  const sumSquaredDiff = values.reduce((acc, val) => acc + Math.pow(val - mean, 2), 0);
  const sampleVariance = sumSquaredDiff / (n - 1);
  const std = Math.sqrt(Math.max(0, sampleVariance));

  return { mean, std };
}

/**
 * Evaluates facility-level anomaly status by comparing current observation rate
 * against historical weekly detection counts.
 * 
 * @param historicalCounts Array of prior weekly detection counts (e.g. [11, 13, 18])
 * @param currentRate Current weekly detection count
 * @returns Structured FacilityBaselineResult
 */
export function calculateFacilityBaseline(
  historicalCounts: number[],
  currentRate: number
): FacilityBaselineResult {
  const validHistory = (historicalCounts || []).filter((v) => typeof v === 'number' && !isNaN(v) && v >= 0);
  const safeCurrentRate = typeof currentRate === 'number' && !isNaN(currentRate) ? Math.max(0, currentRate) : 0;

  // Edge case 1: No historical data available
  if (validHistory.length === 0) {
    return {
      baselineMean: 0,
      baselineStd: 0,
      currentRate: safeCurrentRate,
      deviationMultiple: safeCurrentRate > 0 ? 1.0 : 0.0,
      zScore: null,
      status: 'NO_BASELINE',
      isAnomaly: false,
      observationCount: 0,
    };
  }

  const { mean: baselineMean, std: baselineStd } = calculateMeanAndStd(validHistory);

  // Deviation multiple calculation with epsilon guard
  const effectiveBaseline = Math.max(baselineMean, EPSILON);
  const rawMultiple = safeCurrentRate / effectiveBaseline;
  // Round to 2 decimal places for clean representation
  const deviationMultiple = Math.round(rawMultiple * 100) / 100;

  // Z-Score calculation (only valid when at least 2 observations exist and std > epsilon)
  let zScore: number | null = null;
  if (validHistory.length >= 2) {
    if (baselineStd > EPSILON) {
      zScore = Math.round(((safeCurrentRate - baselineMean) / baselineStd) * 100) / 100;
    } else {
      // If std is 0, observations were identical
      zScore = safeCurrentRate === baselineMean ? 0 : (safeCurrentRate > baselineMean ? 9.99 : -9.99);
    }
  }

  // Determine anomaly status using conservative thresholds
  let status: AnomalyStatus = 'NORMAL';
  if (deviationMultiple < ANOMALY_THRESHOLDS.NORMAL_MAX) {
    status = 'NORMAL';
  } else if (deviationMultiple < ANOMALY_THRESHOLDS.ELEVATED_MAX) {
    status = 'ELEVATED';
  } else if (deviationMultiple < ANOMALY_THRESHOLDS.ANOMALOUS_MAX) {
    status = 'ANOMALOUS';
  } else {
    status = 'CRITICAL_ANOMALY';
  }

  // Binary anomaly flag: true for ANOMALOUS (>= 2.0x) or CRITICAL_ANOMALY (>= 3.0x)
  const isAnomaly = deviationMultiple >= ANOMALY_THRESHOLDS.ELEVATED_MAX;

  return {
    baselineMean: Math.round(baselineMean * 100) / 100,
    baselineStd: Math.round(baselineStd * 100) / 100,
    currentRate: safeCurrentRate,
    deviationMultiple,
    zScore,
    status,
    isAnomaly,
    observationCount: validHistory.length,
  };
}

/**
 * Minimal interface representing facility historical context needed for event anomaly assessment
 */
export interface AnomalyFacilityContext {
  id: string;
  name: string;
  history?: Array<{ detectionsCount: number }>;
  baselineDetectionsPerWeek?: number;
  currentDetectionsPerWeek?: number;
}

/**
 * Evaluates anomaly status for an individual thermal event.
 * 
 * Rules:
 * 1. An event must be associated with a facility having baseline history.
 * 2. If no facility is associated, returns explicit 'NO_BASELINE' status.
 * 3. Does NOT rely on precomputed event.isAnomaly flags.
 * 
 * @param event The thermal event
 * @param facility Associated facility context, if any
 */
export function calculateEventAnomaly(
  event: { id: string; facilityId?: string; facilityName?: string },
  facility?: AnomalyFacilityContext
): EventAnomalyResult {
  // If no facility is linked or facility ID mismatch
  if (!event.facilityId || !facility || facility.id !== event.facilityId) {
    return {
      eventId: event.id,
      facilityId: event.facilityId,
      facilityName: event.facilityName,
      facilityBaseline: null,
      status: 'NO_BASELINE',
      isAnomaly: false,
      explanation: 'No registered industrial facility baseline associated with this spatial coordinate.',
    };
  }

  // Extract historical counts from facility history
  // If history contains multiple weeks, baseline history is the prior weeks before the current week
  let historicalCounts: number[] = [];
  let currentRate = 0;

  if (facility.history && facility.history.length > 0) {
    const counts = facility.history.map((h) => h.detectionsCount);
    if (counts.length >= 2) {
      // Prior weeks form the historical baseline, latest week is the current rate
      historicalCounts = counts.slice(0, counts.length - 1);
      currentRate = counts[counts.length - 1];
    } else {
      historicalCounts = counts;
      currentRate = counts[0];
    }
  } else if (
    typeof facility.baselineDetectionsPerWeek === 'number' &&
    typeof facility.currentDetectionsPerWeek === 'number'
  ) {
    // Fallback if full weekly array is missing: single baseline point
    historicalCounts = [facility.baselineDetectionsPerWeek];
    currentRate = facility.currentDetectionsPerWeek;
  }

  const baselineResult = calculateFacilityBaseline(historicalCounts, currentRate);

  let explanation = '';
  switch (baselineResult.status) {
    case 'CRITICAL_ANOMALY':
      explanation = `Severe surge: Detection rate (${baselineResult.currentRate}/wk) is ${baselineResult.deviationMultiple}× the historical facility baseline (${baselineResult.baselineMean}/wk).`;
      break;
    case 'ANOMALOUS':
      explanation = `Substantial anomaly: Detection rate (${baselineResult.currentRate}/wk) exceeds 2× historical facility baseline (${baselineResult.baselineMean}/wk).`;
      break;
    case 'ELEVATED':
      explanation = `Elevated activity: Detection rate (${baselineResult.currentRate}/wk) is ${baselineResult.deviationMultiple}× baseline; within watch limits.`;
      break;
    case 'NORMAL':
      explanation = `Normal operation: Detection rate (${baselineResult.currentRate}/wk) aligns with historical baseline (${baselineResult.baselineMean}/wk).`;
      break;
    default:
      explanation = 'Baseline history insufficient for deviation analysis.';
  }

  return {
    eventId: event.id,
    facilityId: facility.id,
    facilityName: facility.name,
    facilityBaseline: baselineResult,
    status: baselineResult.status,
    isAnomaly: baselineResult.isAnomaly,
    explanation,
  };
}



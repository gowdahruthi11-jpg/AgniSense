/**
 * AgniSense AI — Domain Evaluation Orchestration
 * 
 * Evaluates raw facilities and events through the deterministic Anomaly Engine
 * and Risk Engine. Eliminates all hardcoded risk scores, baseline deviations,
 * and anomaly flags.
 */

import { ThermalEvent, Facility, FacilityWeeklyHistory } from '../types';
import { calculateFacilityBaseline, calculateEventAnomaly, ANOMALY_THRESHOLDS, EPSILON } from './anomaly/anomalyEngine';
import { calculateEventRisk } from './risk/riskEngine';

/**
 * Derives calculated facility baseline metrics, status, risk score, and history evaluations
 * from empirical weekly detection counts and radiance observations.
 * 
 * @param rawFacility Facility with raw identity and weekly observation records
 * @returns Fully evaluated Facility object
 */
export function evaluateFacility(rawFacility: any): Facility {
  const historyEntries = rawFacility.history || [];

  // Historical baseline is formed by prior weeks before the current week
  let historicalCounts: number[] = [];
  let currentRate = 0;

  if (historyEntries.length >= 2) {
    historicalCounts = historyEntries.slice(0, historyEntries.length - 1).map((h: any) => h.detectionsCount);
    currentRate = historyEntries[historyEntries.length - 1].detectionsCount;
  } else if (historyEntries.length === 1) {
    historicalCounts = [historyEntries[0].detectionsCount];
    currentRate = historyEntries[0].detectionsCount;
  }

  const baselineResult = calculateFacilityBaseline(historicalCounts, currentRate);

  // Evaluate each historical week dynamically
  const calculatedHistory: FacilityWeeklyHistory[] = historyEntries.map((weekData: any) => {
    // For this individual week, compute its deviation from the baseline mean
    const weekDeviation = baselineResult.baselineMean > 0
      ? Math.round((weekData.detectionsCount / Math.max(baselineResult.baselineMean, EPSILON)) * 100) / 100
      : 1.0;

    const weekIsAnomaly = weekDeviation >= ANOMALY_THRESHOLDS.ELEVATED_MAX;

    // Evaluate deterministic risk for this week
    const weekRisk = calculateEventRisk({
      thermalIntensity: weekData.avgFRP,
      baselineDeviation: weekDeviation,
      facilityDistanceKm: 0.1, // On-site facility flare
      persistence7d: Math.min(7, Math.max(1, Math.round(weekData.detectionsCount / 6))),
      classificationConfidence: 0.92,
    });

    return {
      week: weekData.week,
      date: weekData.date,
      detectionsCount: weekData.detectionsCount,
      baselineCount: baselineResult.baselineMean,
      avgFRP: weekData.avgFRP,
      riskScore: weekRisk.riskScore,
      isAnomaly: weekIsAnomaly,
    };
  });

  // Calculate current facility risk score from latest week
  const latestWeek = calculatedHistory.length > 0 ? calculatedHistory[calculatedHistory.length - 1] : null;
  const currentRiskScore = latestWeek ? latestWeek.riskScore : 20;
  const currentRiskLevel = latestWeek
    ? calculateEventRisk({
        thermalIntensity: latestWeek.avgFRP,
        baselineDeviation: baselineResult.deviationMultiple,
        facilityDistanceKm: 0.1,
        persistence7d: Math.min(7, Math.max(1, Math.round(latestWeek.detectionsCount / 6))),
        classificationConfidence: 0.92,
      }).riskLevel
    : 'LOW';

  // Map AnomalyStatus to Facility status
  let facilityStatus: Facility['status'] = 'NORMAL';
  if (baselineResult.status === 'CRITICAL_ANOMALY') {
    facilityStatus = 'CRITICAL_WATCH';
  } else if (baselineResult.status === 'ANOMALOUS') {
    facilityStatus = 'ANOMALOUS';
  } else if (baselineResult.status === 'ELEVATED') {
    facilityStatus = 'ELEVATED';
  } else {
    facilityStatus = 'NORMAL';
  }

  return {
    id: rawFacility.id,
    osmId: rawFacility.osmId,
    name: rawFacility.name,
    facilityType: rawFacility.facilityType,
    latitude: rawFacility.latitude,
    longitude: rawFacility.longitude,
    district: rawFacility.district,
    state: rawFacility.state,
    totalEventsCount: rawFacility.totalEventsCount,
    primaryClassification: rawFacility.primaryClassification,
    lastEventDate: rawFacility.lastEventDate,
    description: rawFacility.description,
    baselineDetectionsPerWeek: baselineResult.baselineMean,
    currentDetectionsPerWeek: baselineResult.currentRate,
    baselineDeviation: baselineResult.deviationMultiple,
    currentRiskScore,
    currentRiskLevel,
    status: facilityStatus,
    history: calculatedHistory,
  };
}

/**
 * Evaluates an individual thermal event using the Anomaly Engine and Risk Engine.
 * 
 * Replaces static riskScore, riskLevel, isAnomaly, baselineValue, baselineDeviation,
 * and riskContributions with dynamically computed values.
 * 
 * @param rawEvent Raw observable event data
 * @param facility Associated facility, if any
 * @returns Fully evaluated ThermalEvent
 */
export function evaluateThermalEvent(
  rawEvent: Omit<ThermalEvent, 'riskScore' | 'riskLevel' | 'isAnomaly' | 'baselineValue' | 'baselineDeviation' | 'riskContributions'> & {
    riskScore?: number;
    riskLevel?: ThermalEvent['riskLevel'];
    isAnomaly?: boolean;
    baselineValue?: number;
    baselineDeviation?: number;
    riskContributions?: ThermalEvent['riskContributions'];
  },
  facility?: Facility
): ThermalEvent {
  // 1. Calculate deterministic baseline anomaly
  const anomalyResult = calculateEventAnomaly(rawEvent, facility);

  const baselineValue = anomalyResult.facilityBaseline ? anomalyResult.facilityBaseline.baselineMean : 0;
  const baselineDeviation = anomalyResult.facilityBaseline ? anomalyResult.facilityBaseline.deviationMultiple : 1.0;
  const isAnomaly = anomalyResult.isAnomaly;

  // 2. Calculate deterministic risk
  const riskAssessment = calculateEventRisk({
    thermalIntensity: rawEvent.thermalIntensity,
    baselineDeviation: anomalyResult.facilityBaseline ? anomalyResult.facilityBaseline.deviationMultiple : null,
    facilityDistanceKm: rawEvent.facilityDistanceKm,
    persistence7d: rawEvent.persistence7d,
    classificationConfidence: rawEvent.classificationConfidence,
    brightnessTemperature: rawEvent.brightnessTemperature,
  });

  return {
    ...rawEvent,
    isAnomaly,
    baselineValue,
    baselineDeviation,
    riskScore: riskAssessment.riskScore,
    riskLevel: riskAssessment.riskLevel,
    riskContributions: riskAssessment.legacyContributions,
  };
}

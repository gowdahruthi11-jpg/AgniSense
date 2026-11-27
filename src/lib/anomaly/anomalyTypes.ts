/**
 * AgniSense AI — Anomaly Engine Domain Types
 * Deterministic baseline anomaly calculations for facility-level and event-level thermal observations.
 */

export type AnomalyStatus = 
  | 'NORMAL'           // Deviation < 1.5x
  | 'ELEVATED'         // 1.5x <= Deviation < 2.0x
  | 'ANOMALOUS'        // 2.0x <= Deviation < 3.0x
  | 'CRITICAL_ANOMALY' // Deviation >= 3.0x
  | 'NO_BASELINE';     // Unassociated event or insufficient baseline history

export interface FacilityBaselineResult {
  /** Mean of historical weekly detection counts (events/wk) */
  baselineMean: number;
  /** Sample standard deviation of historical weekly counts */
  baselineStd: number;
  /** Current observation rate (events/wk) */
  currentRate: number;
  /** Deviation multiple: currentRate / max(baselineMean, epsilon) */
  deviationMultiple: number;
  /** Z-score: (currentRate - baselineMean) / max(baselineStd, epsilon) (null if insufficient history) */
  zScore: number | null;
  /** Categorized anomaly status based on documented thresholds */
  status: AnomalyStatus;
  /** Binary anomaly flag: true if deviationMultiple >= 2.0 (ANOMALOUS or CRITICAL_ANOMALY) */
  isAnomaly: boolean;
  /** Number of historical weekly observations used in computation */
  observationCount: number;
}

export interface EventAnomalyResult {
  eventId: string;
  facilityId?: string;
  facilityName?: string;
  /** Baseline result from the associated facility, or null if no facility is associated */
  facilityBaseline: FacilityBaselineResult | null;
  /** Event anomaly classification status */
  status: AnomalyStatus;
  /** Boolean anomaly flag */
  isAnomaly: boolean;
  /** Human-readable explanation of the anomaly determination */
  explanation: string;
}

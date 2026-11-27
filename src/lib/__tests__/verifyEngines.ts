/**
 * Deterministic Test Suite for AgniSense AI Risk & Anomaly Engines
 * 
 * Verifies all required test cases (A through J), mathematical properties,
 * edge cases, boundary conditions, and invariant guarantees.
 */

import {
  calculateFacilityBaseline,
  calculateEventAnomaly
} from '../anomaly/anomalyEngine';
import {
  calculateEventRisk,
  getRiskLevelFromScore,
  normalizeFrp,
  normalizeFacilityProximity,
  normalizeConfidence
} from '../risk/riskEngine';

interface TestSummary {
  name: string;
  passed: boolean;
  error?: string;
}

const results: TestSummary[] = [];

function assert(condition: boolean, message: string) {
  if (!condition) {
    throw new Error(`Assertion failed: ${message}`);
  }
}

function test(name: string, fn: () => void) {
  try {
    fn();
    results.push({ name, passed: true });
    console.log(`✓ PASS: ${name}`);
  } catch (err: any) {
    results.push({ name, passed: false, error: err?.message || String(err) });
    console.error(`✗ FAIL: ${name} -> ${err?.message}`);
  }
}

console.log('====================================================');
console.log('AGNISENSE AI — DOMAIN ENGINE DETERMINISTIC TESTS');
console.log('====================================================\n');

// ----------------------------------------------------------------------------
// 1. ANOMALY ENGINE TESTS
// ----------------------------------------------------------------------------

test('Case A: Normal facility (1.0x baseline)', () => {
  const history = [12, 12, 12, 12];
  const currentRate = 12;
  const res = calculateFacilityBaseline(history, currentRate);
  assert(res.baselineMean === 12, `baselineMean should be 12, got ${res.baselineMean}`);
  assert(res.deviationMultiple === 1.0, `deviationMultiple should be 1.0, got ${res.deviationMultiple}`);
  assert(res.status === 'NORMAL', `status should be NORMAL, got ${res.status}`);
  assert(res.isAnomaly === false, `isAnomaly should be false, got ${res.isAnomaly}`);
});

test('Case B: 2x baseline (Elevated/Anomalous threshold)', () => {
  const history = [10, 10, 10];
  const currentRate = 20;
  const res = calculateFacilityBaseline(history, currentRate);
  assert(res.baselineMean === 10, `baselineMean should be 10, got ${res.baselineMean}`);
  assert(res.deviationMultiple === 2.0, `deviationMultiple should be 2.0, got ${res.deviationMultiple}`);
  assert(res.status === 'ANOMALOUS', `status should be ANOMALOUS, got ${res.status}`);
  assert(res.isAnomaly === true, `isAnomaly should be true, got ${res.isAnomaly}`);
});

test('Case C: 3.5x baseline (Critical anomaly threshold)', () => {
  const history = [12, 14, 11, 13];
  const currentRate = 45; // ~3.6x
  const res = calculateFacilityBaseline(history, currentRate);
  assert(res.deviationMultiple >= 3.0, `deviationMultiple should be >= 3.0, got ${res.deviationMultiple}`);
  assert(res.status === 'CRITICAL_ANOMALY', `status should be CRITICAL_ANOMALY, got ${res.status}`);
  assert(res.isAnomaly === true, `isAnomaly should be true`);
  assert(res.zScore !== null && res.zScore > 5, `zScore should be high, got ${res.zScore}`);
});

test('Case H: Zero baseline (0 historical detections)', () => {
  const history = [0, 0, 0];
  const currentRate = 5;
  const res = calculateFacilityBaseline(history, currentRate);
  assert(res.baselineMean === 0, `mean should be 0, got ${res.baselineMean}`);
  assert(!isNaN(res.deviationMultiple), `deviationMultiple should not be NaN, got ${res.deviationMultiple}`);
  assert(res.status === 'CRITICAL_ANOMALY', `status should be CRITICAL_ANOMALY for new detections with 0 baseline, got ${res.status}`);
  assert(res.isAnomaly === true, `isAnomaly should be true`);
});

test('Case I: Single historical observation (N=1 std handling)', () => {
  const history = [15];
  const currentRate = 18;
  const res = calculateFacilityBaseline(history, currentRate);
  assert(res.baselineMean === 15, `baselineMean should be 15, got ${res.baselineMean}`);
  assert(res.baselineStd === 0, `std should safely be 0 for N=1, got ${res.baselineStd}`);
  assert(res.zScore === null, `zScore should be null for single observation`);
  assert(res.status === 'NORMAL', `status should be NORMAL (1.2x), got ${res.status}`);
});

test('Case I2: Empty historical data handling', () => {
  const history: number[] = [];
  const currentRate = 10;
  const res = calculateFacilityBaseline(history, currentRate);
  assert(res.status === 'NO_BASELINE', `status should be NO_BASELINE, got ${res.status}`);
  assert(res.isAnomaly === false, `isAnomaly should be false`);
  assert(res.zScore === null, `zScore should be null`);
});

test('Case G: Event with no associated facility baseline', () => {
  const event = { id: 'evt_orphan_999' };
  const res = calculateEventAnomaly(event, undefined);
  assert(res.status === 'NO_BASELINE', `status should be NO_BASELINE, got ${res.status}`);
  assert(res.isAnomaly === false, `isAnomaly should be false`);
  assert(res.facilityBaseline === null, `facilityBaseline should be null`);
});

// ----------------------------------------------------------------------------
// 2. RISK ENGINE TESTS
// ----------------------------------------------------------------------------

test('Case D: Very high FRP (>150 MW clamp)', () => {
  const normalizedHigh = normalizeFrp(250);
  assert(normalizedHigh === 1.0, `FRP above 150 MW should clamp to 1.0, got ${normalizedHigh}`);

  const assessment = calculateEventRisk({
    thermalIntensity: 180,
    baselineDeviation: 4.5,
    facilityDistanceKm: 0.05,
    persistence7d: 7,
    classificationConfidence: 0.95,
  });
  assert(assessment.riskScore <= 100, `riskScore cannot exceed 100, got ${assessment.riskScore}`);
  assert(assessment.riskScore >= 95, `riskScore should be very high, got ${assessment.riskScore}`);
  assert(assessment.riskLevel === 'CRITICAL', `level should be CRITICAL, got ${assessment.riskLevel}`);
});

test('Case E: Distant event (>5.0 km)', () => {
  const normDist = normalizeFacilityProximity(6.2);
  assert(normDist === 0.0, `Proximity for >5km should be 0.0, got ${normDist}`);

  const assessment = calculateEventRisk({
    thermalIntensity: 25,
    baselineDeviation: 1.0,
    facilityDistanceKm: 8.5,
    persistence7d: 1,
    classificationConfidence: 0.7,
  });
  assert(assessment.riskLevel === 'LOW', `level should be LOW, got ${assessment.riskLevel}`);
  assert(assessment.riskScore <= 30, `riskScore should be <= 30, got ${assessment.riskScore}`);
});

test('Case F: High classification confidence (1.0)', () => {
  const normConf = normalizeConfidence(1.0);
  assert(normConf === 1.0, `Confidence 1.0 should normalize to 1.0, got ${normConf}`);
});

test('Case J: Missing optional features (renormalization)', () => {
  // Event with no facility proximity and no baseline deviation
  const assessment = calculateEventRisk({
    thermalIntensity: 120, // norm: 0.8
    baselineDeviation: null, // missing
    facilityDistanceKm: null, // missing
    persistence7d: 6, // norm: 6/7 = 0.857
    classificationConfidence: 0.9, // norm: 0.9
  });

  // Verify weight renormalization:
  // Available weights: thermalIntensity (0.25) + persistence (0.20) + confidence (0.15) = 0.60
  // Effective weights should sum to 1.00
  const effectiveSum = assessment.factorBreakdown.reduce((s, f) => s + f.effectiveWeight, 0);
  assert(Math.abs(effectiveSum - 1.0) < 0.01, `Effective weights must sum to 1.0, got ${effectiveSum}`);
  assert(assessment.factorBreakdown.length === 3, `Only 3 factors should be in breakdown, got ${assessment.factorBreakdown.length}`);
  assert(assessment.riskScore >= 80 && assessment.riskScore <= 100, `Risk score should be properly computed, got ${assessment.riskScore}`);
});

test('Invariant: Risk score always within [0, 100]', () => {
  // Extreme high inputs
  const maxRisk = calculateEventRisk({
    thermalIntensity: 9999,
    baselineDeviation: 99,
    facilityDistanceKm: 0,
    persistence7d: 99,
    classificationConfidence: 1.0,
  });
  assert(maxRisk.riskScore === 100, `Max risk should clamp to 100, got ${maxRisk.riskScore}`);

  // Extreme low inputs
  const minRisk = calculateEventRisk({
    thermalIntensity: 0,
    baselineDeviation: 0.1,
    facilityDistanceKm: 999,
    persistence7d: 0,
    classificationConfidence: 0,
  });
  assert(minRisk.riskScore === 0, `Min risk should clamp to 0, got ${minRisk.riskScore}`);
});

test('Invariant: Risk level boundaries', () => {
  assert(getRiskLevelFromScore(0) === 'LOW', 'Score 0 should be LOW');
  assert(getRiskLevelFromScore(30) === 'LOW', 'Score 30 should be LOW');
  assert(getRiskLevelFromScore(31) === 'MODERATE', 'Score 31 should be MODERATE');
  assert(getRiskLevelFromScore(60) === 'MODERATE', 'Score 60 should be MODERATE');
  assert(getRiskLevelFromScore(61) === 'HIGH', 'Score 61 should be HIGH');
  assert(getRiskLevelFromScore(80) === 'HIGH', 'Score 80 should be HIGH');
  assert(getRiskLevelFromScore(81) === 'CRITICAL', 'Score 81 should be CRITICAL');
  assert(getRiskLevelFromScore(100) === 'CRITICAL', 'Score 100 should be CRITICAL');
});

console.log('\n====================================================');
const passedCount = results.filter((r) => r.passed).length;
const totalCount = results.length;
console.log(`TEST SUMMARY: ${passedCount} / ${totalCount} PASSED`);
console.log('====================================================');

if (passedCount !== totalCount) {
  throw new Error(`Engine verification failed: ${totalCount - passedCount} test(s) failed.`);
}

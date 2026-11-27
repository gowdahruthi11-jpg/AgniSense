/**
 * AgniSense AI — Interactive Demonstration Scenario
 * 
 * Deterministic multi-week flare escalation scenario at Narmada Petrochemical Complex.
 * Each phase is evaluated dynamically through the real Risk Engine and Anomaly Engine.
 */

import { RiskLevel } from '../types';
import { calculateFacilityBaseline } from '../lib/anomaly/anomalyEngine';
import { calculateEventRisk } from '../lib/risk/riskEngine';

export interface DemoStep {
  stepNumber: number;
  title: string;
  subtitle: string;
  timeframe: string;
  detectionsCount: number;
  baselineDeviation: string;
  avgFRP: string;
  riskScore: number;
  riskLevel: RiskLevel;
  status: string;
  operationalNarrative: string;
  shapHighlight: string;
  recommendedAction: string;
}

/** Historical routine counts for Narmada prior to escalation (mean = 12.0) */
const NARMADA_BASELINE_HISTORY = [11, 13];
const NARMADA_DISTANCE_KM = 0.18;

interface RawStepConfig {
  stepNumber: number;
  title: string;
  subtitle: string;
  timeframe: string;
  detectionsCount: number;
  avgFrpMw: number;
  peakFrpMw?: number;
  persistence7d: number;
  classificationConfidence: number;
  statusLabel: string;
  operationalNarrative: string;
  shapHighlight: string;
  recommendedAction: string;
}

const RAW_HERO_STEPS: RawStepConfig[] = [
  {
    stepNumber: 1,
    title: 'Phase 1: Routine Historical Baseline',
    subtitle: 'Normal facility operating envelope (Demo Simulation)',
    timeframe: 'August 10 – 17, 2026',
    detectionsCount: 12,
    avgFrpMw: 24.2,
    persistence7d: 1,
    classificationConfidence: 0.85,
    statusLabel: 'NORMAL OPERATION',
    operationalNarrative: 'Interactive demonstration scenario: Narmada Petrochemical Complex operates within normal regulatory limits. Ground flare burns off minimal routine process gas. Simulated FIRMS detections align with historical 12 detections/week average.',
    shapHighlight: 'Demonstration SHAP features: Routine nighttime cycles with zero spatial expansion and low FRP radiance indicate baseline activity.',
    recommendedAction: 'No action needed. Standard background geospatial monitoring.'
  },
  {
    stepNumber: 2,
    title: 'Phase 2: Emerging Process Variability',
    subtitle: 'Minor thermal uptick detected (Demo Simulation)',
    timeframe: 'August 24, 2026',
    detectionsCount: 18,
    avgFrpMw: 38.5,
    persistence7d: 4,
    classificationConfidence: 0.88,
    statusLabel: 'ELEVATED MONITORING',
    operationalNarrative: 'Interactive demonstration scenario: Simulated weekly detections increase to 18 (+50%). Radiative power edges up to 38.5 MW. Anomaly engine flags early divergence from seasonal baseline, while risk remains moderate.',
    shapHighlight: 'Demonstration SHAP features: Persistence increases to 4/7 days and proximity to flare stack is confirmed.',
    recommendedAction: 'Automated notification logged in compliance review queue.'
  },
  {
    stepNumber: 3,
    title: 'Phase 3: Thermal Anomaly Triggered',
    subtitle: '3× Baseline surge & high risk (Demo Simulation)',
    timeframe: 'August 31, 2026',
    detectionsCount: 34,
    avgFrpMw: 62.0,
    persistence7d: 6,
    classificationConfidence: 0.91,
    statusLabel: 'ANOMALY DETECTED',
    operationalNarrative: 'Interactive demonstration scenario: Detection rate reaches 34 detections/week (nearly 3× normal). Simulated FRP climbs to 62 MW with repeated overpasses. Baseline deviation triggers ANOMALOUS status.',
    shapHighlight: 'Demonstration SHAP features: Baseline deviation factor becomes dominant contributor (+0.34 demo impact).',
    recommendedAction: 'Flagged for environmental analyst direct investigation.'
  },
  {
    stepNumber: 4,
    title: 'Phase 4: Critical Flaring & Incident Alert',
    subtitle: '4× Baseline spike with emergency flaring (Demo Simulation)',
    timeframe: 'September 10, 2026 (Demo Case)',
    detectionsCount: 48,
    avgFrpMw: 94.8,
    peakFrpMw: 114.6,
    persistence7d: 7,
    classificationConfidence: 0.93,
    statusLabel: 'CRITICAL WATCH — IMMEDIATE ATTENTION',
    operationalNarrative: 'Interactive demonstration scenario: Simulated detections surge to 48/week. Peak VIIRS detection records 114.6 MW FRP and 368.4K brightness. Sentinel-2 SWIR band confirms localized smoke plume over Flare Stack #3. Risk score reaches critical status.',
    shapHighlight: 'Demonstration SHAP features: Baseline deviation (+0.38), Night overpass ratio (+0.28), Petrochemical proximity (+0.22), Extreme FRP radiance (+0.19).',
    recommendedAction: 'Dispatch immediate regulatory inquiry / safety compliance audit to facility operators.'
  }
];

// Dynamically evaluate each step through the real Risk and Anomaly engines
export const HERO_DEMO_STEPS: DemoStep[] = RAW_HERO_STEPS.map((step) => {
  const baselineResult = calculateFacilityBaseline(NARMADA_BASELINE_HISTORY, step.detectionsCount);
  const riskAssessment = calculateEventRisk({
    thermalIntensity: step.avgFrpMw,
    baselineDeviation: baselineResult.deviationMultiple,
    facilityDistanceKm: NARMADA_DISTANCE_KM,
    persistence7d: step.persistence7d,
    classificationConfidence: step.classificationConfidence,
  });

  const formattedFRP = step.peakFrpMw
    ? `${step.avgFrpMw} MW (Peak ${step.peakFrpMw} MW)`
    : `${step.avgFrpMw} MW`;

  return {
    stepNumber: step.stepNumber,
    title: step.title,
    subtitle: step.subtitle,
    timeframe: step.timeframe,
    detectionsCount: step.detectionsCount,
    baselineDeviation: `${baselineResult.deviationMultiple}× Baseline`,
    avgFRP: formattedFRP,
    riskScore: riskAssessment.riskScore,
    riskLevel: riskAssessment.riskLevel,
    status: step.statusLabel,
    operationalNarrative: step.operationalNarrative,
    shapHighlight: step.shapHighlight,
    recommendedAction: step.recommendedAction,
  };
});

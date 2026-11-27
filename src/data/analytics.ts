import { KPISummary, ModelValidationReport } from '../types';

export const KPI_DATA: KPISummary = {
  totalEvents: 1284,
  highRiskCount: 42,
  criticalCount: 8,
  anomaliesCount: 67,
  facilitiesMonitored: 12,
  averageRiskScore: 38.4,
  riskTrend7d: 14.8, // +14.8% over past 7 days
  anomalyRate: 5.2 // 5.2% anomaly rate
};

export const TIME_SERIES_ACTIVITY = [
  { date: 'Aug 12', industrialFire: 3, gasFlare: 18, mining: 8, agriBurn: 12, wildfire: 1, avgRisk: 32 },
  { date: 'Aug 15', industrialFire: 2, gasFlare: 19, mining: 9, agriBurn: 15, wildfire: 0, avgRisk: 31 },
  { date: 'Aug 18', industrialFire: 4, gasFlare: 20, mining: 8, agriBurn: 14, wildfire: 2, avgRisk: 34 },
  { date: 'Aug 21', industrialFire: 3, gasFlare: 22, mining: 9, agriBurn: 11, wildfire: 1, avgRisk: 33 },
  { date: 'Aug 24', industrialFire: 5, gasFlare: 24, mining: 8, agriBurn: 8, wildfire: 1, avgRisk: 36 },
  { date: 'Aug 27', industrialFire: 4, gasFlare: 25, mining: 10, agriBurn: 7, wildfire: 0, avgRisk: 37 },
  { date: 'Aug 30', industrialFire: 7, gasFlare: 28, mining: 9, agriBurn: 6, wildfire: 3, avgRisk: 42 },
  { date: 'Sep 02', industrialFire: 8, gasFlare: 33, mining: 9, agriBurn: 5, wildfire: 2, avgRisk: 48 },
  { date: 'Sep 05', industrialFire: 11, gasFlare: 41, mining: 8, agriBurn: 4, wildfire: 4, avgRisk: 58 },
  { date: 'Sep 08', industrialFire: 14, gasFlare: 49, mining: 10, agriBurn: 5, wildfire: 3, avgRisk: 68 },
  { date: 'Sep 10', industrialFire: 18, gasFlare: 58, mining: 9, agriBurn: 4, wildfire: 2, avgRisk: 74 }
];

export const CLASSIFICATION_STATS = [
  { name: 'Gas Flare', count: 642, percentage: 50.0, color: '#3b82f6' },
  { name: 'Mining / Kilns', count: 268, percentage: 20.9, color: '#eab308' },
  { name: 'Agricultural Burning', count: 184, percentage: 14.3, color: '#22c55e' },
  { name: 'Industrial Fire', count: 138, percentage: 10.7, color: '#ef4444' },
  { name: 'Wildfire', count: 52, percentage: 4.1, color: '#ec4899' }
];

export const RISK_DISTRIBUTION = [
  { level: 'LOW (0–30)', count: 914, percentage: 71.2, color: '#22c55e' },
  { level: 'MODERATE (31–60)', count: 320, percentage: 24.9, color: '#f59e0b' },
  { level: 'HIGH (61–80)', count: 42, percentage: 3.3, color: '#f97316' },
  { level: 'CRITICAL (81–100)', count: 8, percentage: 0.6, color: '#dc2626' }
];

export const MODEL_VALIDATION_DATA: ModelValidationReport = {
  modelVersion: 'xgb-agnisense (Demo Placeholder)',
  trainedOn: 'Model not yet deployed (Simulation Placeholder)',
  sampleCount: 4280,
  overallAccuracy: 0.932,
  macroF1: 0.924,
  independentReviewStatus: 'VALIDATION_PENDING',
  classMetrics: [
    { className: 'GAS_FLARE', precision: 0.95, recall: 0.94, f1: 0.945, support: 1820 },
    { className: 'INDUSTRIAL_FIRE', precision: 0.89, recall: 0.91, f1: 0.900, support: 620 },
    { className: 'MINING', precision: 0.93, recall: 0.92, f1: 0.925, support: 840 },
    { className: 'AGRICULTURAL_BURNING', precision: 0.96, recall: 0.95, f1: 0.955, support: 710 },
    { className: 'WILDFIRE', precision: 0.91, recall: 0.90, f1: 0.905, support: 290 }
  ],
  confusionMatrix: {
    labels: ['INDUSTRIAL_FIRE', 'GAS_FLARE', 'MINING', 'AGRICULTURAL_BURNING', 'WILDFIRE'],
    matrix: [
      [564, 28, 14, 8, 6],
      [24, 1711, 48, 12, 25],
      [12, 38, 773, 10, 7],
      [6, 11, 8, 675, 10],
      [8, 14, 5, 2, 261]
    ]
  }
};

export const SYSTEM_DATA_SOURCES = [
  {
    name: 'NASA FIRMS (VIIRS 375m)',
    sourceType: 'Thermal Hotspot Detection Feed',
    cadence: '12h overpasses (SNPP, NOAA-20, NOAA-21)',
    status: 'DEMO DATA',
    lastSync: '—',
    recordsToday: 1284,
    latencyMs: null as number | null
  },
  {
    name: 'OpenStreetMap (OSM Overpass)',
    sourceType: 'Industrial Infrastructure & Facilities Context',
    cadence: 'PostGIS spatial join target',
    status: 'DEMO DATA',
    lastSync: '—',
    recordsToday: 18420,
    latencyMs: null as number | null
  },
  {
    name: 'ESA WorldCover (10m)',
    sourceType: 'Global Land Cover Context Grid',
    cadence: 'Static V200 release target',
    status: 'DEMO DATA',
    lastSync: '—',
    recordsToday: 1284,
    latencyMs: null as number | null
  },
  {
    name: 'Copernicus Sentinel-2',
    sourceType: 'Multispectral Optical/SWIR Context (NDVI / SWIR)',
    cadence: '5-day revisit optical verification',
    status: 'DEMO DATA',
    lastSync: '—',
    recordsToday: 412,
    latencyMs: null as number | null
  }
];

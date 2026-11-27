export type Classification = 
  | 'INDUSTRIAL_FIRE'
  | 'GAS_FLARE'
  | 'MINING'
  | 'AGRICULTURAL_BURNING'
  | 'WILDFIRE';

export type RiskLevel = 'LOW' | 'MODERATE' | 'HIGH' | 'CRITICAL';

export type FacilityType = 
  | 'REFINERY'
  | 'CHEMICAL_PLANT'
  | 'STEEL_MILL'
  | 'POWER_STATION'
  | 'MINING_SITE'
  | 'CEMENT_FACTORY'
  | 'PETROCHEMICAL_COMPLEX';

export interface SHAPFeature {
  name: string;
  label: string;
  value: string | number;
  impact: number; // positive increases probability of class, negative decreases
  direction: 'positive' | 'negative';
  description: string;
}

export interface RiskContributions {
  thermalIntensity: number;   // 0-100
  persistence: number;        // 0-100
  baselineDeviation: number;  // 0-100
  facilityProximity: number;  // 0-100
  spatialExpansion: number;   // 0-100
  satelliteEvidence: number;  // 0-100
  classifierConfidence: number; // 0-100
}

export interface DataSourceEvidence {
  firmsViirs: {
    status: 'AVAILABLE';
    frp: number;
    brightnessTi4: number;
    brightnessT31: number;
    satellite: 'SNPP' | 'NOAA-20' | 'NOAA-21';
    confidence: 'low' | 'nominal' | 'high';
    dayNight: 'D' | 'N';
  };
  osmInfrastructure: {
    status: 'IDENTIFIED' | 'NOT_IDENTIFIED';
    facilityName?: string;
    distanceKm?: number;
    facilityType?: string;
  };
  worldCover: {
    status: 'AVAILABLE';
    landCoverClass: string;
    code: number;
  };
  sentinel2: {
    status: 'AVAILABLE' | 'CLOUD_OBSCURED' | 'PENDING';
    ndvi?: number;
    opticalChange?: string;
    acquisitionDate?: string;
    cloudCoverPercent?: number;
  };
}

export interface ThermalEvent {
  id: string;
  sourceEventId: string;
  latitude: number;
  longitude: number;
  observedAt: string; // ISO 8601
  ingestedAt: string; // ISO 8601
  thermalIntensity: number; // FRP in MW
  brightnessTemperature: number; // Kelvin
  confidence: 'low' | 'nominal' | 'high';
  dayNight: 'D' | 'N';
  
  facilityId?: string;
  facilityName?: string;
  facilityDistanceKm?: number;
  
  landCover: string;
  ndvi?: number;
  
  persistence7d: number;
  persistence30d: number;
  persistence90d: number;
  dayNightRatio: number;
  
  classification: Classification;
  classificationConfidence: number; // 0.0 - 1.0
  
  isAnomaly: boolean;
  baselineValue: number;
  baselineDeviation: number; // e.g. 4.1x
  
  riskScore: number; // 0 - 100
  riskLevel: RiskLevel;
  
  shapFeatures: SHAPFeature[];
  riskContributions: RiskContributions;
  evidence: DataSourceEvidence;
}

export interface FacilityWeeklyHistory {
  week: string;
  date: string;
  detectionsCount: number;
  baselineCount: number;
  avgFRP: number;
  riskScore: number;
  isAnomaly: boolean;
}

export interface Facility {
  id: string;
  osmId: string;
  name: string;
  facilityType: FacilityType;
  latitude: number;
  longitude: number;
  district: string;
  state: string;
  currentRiskScore: number;
  currentRiskLevel: RiskLevel;
  baselineDetectionsPerWeek: number;
  currentDetectionsPerWeek: number;
  baselineDeviation: number;
  lastEventDate: string;
  totalEventsCount: number;
  primaryClassification: Classification;
  status: 'NORMAL' | 'ELEVATED' | 'ANOMALOUS' | 'CRITICAL_WATCH';
  history: FacilityWeeklyHistory[];
  description?: string;
}

export interface KPISummary {
  totalEvents: number;
  highRiskCount: number;
  criticalCount: number;
  anomaliesCount: number;
  facilitiesMonitored: number;
  averageRiskScore: number;
  riskTrend7d: number; // percentage change e.g. +14.2%
  anomalyRate: number; // percentage of events that are anomalies
}

export interface EventFilterState {
  searchQuery: string;
  riskLevels: RiskLevel[];
  classifications: Classification[];
  facilityId: string | 'ALL';
  anomalyOnly: boolean;
  timeRange: '24h' | '7d' | '30d' | '90d' | 'all';
  minRiskScore: number;
}

export interface MapLayerVisibility {
  thermalEvents: boolean;
  facilities: boolean;
  anomaliesOnly: boolean;
  heatDensity: boolean;
  satelliteContext: boolean;
}

export interface ValidationMetric {
  className: Classification;
  precision: number;
  recall: number;
  f1: number;
  support: number;
}

export interface ModelValidationReport {
  modelVersion: string;
  trainedOn: string;
  sampleCount: number;
  overallAccuracy: number;
  macroF1: number;
  independentReviewStatus: 'VALIDATION_PENDING' | 'VERIFIED_HELD_OUT';
  classMetrics: ValidationMetric[];
  confusionMatrix: {
    labels: Classification[];
    matrix: number[][];
  };
}

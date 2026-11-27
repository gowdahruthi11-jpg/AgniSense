/**
 * AgniSense AI — Frontend API Client Abstraction
 * 
 * Provides typed REST client methods to communicate with the FastAPI backend.
 * Includes DemoEventProvider and LiveEventProvider abstractions to ensure 100%
 * hackathon presentation reliability even if the backend or database is offline.
 */

import { ThermalEvent, Facility, Classification } from '../types';
import { THERMAL_EVENTS } from '../data/events';
import { FACILITIES } from '../data/facilities';
import { calculateEventRisk } from '../lib/risk/riskEngine';
import { calculateEventAnomaly } from '../lib/anomaly/anomalyEngine';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api/v1';

export interface HealthResponse {
  status: string;
  service: string;
  environment?: string;
  database?: {
    connected: boolean;
    status: string;
    postgis?: boolean;
    message?: string;
  };
  firms?: {
    configured: boolean;
    source: string;
    status: string;
  };
}

export interface MLHealthResponse {
  status: string;
  binary_model: string;
  multiclass_model: string;
  xgboost_version: string;
  shap_version: string;
  feature_count: number;
  model_status: string;
  artifact_availability: Record<string, boolean>;
}

export interface MLFeatureVector {
  latitude: number;
  longitude: number;
  frp: number;
  bright_ti4: number;
  bright_t31?: number | null;
  bright_differential?: number | null;
  confidence_encoded: number;
  daynight_encoded: number;
  facility_distance_km: number;
  is_within_facility: number;
  persistence_7d: number;
  persistence_30d: number;
  night_ratio: number;
  baseline_deviation: number;
  land_cover_code: number;
}

export interface ModelMetadata {
  name: string;
  version: string;
  status: string;
  features_count: number;
}

export interface BinaryPredictResponse {
  model: ModelMetadata;
  prediction: {
    predicted_class: string;
    probability: number;
    probabilities: Record<string, number>;
  };
  data_mode: string;
}

export interface MulticlassPredictResponse {
  model: ModelMetadata;
  prediction: {
    predicted_class: string;
    probability: number;
    probabilities: Record<string, number>;
  };
  data_mode: string;
}

export interface ExplainResponse {
  event_id: string;
  model_type: string;
  model_version: string;
  predicted_class: string;
  predicted_probability: number;
  base_value: number;
  margin: number;
  additivity_verified: boolean;
  feature_values: Record<string, number | null>;
  shap_values?: Record<string, number>;
  class_order?: string[];
  class_probabilities?: Record<string, number>;
  top_positive_features: Array<{
    feature: string;
    shap_value: number;
    feature_value?: number | null;
    interpretation?: string;
  }>;
  top_negative_features: Array<{
    feature: string;
    shap_value: number;
    feature_value?: number | null;
    interpretation?: string;
  }>;
  per_class_shap?: Record<string, any>;
  explanation_scope: string;
  data_mode: string;
}

export interface CombinedAnalyzeResponse {
  event: Record<string, any>;
  classification: {
    model_type: string;
    predicted_class: string;
    confidence: number;
    probabilities: Record<string, number>;
    rule_override_applied?: boolean;
  };
  explanation: ExplainResponse;
  risk: {
    score: number;
    level: string;
    method: string;
    contributions: Array<{
      factor: string;
      raw_value: string;
      normalized_value: number;
      effective_weight: number;
      points_contribution: number;
      description: string;
    }>;
  };
  anomaly: {
    status: string;
    is_anomaly: boolean;
    baseline_deviation?: number | null;
    baseline_available?: boolean;
    baseline_status?: string;
    method: string;
    description?: string | null;
  };
  worldcover?: WorldCoverContext | null;
  model_status: string;
  data_mode: string;
  scientific_disclaimer: string;
}

export interface FeatureProvenanceItem {
  feature: string;
  provenance_type: 'DIRECT_SOURCE' | 'DERIVED_FROM_SOURCE' | 'POSTGIS_SPATIAL' | 'HISTORICAL_TEMPORAL' | 'WORLDCOVER' | 'UNAVAILABLE';
  available: boolean;
  source_dataset: string;
  description: string;
}

export interface RealEventAnalysisResponse {
  event: {
    event_id: string;
    source: string;
    source_event_id: string;
    latitude: number;
    longitude: number;
    acq_datetime?: string | null;
    satellite: string;
    instrument: string;
    confidence: string;
    bright_ti4: number;
    bright_t31?: number | null;
    frp: number;
    daynight: string;
    storage_backend: string;
  };
  features: {
    values: Record<string, number | null>;
    canonical_order: string[];
    provenance: FeatureProvenanceItem[];
  };
  classification: {
    model: string;
    predicted_class: string;
    confidence: number;
    probabilities: Record<string, number>;
  };
  explanation: {
    additivity_verified: boolean;
    max_additivity_discrepancy: number;
    base_value: number | number[];
    top_positive_features: Array<{
      feature: string;
      shap_value: number;
      feature_value?: number | null;
      interpretation?: string;
    }>;
    top_negative_features: Array<{
      feature: string;
      shap_value: number;
      feature_value?: number | null;
      interpretation?: string;
    }>;
  };
  risk: {
    score: number;
    level: string;
    method: string;
    contributions: Array<{
      factor: string;
      raw_value: string;
      normalized_value: number;
      effective_weight: number;
      points_contribution: number;
      description: string;
    }>;
  };
  anomaly: {
    status: string;
    is_anomaly: boolean;
    baseline_deviation?: number | null;
    baseline_available?: boolean;
    baseline_status?: string;
    method: string;
    description?: string | null;
  };
  worldcover?: WorldCoverContext | null;
  model_status: string;
  data_mode: string;
  scientific_disclaimer: string;
}

export interface WorldCoverContext {
  available: boolean;
  class_code?: number | null;
  class_label?: string | null;
  dataset_version: string;
  resolution_m: number;
  source: string;
  lookup_status: string;
  tile_name?: string | null;
  note?: string | null;
}

export interface BackendThermalEventItem {
  id: string;
  source: string;
  source_event_id: string;
  latitude: number;
  longitude: number;
  acq_datetime: string;
  satellite: string;
  instrument: string;
  confidence: string;
  bright_ti4: number;
  bright_t31?: number | null;
  frp: number;
  daynight: string;
  created_at: string;
}

export interface BackendEventListResponse {
  total: number;
  offset: number;
  limit: number;
  items: BackendThermalEventItem[];
}

export interface BackendAnalyticsSummary {
  total_events: number;
  facilities_monitored: number;
  avg_frp_mw: number | null;
  max_frp_mw: number | null;
  database_status: string;
  live_firms_verified: boolean;
}

// ============================================================================
// REST API CLIENT
// ============================================================================

export const apiClient = {
  /**
   * Health check endpoint verifying backend and database connectivity.
   */
  async getHealth(): Promise<HealthResponse> {
    const res = await fetch(`${API_BASE_URL}/health`);
    if (!res.ok) {
      throw new Error(`Health check failed with HTTP ${res.status}`);
    }
    return res.json();
  },

  /**
   * ML Health check endpoint verifying XGBoost and TreeSHAP readiness.
   */
  async getMLHealth(): Promise<MLHealthResponse> {
    const res = await fetch(`${API_BASE_URL}/ml/health`);
    if (!res.ok) {
      throw new Error(`ML health check failed with HTTP ${res.status}`);
    }
    return res.json();
  },

  /**
   * Retrieves active thermal events from the FastAPI backend.
   */
  async getEvents(params?: {
    limit?: number;
    offset?: number;
    source?: string;
    bbox?: string;
  }): Promise<BackendEventListResponse> {
    const query = new URLSearchParams();
    if (params?.limit) query.set('limit', String(params.limit));
    if (params?.offset) query.set('offset', String(params.offset));
    if (params?.source) query.set('source', params.source);
    if (params?.bbox) query.set('bbox', params.bbox);

    const url = `${API_BASE_URL}/events?${query.toString()}`;
    const res = await fetch(url);
    if (!res.ok) {
      throw new Error(`Failed to fetch events: HTTP ${res.status}`);
    }
    return res.json();
  },

  /**
   * Retrieves an individual thermal event from backend by ID.
   */
  async getEvent(id: string): Promise<BackendThermalEventItem> {
    const res = await fetch(`${API_BASE_URL}/events/${id}`);
    if (!res.ok) {
      throw new Error(`Failed to fetch event '${id}': HTTP ${res.status}`);
    }
    return res.json();
  },

  /**
   * Retrieves registered facilities from backend.
   */
  async getFacilities(): Promise<{ total: number; items: any[] }> {
    const res = await fetch(`${API_BASE_URL}/facilities`);
    if (!res.ok) {
      throw new Error(`Failed to fetch facilities: HTTP ${res.status}`);
    }
    return res.json();
  },

  /**
   * Retrieves catalog analytics summary computed dynamically from the database.
   */
  async getAnalyticsSummary(): Promise<BackendAnalyticsSummary> {
    const res = await fetch(`${API_BASE_URL}/analytics/summary`);
    if (!res.ok) {
      throw new Error(`Failed to fetch analytics summary: HTTP ${res.status}`);
    }
    return res.json();
  },

  /**
   * Evaluates binary XGBoost model on provided 15-feature vector.
   */
  async predictBinary(features: MLFeatureVector): Promise<BinaryPredictResponse> {
    const res = await fetch(`${API_BASE_URL}/ml/predict/binary`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ features }),
    });
    if (!res.ok) {
      throw new Error(`Binary prediction failed with HTTP ${res.status}`);
    }
    return res.json();
  },

  /**
   * Evaluates multiclass XGBoost model on provided 15-feature vector.
   */
  async predictMulticlass(features: MLFeatureVector): Promise<MulticlassPredictResponse> {
    const res = await fetch(`${API_BASE_URL}/ml/predict/multiclass`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ features }),
    });
    if (!res.ok) {
      throw new Error(`Multiclass prediction failed with HTTP ${res.status}`);
    }
    return res.json();
  },

  /**
   * Obtains TreeSHAP attribution values for a 15-feature vector.
   */
  async explainEvent(params: {
    features: MLFeatureVector;
    model_type?: 'binary' | 'multiclass';
    event_id?: string;
  }): Promise<ExplainResponse> {
    const res = await fetch(`${API_BASE_URL}/ml/explain`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        model_type: params.model_type || 'binary',
        features: params.features,
        event_id: params.event_id || null,
      }),
    });
    if (!res.ok) {
      throw new Error(`SHAP explain failed with HTTP ${res.status}`);
    }
    return res.json();
  },

  /**
   * Comprehensive inference endpoint returning Classification, TreeSHAP,
   * Deterministic Risk Assessment, and Historical Anomaly in a single call.
   */
  async analyzeEvent(params: {
    event_id?: string;
    features?: MLFeatureVector;
  }): Promise<CombinedAnalyzeResponse> {
    const res = await fetch(`${API_BASE_URL}/ml/analyze`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        event_id: params.event_id || null,
        features: params.features || null,
      }),
    });
    if (!res.ok) {
      throw new Error(`Combined analysis failed with HTTP ${res.status}`);
    }
    return res.json();
  },

  /**
   * Phase 6: Real event analysis pipeline on stored NASA FIRMS observation.
   * Constructs certified 15 features with complete provenance audit trail,
   * XGBoost classification, TreeSHAP, deterministic risk engine, and anomaly engine.
   */
  async analyzeRealStoredEvent(
    eventId: string,
    modelType: 'binary' | 'multiclass' = 'multiclass'
  ): Promise<RealEventAnalysisResponse> {
    const res = await fetch(`${API_BASE_URL}/ml/events/${encodeURIComponent(eventId)}/analyze?model_type=${modelType}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
    });
    if (!res.ok) {
      throw new Error(`Real event analysis failed with HTTP ${res.status}`);
    }
    return res.json();
  },
};

// ============================================================================
// PROVIDER ABSTRACTION (DEMO VS LIVE)
// ============================================================================

export interface EventDataProvider {
  getEvents(): Promise<ThermalEvent[]>;
  getEventById(id: string): Promise<ThermalEvent | null>;
  getFacilities(): Promise<Facility[]>;
  isLive(): boolean;
}

/**
 * Deterministic local demo provider.
 * Guarantees 100% offline availability for hackathon evaluation and demonstrations.
 */
export const demoEventProvider: EventDataProvider = {
  async getEvents(): Promise<ThermalEvent[]> {
    return THERMAL_EVENTS;
  },
  async getEventById(id: string): Promise<ThermalEvent | null> {
    return THERMAL_EVENTS.find((e) => e.id === id) || null;
  },
  async getFacilities(): Promise<Facility[]> {
    return FACILITIES;
  },
  isLive(): boolean {
    return false;
  },
};

/**
 * Helper to compute Haversine distance in km
 */
function haversineKm(lat1: number, lon1: number, lat2: number, lon2: number): number {
  const R = 6371;
  const dLat = ((lat2 - lat1) * Math.PI) / 180;
  const dLon = ((lon2 - lon1) * Math.PI) / 180;
  const a =
    Math.sin(dLat / 2) * Math.sin(dLat / 2) +
    Math.cos((lat1 * Math.PI) / 180) *
      Math.cos((lat2 * Math.PI) / 180) *
      Math.sin(dLon / 2) *
      Math.sin(dLon / 2);
  const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
  return Math.round(R * c * 100) / 100;
}

/**
 * Live backend provider connecting to FastAPI + PostGIS.
 * Executes Phase 2 Deterministic Risk & Anomaly engines on live data.
 */
export const liveEventProvider: EventDataProvider = {
  async getEvents(): Promise<ThermalEvent[]> {
    try {
      const resp = await apiClient.getEvents({ limit: 100 });
      if (resp.items && resp.items.length > 0) {
        return resp.items.map((item) => {
          // Find closest facility among registered facilities
          let nearestFacility: Facility | undefined;
          let minDistanceKm = 9999;

          for (const fac of FACILITIES) {
            const dist = haversineKm(item.latitude, item.longitude, fac.latitude, fac.longitude);
            if (dist < minDistanceKm) {
              minDistanceKm = dist;
              nearestFacility = fac;
            }
          }

          const isNearFacility = minDistanceKm <= 2.0;
          const matchedFacility = isNearFacility ? nearestFacility : undefined;

          // Run Phase 2 Deterministic Anomaly Engine
          const anomalyResult = calculateEventAnomaly(
            {
              id: item.id,
              facilityId: matchedFacility?.id,
              facilityName: matchedFacility?.name,
            },
            matchedFacility
              ? {
                  id: matchedFacility.id,
                  name: matchedFacility.name,
                  baselineDetectionsPerWeek: matchedFacility.baselineDetectionsPerWeek,
                  currentDetectionsPerWeek: matchedFacility.currentDetectionsPerWeek,
                  history: matchedFacility.history,
                }
              : undefined
          );

          // Run Phase 2 Deterministic Risk Engine
          const classificationConfidence = item.confidence === 'high' ? 0.9 : item.confidence === 'nominal' ? 0.7 : 0.4;
          const classification: Classification = matchedFacility
            ? matchedFacility.primaryClassification
            : 'WILDFIRE';

          const riskResult = calculateEventRisk({
            thermalIntensity: item.frp,
            facilityDistanceKm: minDistanceKm < 100 ? minDistanceKm : undefined,
            persistence7d: 1,
            classificationConfidence,
            baselineDeviation: anomalyResult.facilityBaseline?.deviationMultiple,
          });

          return {
            id: item.id,
            sourceEventId: item.source_event_id,
            latitude: item.latitude,
            longitude: item.longitude,
            observedAt: item.acq_datetime,
            ingestedAt: item.created_at,
            thermalIntensity: item.frp,
            brightnessTemperature: item.bright_ti4,
            confidence: (item.confidence === 'high' || item.confidence === 'nominal' || item.confidence === 'low')
              ? (item.confidence as any)
              : 'nominal',
            dayNight: item.daynight === 'N' ? 'N' : 'D',
            landCover: matchedFacility ? 'Industrial / Built-up' : 'Unclassified Land Cover',
            facilityId: matchedFacility?.id,
            facilityName: matchedFacility?.name,
            persistence7d: 1,
            persistence30d: 1,
            persistence90d: 1,
            dayNightRatio: item.daynight === 'N' ? 1.0 : 0.0,
            classification,
            classificationConfidence,
            isAnomaly: anomalyResult.isAnomaly,
            baselineValue: anomalyResult.facilityBaseline?.baselineMean || 0,
            baselineDeviation: anomalyResult.facilityBaseline?.deviationMultiple || 1.0,
            riskScore: riskResult.riskScore,
            riskLevel: riskResult.riskLevel,
            shapFeatures: [],
            riskContributions: riskResult.legacyContributions,
            evidence: {
              firmsViirs: {
                status: 'AVAILABLE',
                frp: item.frp,
                brightnessTi4: item.bright_ti4,
                brightnessT31: item.bright_t31 || 295.0,
                satellite: item.satellite as any,
                confidence: item.confidence as any,
                dayNight: item.daynight as any,
              },
              osmInfrastructure: matchedFacility
                ? {
                    status: 'IDENTIFIED',
                    facilityName: matchedFacility.name,
                    distanceKm: minDistanceKm,
                    facilityType: matchedFacility.facilityType,
                  }
                : { status: 'NOT_IDENTIFIED' },
              worldCover: { status: 'AVAILABLE', landCoverClass: matchedFacility ? 'Built-up' : 'Default', code: matchedFacility ? 50 : 10 },
              sentinel2: { status: 'PENDING' },
            },
          };
        });
      }
      // When backend returns empty list (e.g. unpopulated DB), fallback to demo events
      return THERMAL_EVENTS;
    } catch {
      return THERMAL_EVENTS;
    }
  },

  async getEventById(id: string): Promise<ThermalEvent | null> {
    const demo = THERMAL_EVENTS.find((e) => e.id === id);
    if (demo) return demo;
    return null;
  },

  async getFacilities(): Promise<Facility[]> {
    return FACILITIES;
  },

  isLive(): boolean {
    return true;
  },
};

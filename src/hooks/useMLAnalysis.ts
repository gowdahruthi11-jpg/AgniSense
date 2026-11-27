import { useState, useEffect, useCallback } from 'react';
import { apiClient, CombinedAnalyzeResponse, MLFeatureVector, FeatureProvenanceItem } from '../services/api';
import { useDataMode } from '../app/providers/DataModeProvider';

// In-memory cache for event analyses across drawer opens
const analysisCache = new Map<string, { result: CombinedAnalyzeResponse; provenance: FeatureProvenanceItem[] | null }>();

export interface UseMLAnalysisResult {
  mlResult: CombinedAnalyzeResponse | null;
  mlLoading: boolean;
  mlError: string | null;
  isMLAvailable: boolean;
  provenance: FeatureProvenanceItem[] | null;
  refetch: () => Promise<void>;
}

export const useMLAnalysis = (
  eventId?: string,
  features?: MLFeatureVector
): UseMLAnalysisResult => {
  const { isMLOnline, dataMode } = useDataMode();
  const [mlResult, setMlResult] = useState<CombinedAnalyzeResponse | null>(() => {
    if (eventId && analysisCache.has(eventId)) {
      return analysisCache.get(eventId)!.result;
    }
    return null;
  });
  const [provenance, setProvenance] = useState<FeatureProvenanceItem[] | null>(() => {
    if (eventId && analysisCache.has(eventId)) {
      return analysisCache.get(eventId)!.provenance;
    }
    return null;
  });
  const [mlLoading, setMlLoading] = useState<boolean>(false);
  const [mlError, setMlError] = useState<string | null>(null);

  const fetchAnalysis = useCallback(async () => {
    if (!isMLOnline || (!eventId && !features)) {
      setMlResult(null);
      setProvenance(null);
      setMlLoading(false);
      setMlError(null);
      return;
    }

    if (eventId && analysisCache.has(eventId)) {
      const cached = analysisCache.get(eventId)!;
      setMlResult(cached.result);
      setProvenance(cached.provenance);
      setMlLoading(false);
      setMlError(null);
      return;
    }

    setMlLoading(true);
    setMlError(null);

    try {
      // If eventId looks like a real FIRMS stored event or in LIVE mode, try real pipeline first
      if (eventId && (eventId.startsWith('FIRMS_') || dataMode === 'LIVE')) {
        try {
          const realResp = await apiClient.analyzeRealStoredEvent(eventId, 'multiclass');
          const combinedMapped: CombinedAnalyzeResponse = {
            event: realResp.event,
            classification: {
              model_type: realResp.classification.model,
              predicted_class: realResp.classification.predicted_class,
              confidence: realResp.classification.confidence,
              probabilities: realResp.classification.probabilities,
            },
            explanation: {
              ...realResp.explanation,
              data_mode: realResp.data_mode,
              explanation_scope: 'LOCAL_INSTANCE',
            } as any,
            risk: realResp.risk,
            anomaly: realResp.anomaly,
            worldcover: realResp.worldcover,
            model_status: realResp.model_status,
            data_mode: realResp.data_mode,
            scientific_disclaimer: realResp.scientific_disclaimer,
          };
          analysisCache.set(eventId, { result: combinedMapped, provenance: realResp.features.provenance });
          setMlResult(combinedMapped);
          setProvenance(realResp.features.provenance);
          setMlError(null);
          return;
        } catch {
          // If real pipeline 404s (e.g. ad-hoc or unindexed ID), fall back to combined analysis
        }
      }

      const resp = await apiClient.analyzeEvent({
        event_id: eventId,
        features: features,
      });

      if (eventId) {
        analysisCache.set(eventId, { result: resp, provenance: null });
      }
      setMlResult(resp);
      setProvenance(null);
      setMlError(null);
    } catch (err: any) {
      setMlResult(null);
      setProvenance(null);
      setMlError(err?.message || 'ML analysis unavailable');
    } finally {
      setMlLoading(false);
    }
  }, [eventId, features, isMLOnline, dataMode]);

  useEffect(() => {
    fetchAnalysis();
  }, [fetchAnalysis]);

  return {
    mlResult,
    mlLoading,
    mlError,
    isMLAvailable: isMLOnline && mlResult !== null,
    provenance,
    refetch: fetchAnalysis,
  };
};

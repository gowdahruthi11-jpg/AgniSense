import React, { useMemo } from 'react';
import { ThermalEvent } from '../../types';
import { useMLAnalysis } from '../../hooks/useMLAnalysis';
import { MLFeatureVector } from '../../services/api';
import { useDataMode } from '../../app/providers/DataModeProvider';
import { RiskBadge } from '../ui/RiskBadge';
import { ClassificationBadge } from '../ui/ClassificationBadge';
import { RiskScoreGauge } from '../risk/RiskScoreGauge';
import { RiskContributionBars } from '../risk/RiskContributionBars';
import { ExplanationPanel } from './ExplanationPanel';
import { EvidenceList } from './EvidenceList';
import { 
  MapPin, 
  Clock, 
  AlertTriangle, 
  ArrowRight, 
  Loader2, 
  Sparkles, 
  Check 
} from 'lucide-react';
import { useNavigate } from 'react-router-dom';

interface HotspotIntelligencePanelProps {
  event: ThermalEvent | null;
  onOpenDrawer?: () => void;
}

export const HotspotIntelligencePanel: React.FC<HotspotIntelligencePanelProps> = ({
  event,
  onOpenDrawer
}) => {
  const navigate = useNavigate();
  const { isMLOnline } = useDataMode();

  // Construct 15-feature ML vector from event telemetry for live XGBoost & TreeSHAP
  const mlFeatures: MLFeatureVector | undefined = useMemo(() => {
    if (!event) return undefined;
    const t31 = event.evidence?.firmsViirs?.brightnessT31 || 295.0;
    const ti4 = event.brightnessTemperature || 350.0;
    const dist = event.facilityDistanceKm ?? 5.0;
    return {
      latitude: event.latitude,
      longitude: event.longitude,
      frp: event.thermalIntensity,
      bright_ti4: ti4,
      bright_t31: t31,
      bright_differential: Math.round((ti4 - t31) * 100) / 100,
      confidence_encoded: event.confidence === 'high' ? 2 : event.confidence === 'nominal' ? 1 : 0,
      daynight_encoded: event.dayNight === 'N' ? 1 : 0,
      facility_distance_km: dist,
      is_within_facility: dist <= 0.5 ? 1 : 0,
      persistence_7d: event.persistence7d ?? 1,
      persistence_30d: event.persistence30d ?? 1,
      night_ratio: event.dayNightRatio ?? (event.dayNight === 'N' ? 1.0 : 0.0),
      baseline_deviation: event.baselineDeviation ?? 1.0,
      land_cover_code: event.evidence?.worldCover?.code ?? 50,
    };
  }, [event]);

  // On-demand ML inference for the currently inspected event
  const { mlResult, mlLoading, isMLAvailable, provenance } = useMLAnalysis(event?.id, mlFeatures);

  if (!event) {
    return (
      <div
        className="gis-card"
        style={{
          height: '100%',
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          justifyContent: 'center',
          padding: '28px',
          textAlign: 'center',
          color: 'var(--text-muted)'
        }}
      >
        <MapPin size={38} color="#94a3b8" style={{ marginBottom: '12px' }} />
        <h4 style={{ fontSize: '14px', fontWeight: 700, color: 'var(--text-main)', marginBottom: '6px' }}>
          No Thermal Hotspot Selected
        </h4>
        <p style={{ fontSize: '12px', color: 'var(--text-secondary)', maxWidth: '260px', lineHeight: 1.5 }}>
          Select any active thermal marker on the GIS map or choose an incident from the table below to inspect real-time multi-source intelligence.
        </p>
      </div>
    );
  }

  // Model training & confidence resolution — never show fake confidence values
  const hasTrainedModel = isMLOnline || (event.classificationConfidence !== undefined && event.classificationConfidence > 0);
  const displayConfidence = hasTrainedModel && event.classificationConfidence
    ? `${Math.round(event.classificationConfidence * 100)}%`
    : 'Not available';
  const displayClassification = hasTrainedModel
    ? (event.classification || 'Other').replace(/_/g, ' ')
    : 'Model not trained';

  const pCount = event.persistence7d || event.persistence30d || 1;
  const persistenceLabel = pCount > 1 ? `${pCount} detections` : 'Isolated detection';

  const handleNavigateFacility = () => {
    if (event.facilityId) {
      navigate(`/facilities/${event.facilityId}`);
    }
  };

  return (
    <div
      className="gis-card"
      style={{
        height: '100%',
        display: 'flex',
        flexDirection: 'column',
        overflow: 'hidden',
        border: '1px solid var(--border-medium)',
        backgroundColor: 'var(--bg-surface)'
      }}
    >
      {/* 1. Panel Header */}
      <div
        className="gis-card-header"
        style={{
          padding: '12px 16px',
          backgroundColor: '#f8fafc',
          borderBottom: '1px solid var(--border-medium)'
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <MapPin size={16} color="var(--brand-primary)" />
          <span style={{ fontSize: '13px', fontWeight: 800, color: 'var(--text-main)', letterSpacing: '0.03em' }}>
            HOTSPOT DETAILS
          </span>
          <span style={{ fontSize: '11px', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)' }}>
            #{event.id}
          </span>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <RiskBadge level={event.riskLevel} score={event.riskScore} size="sm" />
          {onOpenDrawer && (
            <button
              onClick={onOpenDrawer}
              className="btn btn-secondary btn-sm"
              style={{ padding: '2px 8px', fontSize: '11px' }}
              title="Open full detail view"
            >
              Drawer
            </button>
          )}
        </div>
      </div>

      {/* 2. Scrollable Body containing ALL feature-rich sections */}
      <div
        style={{
          flex: 1,
          overflowY: 'auto',
          padding: '16px',
          display: 'flex',
          flexDirection: 'column',
          gap: '16px'
        }}
      >
        {/* Event Header Classification & Score Gauge */}
        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            backgroundColor: '#f8fafc',
            border: '1px solid var(--border-medium)',
            borderRadius: '10px',
            padding: '14px 16px'
          }}
        >
          <div>
            <div style={{ marginBottom: '6px', display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
              <ClassificationBadge
                classification={event.classification}
                confidence={event.classificationConfidence}
                showConfidence={hasTrainedModel}
              />
              {isMLAvailable && mlResult?.classification && (
                <span
                  style={{
                    fontSize: '10px',
                    fontWeight: 700,
                    backgroundColor: 'rgba(16, 185, 129, 0.12)',
                    border: '1px solid rgba(16, 185, 129, 0.3)',
                    color: '#059669',
                    padding: '2px 6px',
                    borderRadius: '4px',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '4px'
                  }}
                >
                  <Sparkles size={10} />
                  <span>XGBoost: {mlResult.classification.predicted_class}</span>
                </span>
              )}
            </div>

            <div style={{ fontSize: '15px', fontWeight: 800, color: 'var(--text-main)', marginBottom: '3px' }}>
              {event.facilityName || `${displayClassification} Hotspot`}
            </div>

            <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '11px', color: 'var(--text-muted)' }}>
              <Clock size={12} />
              <span>{new Date(event.observedAt).toLocaleString()}</span>
            </div>
          </div>

          <RiskScoreGauge score={event.riskScore} level={event.riskLevel} size={98} />
        </div>

        {mlLoading && (
          <div
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '8px',
              fontSize: '11.5px',
              color: 'var(--brand-primary)',
              padding: '8px 12px',
              backgroundColor: '#eff6ff',
              border: '1px solid #bfdbfe',
              borderRadius: '6px'
            }}
          >
            <Loader2 size={13} style={{ animation: 'spin 1s linear infinite' }} />
            <span>Evaluating live XGBoost inference & TreeSHAP...</span>
          </div>
        )}

        {/* Anomaly Alert Banner (if anomalous) */}
        {event.isAnomaly && (
          <div
            style={{
              backgroundColor: 'var(--risk-critical-bg)',
              border: '1px solid var(--risk-critical-border)',
              borderRadius: '8px',
              padding: '10px 12px',
              display: 'flex',
              alignItems: 'flex-start',
              gap: '9px'
            }}
          >
            <AlertTriangle size={16} color="var(--risk-critical)" style={{ flexShrink: 0, marginTop: '2px' }} />
            <div>
              <div style={{ fontSize: '12px', fontWeight: 700, color: 'var(--risk-critical)' }}>
                Thermal Anomaly Detected ({event.baselineDeviation}× Baseline Surge)
              </div>
              <div style={{ fontSize: '11px', color: 'var(--text-secondary)', marginTop: '2px', lineHeight: 1.4 }}>
                Activity exceeds facility weekly baseline of {event.baselineValue} detections/week. High likelihood of unannounced process flare or industrial incident.
              </div>
            </div>
          </div>
        )}

        {/* Spatial & Physical Metrics Grid */}
        <div
          style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(2, 1fr)',
            gap: '8px'
          }}
        >
          <div
            style={{
              padding: '10px 12px',
              backgroundColor: '#f8fafc',
              border: '1px solid var(--border-medium)',
              borderRadius: '8px'
            }}
          >
            <span style={{ fontSize: '10px', color: 'var(--text-muted)', textTransform: 'uppercase', fontWeight: 600 }}>
              Fire Radiative Power (FRP)
            </span>
            <div style={{ fontSize: '15px', fontWeight: 800, color: 'var(--brand-orange)', marginTop: '2px' }}>
              {event.thermalIntensity} MW
            </div>
            <span style={{ fontSize: '10.5px', color: 'var(--text-secondary)' }}>
              Brightness: {event.brightnessTemperature} K
            </span>
          </div>

          <div
            style={{
              padding: '10px 12px',
              backgroundColor: '#f8fafc',
              border: '1px solid var(--border-medium)',
              borderRadius: '8px'
            }}
          >
            <span style={{ fontSize: '10px', color: 'var(--text-muted)', textTransform: 'uppercase', fontWeight: 600 }}>
              Temporal Persistence
            </span>
            <div style={{ fontSize: '15px', fontWeight: 800, color: 'var(--brand-primary)', marginTop: '2px' }}>
              {persistenceLabel}
            </div>
            <span style={{ fontSize: '10.5px', color: 'var(--text-secondary)' }}>
              7d: {event.persistence7d ?? 1}d · 30d: {event.persistence30d ?? 1}d
            </span>
          </div>

          <div
            style={{
              padding: '10px 12px',
              backgroundColor: '#f8fafc',
              border: '1px solid var(--border-medium)',
              borderRadius: '8px'
            }}
          >
            <span style={{ fontSize: '10px', color: 'var(--text-muted)', textTransform: 'uppercase', fontWeight: 600 }}>
              Coordinates (WGS84)
            </span>
            <div style={{ fontSize: '12px', fontWeight: 700, color: 'var(--text-main)', marginTop: '3px', fontFamily: 'var(--font-mono)' }}>
              {event.latitude.toFixed(4)}°N, {event.longitude.toFixed(4)}°E
            </div>
            <span style={{ fontSize: '10.5px', color: 'var(--text-secondary)' }}>
              Overpass: {event.dayNight === 'N' ? 'Night (Desc)' : 'Day (Asc)'}
            </span>
          </div>

          <div
            style={{
              padding: '10px 12px',
              backgroundColor: '#f8fafc',
              border: '1px solid var(--border-medium)',
              borderRadius: '8px'
            }}
          >
            <span style={{ fontSize: '10px', color: 'var(--text-muted)', textTransform: 'uppercase', fontWeight: 600 }}>
              Nearest Facility
            </span>
            <div style={{ fontSize: '12px', fontWeight: 700, color: 'var(--text-main)', marginTop: '3px', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
              {event.facilityName || 'Unregistered Area'}
            </div>
            <span style={{ fontSize: '10.5px', color: 'var(--brand-primary)', fontWeight: 600 }}>
              {event.facilityDistanceKm !== undefined ? `${event.facilityDistanceKm} km distance` : 'No spatial match'}
            </span>
          </div>
        </div>

        {/* 3. PRESERVED: WHY THIS CLASSIFICATION? (Explainable Evidence Checklist) */}
        <div
          style={{
            border: '1px solid var(--border-medium)',
            borderRadius: '9px',
            padding: '12px 14px',
            backgroundColor: '#ffffff'
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '10px' }}>
            <span style={{ fontSize: '12px', fontWeight: 800, color: 'var(--text-main)', letterSpacing: '0.02em' }}>
              WHY THIS CLASSIFICATION?
            </span>
            <span style={{ fontSize: '10px', fontWeight: 700, color: 'var(--text-muted)' }}>
              CONFIDENCE: {displayConfidence}
            </span>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', fontSize: '11.5px' }}>
            {/* Thermal intensity */}
            <div style={{ display: 'flex', alignItems: 'flex-start', gap: '7px' }}>
              <Check size={14} color="#16a34a" style={{ flexShrink: 0, marginTop: '2px' }} />
              <div>
                <strong style={{ color: 'var(--text-main)' }}>Thermal intensity:</strong>{' '}
                <span style={{ color: 'var(--text-secondary)' }}>
                  {event.thermalIntensity >= 20
                    ? `High radiative output (${event.thermalIntensity} MW, ${event.brightnessTemperature} K) indicative of concentrated combustion.`
                    : `Moderate radiance (${event.thermalIntensity} MW) within standard thermal baseline.`}
                </span>
              </div>
            </div>

            {/* Persistence */}
            <div style={{ display: 'flex', alignItems: 'flex-start', gap: '7px' }}>
              <Check size={14} color="#16a34a" style={{ flexShrink: 0, marginTop: '2px' }} />
              <div>
                <strong style={{ color: 'var(--text-main)' }}>Persistence:</strong>{' '}
                <span style={{ color: 'var(--text-secondary)' }}>
                  {pCount > 1
                    ? `Observed across ${pCount} satellite overpasses over 30 days (consistent source).`
                    : 'Single isolated overpass observation.'}
                </span>
              </div>
            </div>

            {/* Industrial proximity */}
            <div style={{ display: 'flex', alignItems: 'flex-start', gap: '7px' }}>
              <Check size={14} color="#16a34a" style={{ flexShrink: 0, marginTop: '2px' }} />
              <div>
                <strong style={{ color: 'var(--text-main)' }}>Industrial proximity:</strong>{' '}
                <span style={{ color: 'var(--text-secondary)' }}>
                  {event.facilityDistanceKm !== undefined && event.facilityDistanceKm <= 5
                    ? `Located ${event.facilityDistanceKm} km from designated ${event.facilityName || 'industrial facility'}.`
                    : 'Outside immediate industrial perimeter buffer.'}
                </span>
              </div>
            </div>

            {/* Land-cover context */}
            <div style={{ display: 'flex', alignItems: 'flex-start', gap: '7px' }}>
              <Check size={14} color="#16a34a" style={{ flexShrink: 0, marginTop: '2px' }} />
              <div>
                <strong style={{ color: 'var(--text-main)' }}>Land-cover context:</strong>{' '}
                <span style={{ color: 'var(--text-secondary)' }}>
                  {event.landCover || 'ESA WorldCover: Built-up industrial/urban infrastructure.'}
                </span>
              </div>
            </div>

            {/* Satellite evidence */}
            <div style={{ display: 'flex', alignItems: 'flex-start', gap: '7px' }}>
              <Check size={14} color="#16a34a" style={{ flexShrink: 0, marginTop: '2px' }} />
              <div>
                <strong style={{ color: 'var(--text-main)' }}>Satellite evidence:</strong>{' '}
                <span style={{ color: 'var(--text-secondary)' }}>
                  VIIRS {event.evidence?.firmsViirs?.satellite || 'SNPP'} 375m active channel detection with confirmed radiative flux.
                </span>
              </div>
            </div>
          </div>
        </div>

        {/* 4. PRESERVED: RISK ASSESSMENT SECTION */}
        <div
          style={{
            border: '1px solid var(--border-medium)',
            borderRadius: '9px',
            padding: '12px 14px',
            backgroundColor: '#f8fafc'
          }}
        >
          <div style={{ marginBottom: '10px' }}>
            <span style={{ fontSize: '12px', fontWeight: 800, color: 'var(--text-main)', letterSpacing: '0.02em' }}>
              RISK ASSESSMENT FACTORS
            </span>
          </div>

          <RiskContributionBars contributions={event.riskContributions} />

          <div style={{ fontSize: '10px', color: 'var(--text-muted)', marginTop: '8px', lineHeight: 1.4 }}>
            Deterministic multi-factor score: Radiative Power + Persistence Recurrence + Facility Proximity + Baseline Deviation.
          </div>
        </div>

        {/* 5. PRESERVED: EXPLAINABLE AI (TreeSHAP Feature Attributions) */}
        <ExplanationPanel
          classification={event.classification}
          confidence={event.classificationConfidence}
          features={event.shapFeatures}
          liveExplanation={mlResult?.explanation}
          isLiveML={isMLAvailable}
          provenance={provenance}
          worldcover={mlResult?.worldcover}
        />

        {/* 6. PRESERVED: MULTI-SOURCE EVIDENCE */}
        <EvidenceList evidence={event.evidence} />

        {/* 7. Action: Jump to Facility Intelligence */}
        {event.facilityId && (
          <button
            onClick={handleNavigateFacility}
            className="btn btn-primary"
            style={{ width: '100%', padding: '10px', fontSize: '12.5px', fontWeight: 600 }}
          >
            <span>Inspect Full Facility History</span>
            <ArrowRight size={14} />
          </button>
        )}
      </div>
    </div>
  );
};

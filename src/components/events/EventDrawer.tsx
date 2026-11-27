import React, { useMemo, useState } from 'react';
import { Drawer } from '../ui/Drawer';
import { useFilters } from '../../app/providers/FilterProvider';
import { useEvents } from '../../hooks/useEvents';
import { useMLAnalysis } from '../../hooks/useMLAnalysis';
import { MLFeatureVector } from '../../services/api';
import { ClassificationBadge } from '../ui/ClassificationBadge';
import { RiskScoreGauge } from '../risk/RiskScoreGauge';
import { RiskContributionBars } from '../risk/RiskContributionBars';
import { ExplanationPanel } from './ExplanationPanel';
import { EvidenceList } from './EvidenceList';
import { ThermalReconViewer } from '../thermal/ThermalReconViewer';
import { AlertTriangle, Clock, ArrowRight, Sparkles, Loader2, Thermometer } from 'lucide-react';
import { useNavigate } from 'react-router-dom';

export const EventDrawer: React.FC = () => {
  const { isEventDrawerOpen, setIsEventDrawerOpen } = useFilters();
  const { selectedEvent } = useEvents();
  const navigate = useNavigate();

  // Construct 15-feature ML vector from event telemetry for live XGBoost & TreeSHAP
  const mlFeatures: MLFeatureVector | undefined = useMemo(() => {
    if (!selectedEvent) return undefined;
    const t31 = selectedEvent.evidence?.firmsViirs?.brightnessT31 || 295.0;
    const ti4 = selectedEvent.brightnessTemperature || 350.0;
    const dist = selectedEvent.facilityDistanceKm ?? 5.0;
    return {
      latitude: selectedEvent.latitude,
      longitude: selectedEvent.longitude,
      frp: selectedEvent.thermalIntensity,
      bright_ti4: ti4,
      bright_t31: t31,
      bright_differential: Math.round((ti4 - t31) * 100) / 100,
      confidence_encoded: selectedEvent.confidence === 'high' ? 2 : selectedEvent.confidence === 'nominal' ? 1 : 0,
      daynight_encoded: selectedEvent.dayNight === 'N' ? 1 : 0,
      facility_distance_km: dist,
      is_within_facility: dist <= 0.5 ? 1 : 0,
      persistence_7d: selectedEvent.persistence7d ?? 1,
      persistence_30d: selectedEvent.persistence30d ?? 1,
      night_ratio: selectedEvent.dayNightRatio ?? (selectedEvent.dayNight === 'N' ? 1.0 : 0.0),
      baseline_deviation: selectedEvent.baselineDeviation ?? 1.0,
      land_cover_code: selectedEvent.evidence?.worldCover?.code ?? 50,
    };
  }, [selectedEvent]);

  // On-demand ML inference for the currently inspected event
  const { mlResult, mlLoading, isMLAvailable, provenance } = useMLAnalysis(selectedEvent?.id, mlFeatures);

  const [thermalReconOpen, setThermalReconOpen] = useState(false);

  if (!selectedEvent) return null;

  const handleNavigateFacility = () => {
    if (selectedEvent.facilityId) {
      setIsEventDrawerOpen(false);
      navigate(`/facilities/${selectedEvent.facilityId}`);
    }
  };

  return (
    <>
    <Drawer
      isOpen={isEventDrawerOpen}
      onClose={() => setIsEventDrawerOpen(false)}
      title={
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <span style={{ fontFamily: 'var(--font-display)', fontSize: '11px', fontWeight: 600, letterSpacing: '0.08em', color: 'var(--brand-cyan-light)' }}>INCIDENT DOSSIER</span>
          <span style={{ fontSize: '9px', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)', background: 'rgba(0,0,0,0.2)', padding: '1px 5px', borderRadius: '2px' }}>
            #{selectedEvent.id.slice(0, 20)}
          </span>
        </div>
      }
      subtitle={`Source: ${selectedEvent.sourceEventId}`}
      width="500px"
    >
      {/* 1. Header Classification & Operational Risk */}
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          backgroundColor: 'var(--bg-elevated)',
          border: '1px solid var(--border-tactical)',
          borderRadius: '3px',
          padding: '14px',
          gap: '12px',
        }}
      >
        <div style={{ flex: 1, minWidth: 0 }}>
          <div style={{ marginBottom: '8px', display: 'flex', alignItems: 'center', gap: '6px', flexWrap: 'wrap' }}>
            <ClassificationBadge
              classification={selectedEvent.classification}
              confidence={selectedEvent.classificationConfidence}
              showConfidence
            />
            {isMLAvailable && mlResult?.classification && (
              <span
                style={{
                  fontSize: '9px',
                  fontWeight: 700,
                  backgroundColor: 'rgba(16, 185, 129, 0.12)',
                  border: '1px solid rgba(16, 185, 129, 0.3)',
                  color: '#34d399',
                  padding: '1px 5px',
                  borderRadius: '2px',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '4px',
                  letterSpacing: '0.04em',
                }}
              >
                <Sparkles size={9} />
                <span>ML: {mlResult.classification.predicted_class}</span>
              </span>
            )}
          </div>
          <div style={{ fontSize: '14px', fontWeight: 700, color: 'var(--text-main)', marginBottom: '4px', lineHeight: 1.2 }}>
            {selectedEvent.facilityName || `${selectedEvent.classification.replace(/_/g, ' ')} Hotspot`}
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '5px', fontSize: '10px', color: 'var(--text-muted)' }}>
            <Clock size={10} />
            <span style={{ fontFamily: 'var(--font-mono)' }}>{new Date(selectedEvent.observedAt).toISOString().replace('T', ' ').substring(0, 16)} UTC</span>
          </div>

          {/* Thermal Recon Button */}
          <button
            className="btn btn-thermal"
            style={{ marginTop: '10px', width: '100%', fontSize: '10px', fontWeight: 700, letterSpacing: '0.06em', padding: '5px' }}
            onClick={() => setThermalReconOpen(true)}
          >
            <Thermometer size={11} />
            OPEN THERMAL RECON VIEWER
          </button>
        </div>

        <RiskScoreGauge score={selectedEvent.riskScore} level={selectedEvent.riskLevel} size={95} />
      </div>

      {mlLoading && (
        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
            fontSize: '10px',
            color: '#67e8f9',
            padding: '7px 10px',
            backgroundColor: 'rgba(0,212,255,0.06)',
            border: '1px solid rgba(0,212,255,0.15)',
            borderRadius: '3px',
          }}
        >
          <Loader2 size={11} style={{ animation: 'spin 1s linear infinite' }} />
          <span>Evaluating live XGBoost inference & TreeSHAP...</span>
        </div>
      )}

      {/* 2. Anomaly Alert Banner */}
      {selectedEvent.isAnomaly && (
        <div
          style={{
            backgroundColor: 'rgba(245,158,11,0.06)',
            border: '1px solid rgba(245,158,11,0.25)',
            borderLeft: '3px solid #f59e0b',
            borderRadius: '3px',
            padding: '10px 12px',
            display: 'flex',
            alignItems: 'flex-start',
            gap: '8px',
          }}
        >
          <AlertTriangle size={14} style={{ color: '#f59e0b', flexShrink: 0, marginTop: '1px' }} />
          <div>
            <div style={{ fontSize: '11px', fontWeight: 700, color: '#fbbf24', letterSpacing: '0.04em' }}>
              THERMAL ANOMALY — {selectedEvent.baselineDeviation}× BASELINE
            </div>
            <div style={{ fontSize: '10px', color: 'var(--text-secondary)', marginTop: '3px', lineHeight: 1.4 }}>
              Activity significantly exceeds facility historical baseline of {selectedEvent.baselineValue} detections/week.
            </div>
          </div>
        </div>
      )}

      {/* 3. Spatial & Activity Metrics Grid */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '6px' }}>
        {[
          { label: 'FRP', value: `${selectedEvent.thermalIntensity} MW`, sub: `Brightness: ${selectedEvent.brightnessTemperature} K`, color: '#f97316' },
          { label: 'Persistence 7d', value: `${selectedEvent.persistence7d} det.`, sub: `30d: ${selectedEvent.persistence30d} · 90d: ${selectedEvent.persistence90d}`, color: '#0891b2' },
          { label: 'Night Ratio', value: `${Math.round(selectedEvent.dayNightRatio * 100)}% Night`, sub: 'Nighttime signature', color: '#8b5cf6' },
          { label: 'Coordinates', value: `${selectedEvent.latitude.toFixed(4)}°N`, sub: `${selectedEvent.longitude.toFixed(4)}°E`, color: '#22d3ee', mono: true },
        ].map(item => (
          <div
            key={item.label}
            style={{
              padding: '9px 11px',
              backgroundColor: 'rgba(0,0,0,0.2)',
              border: '1px solid var(--border-subtle)',
              borderRadius: '3px',
            }}
          >
            <div style={{ fontSize: '8px', color: 'var(--text-muted)', textTransform: 'uppercase', fontWeight: 700, letterSpacing: '0.08em' }}>
              {item.label}
            </div>
            <div style={{ fontSize: '14px', fontWeight: 700, color: item.color, marginTop: '2px', fontFamily: item.mono ? 'var(--font-mono)' : 'inherit', lineHeight: 1.2 }}>
              {item.value}
            </div>
            <div style={{ fontSize: '9px', color: 'var(--text-secondary)', marginTop: '2px', fontFamily: item.mono ? 'var(--font-mono)' : 'inherit' }}>
              {item.sub}
            </div>
          </div>
        ))}
      </div>

      {/* 4. Risk Factor Breakdown */}
      <div
        style={{
          padding: '12px',
          backgroundColor: 'var(--bg-elevated)',
          border: '1px solid var(--border-tactical)',
          borderRadius: '3px',
        }}
      >
        <RiskContributionBars contributions={selectedEvent.riskContributions} />
      </div>

      {/* 5. Explainable AI (SHAP Reasoning) */}
      <ExplanationPanel
        classification={selectedEvent.classification}
        confidence={selectedEvent.classificationConfidence}
        features={selectedEvent.shapFeatures}
        liveExplanation={mlResult?.explanation}
        isLiveML={isMLAvailable}
        provenance={provenance}
        worldcover={mlResult?.worldcover}
      />

      {/* 6. Multi-Source Evidence */}
      <EvidenceList evidence={selectedEvent.evidence} />

      {/* 7. Action: Jump to Facility Intelligence */}
      {selectedEvent.facilityId && (
        <button
          onClick={handleNavigateFacility}
          className="btn btn-primary"
          style={{ width: '100%', padding: '10px', fontSize: '11px', fontWeight: 700, letterSpacing: '0.04em' }}
        >
          <span>INVESTIGATE FACILITY HISTORY</span>
          <ArrowRight size={14} />
        </button>
      )}
    </Drawer>
    {thermalReconOpen && (
      <ThermalReconViewer
        event={selectedEvent}
        onClose={() => setThermalReconOpen(false)}
      />
    )}
    </>
  );
};

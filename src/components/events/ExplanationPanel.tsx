import React from 'react';
import { SHAPFeature, Classification } from '../../types';
import { ExplainResponse, FeatureProvenanceItem, WorldCoverContext } from '../../services/api';
import { Brain, ArrowUpRight, ArrowDownRight, Sparkles, Layers } from 'lucide-react';

interface ExplanationPanelProps {
  classification: Classification;
  confidence: number;
  features: SHAPFeature[];
  liveExplanation?: ExplainResponse | null;
  isLiveML?: boolean;
  provenance?: FeatureProvenanceItem[] | null;
  worldcover?: WorldCoverContext | null;
}

const FEATURE_LABELS: Record<string, string> = {
  bright_ti4: 'VIIRS I-4 Temperature (Kelvin)',
  bright_t31: 'VIIRS I-5 / M-13 Temperature (K)',
  bright_differential: 'Differential Temp (I4 - I5)',
  frp: 'Fire Radiative Power (MW)',
  facility_distance_km: 'Distance to Monitored Facility',
  daynight_encoded: 'Nighttime Satellite Overpass',
  confidence_encoded: 'NASA Detection Confidence',
  is_within_facility: 'Facility Proximity (<=0.5 km)',
  persistence_7d: '7-Day Pass Persistence',
  persistence_30d: '30-Day Pass Persistence',
  night_ratio: 'Historical Nighttime Ratio',
  baseline_deviation: 'Historical Baseline Surge Ratio',
  land_cover_code: 'ESA WorldCover Land Classification',
  latitude: 'Latitude Coordinate',
  longitude: 'Longitude Coordinate',
};

export const ExplanationPanel: React.FC<ExplanationPanelProps> = ({
  classification,
  confidence,
  features,
  liveExplanation,
  isLiveML = false,
  provenance = null,
  worldcover = null,
}) => {
  const getReadableClass = (c: string) => {
    switch (c) {
      case 'GAS_FLARE': return 'Gas Flare';
      case 'INDUSTRIAL_FIRE': return 'Industrial Fire';
      case 'MINING': return 'Mining / Kiln Operation';
      case 'AGRICULTURAL_BURNING': return 'Agricultural Crop Residue';
      case 'WILDFIRE': return 'Wildfire';
      default: return c.replace('_', ' ');
    }
  };

  const getProvenanceBadge = (tier?: string) => {
    switch (tier) {
      case 'DIRECT_SOURCE':
        return { label: 'DIRECT VIIRS', bg: '#eff6ff', text: '#1d4ed8', border: '#bfdbfe' };
      case 'DERIVED_FROM_SOURCE':
        return { label: 'DERIVED', bg: '#ecfeff', text: '#0e7490', border: '#a5f3fc' };
      case 'POSTGIS_SPATIAL':
        return { label: 'POSTGIS SPATIAL', bg: '#faf5ff', text: '#7e22ce', border: '#e9d5ff' };
      case 'HISTORICAL_TEMPORAL':
        return { label: 'HISTORICAL (t < T)', bg: '#fffbeb', text: '#b45309', border: '#fde68a' };
      case 'WORLDCOVER':
        return { label: 'ESA WORLDCOVER', bg: '#ecfdf5', text: '#047857', border: '#a7f3d0' };
      case 'UNAVAILABLE':
        return { label: 'UNAVAILABLE (NaN)', bg: '#f1f5f9', text: '#64748b', border: '#cbd5e1' };
      default:
        return null;
    }
  };

  // If live ML explanation is available from TreeSHAP
  if (isLiveML && liveExplanation) {
    const allLiveFeatures = [
      ...liveExplanation.top_positive_features.map((f) => ({
        ...f,
        direction: 'positive' as const,
      })),
      ...liveExplanation.top_negative_features.map((f) => ({
        ...f,
        direction: 'negative' as const,
      })),
    ];

    return (
      <div
        style={{
          backgroundColor: '#ffffff',
          border: '1px solid #bbf7d0',
          borderRadius: '10px',
          padding: '16px',
          boxShadow: '0 1px 3px rgba(15, 23, 42, 0.05)',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '10px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Sparkles size={16} style={{ color: '#059669' }} />
            <span style={{ fontSize: '13px', fontWeight: 700, color: 'var(--text-main)' }}>
              TreeSHAP Explanation · LIVE INFERENCE
            </span>
          </div>
          <span
            style={{
              fontSize: '11px',
              backgroundColor: '#ecfdf5',
              border: '1px solid #a7f3d0',
              color: '#047857',
              padding: '2px 8px',
              borderRadius: '4px',
              fontWeight: 700,
            }}
          >
            {Math.round((liveExplanation.predicted_probability || confidence) * 100)}% Probability
          </span>
        </div>

        <div
          style={{
            fontSize: '11px',
            color: '#065f46',
            backgroundColor: '#f0fdf4',
            border: '1px solid #bbf7d0',
            padding: '7px 10px',
            borderRadius: '6px',
            marginBottom: '12px',
            lineHeight: 1.4,
          }}
        >
          Exact TreeSHAP attributions from XGBoost ({liveExplanation.model_type}). Strictly separate from the 0–100 deterministic risk score.
        </div>

        <p style={{ fontSize: '12px', color: 'var(--text-secondary)', marginBottom: '14px', lineHeight: 1.4 }}>
          Why did XGBoost predict <strong style={{ color: 'var(--text-main)' }}>{getReadableClass(liveExplanation.predicted_class || classification)}</strong>?
          Top contributing feature attributions:
        </p>

        <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
          {allLiveFeatures.map((feat) => {
            const isPositive = feat.direction === 'positive';
            const label = FEATURE_LABELS[feat.feature] || feat.feature.replace(/_/g, ' ');
            const provItem = provenance?.find((p) => p.feature === feat.feature);
            const badge = provItem ? getProvenanceBadge(provItem.provenance_type) : null;

            return (
              <div
                key={feat.feature}
                style={{
                  backgroundColor: '#f8fafc',
                  border: `1px solid ${isPositive ? '#a7f3d0' : 'var(--border-medium)'}`,
                  borderRadius: '8px',
                  padding: '10px 12px',
                }}
              >
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '4px' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '6px', flexWrap: 'wrap' }}>
                    {isPositive ? (
                      <ArrowUpRight size={14} style={{ color: '#059669' }} />
                    ) : (
                      <ArrowDownRight size={14} style={{ color: '#64748b' }} />
                    )}
                    <span style={{ fontSize: '12px', fontWeight: 700, color: 'var(--text-main)' }}>
                      {label}
                    </span>
                    {badge && (
                      <span
                        style={{
                          fontSize: '9px',
                          fontWeight: 700,
                          padding: '1px 5px',
                          borderRadius: '3px',
                          backgroundColor: badge.bg,
                          color: badge.text,
                          border: `1px solid ${badge.border}`,
                          textTransform: 'uppercase',
                          letterSpacing: '0.04em',
                        }}
                      >
                        {badge.label}
                      </span>
                    )}
                  </div>
                  <span
                    style={{
                      fontSize: '11px',
                      fontFamily: 'var(--font-mono)',
                      color: isPositive ? '#059669' : 'var(--text-muted)',
                      fontWeight: 700,
                    }}
                  >
                    {isPositive ? `+${feat.shap_value.toFixed(3)}` : feat.shap_value.toFixed(3)}
                  </span>
                </div>

                <div style={{ fontSize: '11px', color: 'var(--text-secondary)', lineHeight: 1.35 }}>
                  {feat.interpretation ||
                    `Feature value: ${feat.feature_value != null ? feat.feature_value : 'N/A'}. ${isPositive ? 'Pushed prediction higher' : 'Pushed prediction lower'}.`}
                </div>
              </div>
            );
          })}
        </div>

        {/* Supporting Land-Cover Context */}
        {worldcover && (
          <div
            style={{
              marginTop: '14px',
              padding: '10px 12px',
              backgroundColor: '#f0fdf4',
              border: '1px solid #bbf7d0',
              borderRadius: '8px',
              display: 'flex',
              flexDirection: 'column',
              gap: '4px',
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                <Layers size={13} style={{ color: '#059669' }} />
                <span style={{ fontSize: '11px', fontWeight: 700, color: '#065f46', letterSpacing: '0.04em' }}>
                  ESA WORLDCOVER 10m (2021 v200)
                </span>
              </div>
              <span
                style={{
                  fontSize: '10px',
                  fontWeight: 700,
                  padding: '1px 6px',
                  borderRadius: '4px',
                  backgroundColor: worldcover.available ? '#dcfce7' : '#f1f5f9',
                  color: worldcover.available ? '#15803d' : '#64748b',
                  border: `1px solid ${worldcover.available ? '#86efac' : '#cbd5e1'}`,
                }}
              >
                {worldcover.available ? 'AVAILABLE' : 'UNAVAILABLE'}
              </span>
            </div>
            <div style={{ fontSize: '12px', color: 'var(--text-main)', fontWeight: 600 }}>
              {worldcover.available && worldcover.class_label
                ? `${worldcover.class_label} (Code ${worldcover.class_code})`
                : 'Surface land-cover raster data unavailable (native NaN processed)'}
            </div>
            <div style={{ fontSize: '10px', color: 'var(--text-muted)', lineHeight: 1.35 }}>
              Supporting land-cover surface context only; does not determine physical fire classification.
            </div>
          </div>
        )}
      </div>
    );
  }

  // Fallback / Demo rendering
  return (
    <div
      style={{
        backgroundColor: '#ffffff',
        border: '1px solid var(--border-medium)',
        borderRadius: '10px',
        padding: '16px',
        boxShadow: '0 1px 3px rgba(15, 23, 42, 0.05)',
      }}
    >
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '10px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Brain size={16} style={{ color: 'var(--brand-primary)' }} />
          <span style={{ fontSize: '13px', fontWeight: 700, color: 'var(--text-main)' }}>
            SHAP Explanation · DEMO
          </span>
        </div>
        <span
          style={{
            fontSize: '11px',
            backgroundColor: '#eff6ff',
            border: '1px solid #bfdbfe',
            color: '#1d4ed8',
            padding: '2px 8px',
            borderRadius: '4px',
            fontWeight: 700,
          }}
        >
          {Math.round(confidence * 100)}% Confidence
        </span>
      </div>

      <div style={{ fontSize: '11px', color: '#1e40af', backgroundColor: '#eff6ff', border: '1px solid #dbeafe', padding: '7px 10px', borderRadius: '6px', marginBottom: '12px', lineHeight: 1.4 }}>
        Feature impacts shown here are demonstration values. Live TreeSHAP explanations will be generated after model deployment.
      </div>

      <p style={{ fontSize: '12px', color: 'var(--text-secondary)', marginBottom: '14px', lineHeight: 1.4 }}>
        Why was this classified as <strong style={{ color: 'var(--text-main)' }}>{getReadableClass(classification)}</strong>?
        Demonstration feature impact breakdown:
      </p>

      <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
        {features.map((feat) => {
          const isPositive = feat.direction === 'positive';

          return (
            <div
              key={feat.name}
              style={{
                backgroundColor: '#f8fafc',
                border: `1px solid ${isPositive ? '#bfdbfe' : 'var(--border-medium)'}`,
                borderRadius: '8px',
                padding: '10px 12px',
              }}
            >
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '4px' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                  {isPositive ? (
                    <ArrowUpRight size={14} style={{ color: '#2563eb' }} />
                  ) : (
                    <ArrowDownRight size={14} style={{ color: '#64748b' }} />
                  )}
                  <span style={{ fontSize: '12px', fontWeight: 700, color: 'var(--text-main)' }}>
                    {feat.label}
                  </span>
                </div>
                <span
                  style={{
                    fontSize: '11px',
                    fontFamily: 'var(--font-mono)',
                    color: isPositive ? '#2563eb' : 'var(--text-muted)',
                    fontWeight: 700,
                  }}
                >
                  {isPositive ? `+${feat.impact.toFixed(2)}` : feat.impact.toFixed(2)}
                </span>
              </div>

              <div style={{ fontSize: '11px', color: 'var(--text-secondary)', lineHeight: 1.35 }}>
                {feat.description}
              </div>
            </div>
          );
        })}
      </div>

      {worldcover && (
        <div
          style={{
            marginTop: '14px',
            padding: '10px 12px',
            backgroundColor: '#f0fdf4',
            border: '1px solid #bbf7d0',
            borderRadius: '8px',
            display: 'flex',
            flexDirection: 'column',
            gap: '4px',
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
              <Layers size={13} style={{ color: '#059669' }} />
              <span style={{ fontSize: '11px', fontWeight: 700, color: '#065f46', letterSpacing: '0.04em' }}>
                ESA WORLDCOVER 10m (2021 v200)
              </span>
            </div>
            <span
              style={{
                fontSize: '10px',
                fontWeight: 700,
                padding: '1px 6px',
                borderRadius: '4px',
                backgroundColor: worldcover.available ? '#dcfce7' : '#f1f5f9',
                color: worldcover.available ? '#15803d' : '#64748b',
                border: `1px solid ${worldcover.available ? '#86efac' : '#cbd5e1'}`,
              }}
            >
              {worldcover.available ? 'AVAILABLE' : 'UNAVAILABLE'}
            </span>
          </div>
          <div style={{ fontSize: '12px', color: 'var(--text-main)', fontWeight: 600 }}>
            {worldcover.available && worldcover.class_label
              ? `${worldcover.class_label} (Code ${worldcover.class_code})`
              : 'Surface land-cover raster data unavailable'}
          </div>
          <div style={{ fontSize: '10px', color: 'var(--text-muted)', lineHeight: 1.35 }}>
            Supporting land-cover surface context only; does not determine physical fire classification.
          </div>
        </div>
      )}
    </div>
  );
};

import React from 'react';
import { RiskContributions } from '../../types';

interface RiskContributionBarsProps {
  contributions: RiskContributions;
}

export const RiskContributionBars: React.FC<RiskContributionBarsProps> = ({ contributions }) => {
  const safeContrib = contributions || ({} as Partial<RiskContributions>);
  const items = [
    { label: 'Baseline Deviation', rawVal: safeContrib.baselineDeviation, color: '#ef4444' },
    { label: 'Facility Proximity', rawVal: safeContrib.facilityProximity, color: '#38bdf8' },
    { label: 'Thermal Intensity (FRP)', rawVal: safeContrib.thermalIntensity, color: '#f97316' },
    { label: 'Temporal Persistence', rawVal: safeContrib.persistence, color: '#f59e0b' },
    { label: 'Classifier Confidence', rawVal: safeContrib.classifierConfidence, color: '#a855f7' },
    { label: 'Spatial Expansion', rawVal: safeContrib.spatialExpansion, color: '#ec4899' },
    { label: 'Satellite Evidence', rawVal: safeContrib.satelliteEvidence, color: '#10b981' },
  ].map((item) => ({
    ...item,
    value: typeof item.rawVal === 'number' && !isNaN(item.rawVal)
      ? Math.min(100, Math.max(0, Math.round(item.rawVal)))
      : 0,
  }));

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '9px' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <span style={{ fontSize: '12px', fontWeight: 600, color: 'var(--text-secondary)' }}>
          Risk Factor Breakdown
        </span>
        <span style={{ fontSize: '10px', color: 'var(--text-muted)' }}>Contribution Weight</span>
      </div>

      {items.map((item) => (
        <div key={item.label}>
          <div
            style={{
              display: 'flex',
              justifyContent: 'space-between',
              fontSize: '11px',
              color: 'var(--text-main)',
              marginBottom: '3px'
            }}
          >
            <span>{item.label}</span>
            <span style={{ fontWeight: 600, color: item.color }}>{item.value}%</span>
          </div>
          <div
            style={{
              width: '100%',
              height: '6px',
              backgroundColor: '#e2e8f0',
              borderRadius: '3px',
              overflow: 'hidden'
            }}
          >
            <div
              style={{
                width: `${item.value}%`,
                height: '100%',
                backgroundColor: item.color,
                borderRadius: '3px',
                transition: 'width 0.6s ease'
              }}
            />
          </div>
        </div>
      ))}
    </div>
  );
};

import React, { useState } from 'react';
import { useFacilities } from '../hooks/useFacilities';
import { RiskBadge } from '../components/ui/RiskBadge';
import { ClassificationBadge } from '../components/ui/ClassificationBadge';
import { Search, ArrowRight, MapPin } from 'lucide-react';
import { useNavigate } from 'react-router-dom';

export const FacilityList: React.FC = () => {
  const [search, setSearch] = useState('');
  const { facilities } = useFacilities(search);
  const navigate = useNavigate();

  return (
    <div
      style={{
        flex: 1,
        overflowY: 'auto',
        padding: '24px',
        display: 'flex',
        flexDirection: 'column',
        gap: '20px'
      }}
    >
      {/* Header & Facility Search */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '12px' }}>
        <div>
          <h2 style={{ fontSize: '20px', fontWeight: 800, color: '#fff' }}>
            Monitored Industrial Facilities
          </h2>
          <p style={{ fontSize: '12px', color: 'var(--text-muted)', marginTop: '2px' }}>
            OpenStreetMap enriched industrial sites with automated historical thermal baselines
          </p>
        </div>

        <div style={{ position: 'relative', width: '280px' }}>
          <Search size={14} style={{ position: 'absolute', left: '10px', top: '10px', color: 'var(--text-muted)' }} />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Filter facilities by name or district..."
            style={{
              width: '100%',
              backgroundColor: 'var(--bg-input)',
              border: '1px solid var(--border-medium)',
              borderRadius: '8px',
              padding: '7px 12px 7px 32px',
              color: '#fff',
              fontSize: '12px',
              outline: 'none'
            }}
          />
        </div>
      </div>

      {/* Facilities Grid */}
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fill, minmax(320px, 1fr))',
          gap: '16px'
        }}
      >
        {facilities.map((facility) => {
          const isCritical = facility.currentRiskLevel === 'CRITICAL';
          const isElevated = facility.baselineDeviation >= 2.0;

          return (
            <div
              key={facility.id}
              onClick={() => navigate(`/facilities/${facility.id}`)}
              className="glass-panel"
              style={{
                padding: '18px 20px',
                cursor: 'pointer',
                transition: 'all var(--trans-normal)',
                position: 'relative',
                display: 'flex',
                flexDirection: 'column',
                justifyContent: 'space-between'
              }}
              onMouseEnter={(e) => {
                e.currentTarget.style.transform = 'translateY(-3px)';
                e.currentTarget.style.borderColor = isCritical ? 'rgba(239, 68, 68, 0.6)' : 'var(--brand-primary)';
              }}
              onMouseLeave={(e) => {
                e.currentTarget.style.transform = 'translateY(0)';
                e.currentTarget.style.borderColor = 'var(--border-subtle)';
              }}
            >
              <div>
                <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', marginBottom: '8px' }}>
                  <span
                    style={{
                      fontSize: '10px',
                      fontWeight: 700,
                      color: '#38bdf8',
                      backgroundColor: 'rgba(56, 189, 248, 0.12)',
                      padding: '2px 7px',
                      borderRadius: '4px',
                      textTransform: 'uppercase'
                    }}
                  >
                    {facility.facilityType.replace('_', ' ')}
                  </span>
                  <RiskBadge level={facility.currentRiskLevel} score={facility.currentRiskScore} size="sm" />
                </div>

                <h3 style={{ fontSize: '15px', fontWeight: 700, color: '#fff', marginBottom: '4px' }}>
                  {facility.name}
                </h3>

                <div style={{ display: 'flex', alignItems: 'center', gap: '5px', fontSize: '11px', color: 'var(--text-muted)', marginBottom: '12px' }}>
                  <MapPin size={12} />
                  <span>{facility.district}, {facility.state}</span>
                </div>

                {/* Baseline vs Current Metric Strip */}
                <div
                  style={{
                    backgroundColor: 'rgba(10, 15, 28, 0.6)',
                    border: '1px solid var(--border-subtle)',
                    borderRadius: '8px',
                    padding: '10px 12px',
                    display: 'grid',
                    gridTemplateColumns: '1fr 1fr',
                    gap: '8px',
                    marginBottom: '12px'
                  }}
                >
                  <div>
                    <div style={{ fontSize: '10px', color: 'var(--text-muted)' }}>Historical Baseline</div>
                    <div style={{ fontSize: '14px', fontWeight: 600, color: '#fff', marginTop: '2px' }}>
                      {facility.baselineDetectionsPerWeek} <span style={{ fontSize: '10px', color: 'var(--text-muted)' }}>det/wk</span>
                    </div>
                  </div>
                  <div>
                    <div style={{ fontSize: '10px', color: 'var(--text-muted)' }}>Current Activity</div>
                    <div style={{ fontSize: '14px', fontWeight: 700, color: isElevated ? '#ef4444' : '#fff', marginTop: '2px' }}>
                      {facility.currentDetectionsPerWeek} <span style={{ fontSize: '10px', color: isElevated ? '#f87171' : 'var(--text-muted)' }}>({facility.baselineDeviation}×)</span>
                    </div>
                  </div>
                </div>
              </div>

              <div
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  paddingTop: '10px',
                  borderTop: '1px solid var(--border-subtle)',
                  fontSize: '11px'
                }}
              >
                <ClassificationBadge classification={facility.primaryClassification} />
                <span style={{ color: 'var(--text-secondary)', display: 'flex', alignItems: 'center', gap: '3px', fontWeight: 500 }}>
                  Inspect Baseline <ArrowRight size={12} />
                </span>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};

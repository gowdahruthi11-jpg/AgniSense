import React from 'react';
import { useFilters } from '../../app/providers/FilterProvider';
import { RiskLevel, Classification } from '../../types';
import { FACILITIES } from '../../data/facilities';
import { Filter, RotateCcw } from 'lucide-react';

export const FilterBar: React.FC = () => {
  const { filters, setFilters, resetFilters } = useFilters();

  const handleRiskToggle = (level: RiskLevel) => {
    setFilters(prev => {
      const exists = prev.riskLevels.includes(level);
      return {
        ...prev,
        riskLevels: exists
          ? prev.riskLevels.filter(r => r !== level)
          : [...prev.riskLevels, level]
      };
    });
  };

  const handleClassificationToggle = (cls: Classification) => {
    setFilters(prev => {
      const exists = prev.classifications.includes(cls);
      return {
        ...prev,
        classifications: exists
          ? prev.classifications.filter(c => c !== cls)
          : [...prev.classifications, cls]
      };
    });
  };

  const handleFacilityChange = (e: React.ChangeEvent<HTMLSelectElement>) => {
    setFilters(prev => ({
      ...prev,
      facilityId: e.target.value
    }));
  };

  const hasActiveFilters = 
    filters.riskLevels.length > 0 ||
    filters.classifications.length > 0 ||
    filters.facilityId !== 'ALL' ||
    filters.anomalyOnly ||
    filters.searchQuery !== '';

  const riskLevels: RiskLevel[] = ['CRITICAL', 'HIGH', 'MODERATE', 'LOW'];

  const classifications: { id: Classification; label: string }[] = [
    { id: 'GAS_FLARE', label: 'Gas Flare' },
    { id: 'INDUSTRIAL_FIRE', label: 'Industrial Fire' },
    { id: 'MINING', label: 'Mining / Kiln' },
    { id: 'AGRICULTURAL_BURNING', label: 'Agricultural Burn' },
    { id: 'WILDFIRE', label: 'Wildfire' },
  ];

  return (
    <div
      style={{
        display: 'flex',
        alignItems: 'center',
        flexWrap: 'wrap',
        gap: '10px',
        padding: '12px 18px',
        backgroundColor: 'var(--bg-surface)',
        borderBottom: '1px solid var(--border-subtle)',
        zIndex: 20
      }}
    >
      <div style={{ display: 'flex', alignItems: 'center', gap: '6px', color: 'var(--text-secondary)', fontSize: '12px', fontWeight: 600 }}>
        <Filter size={14} />
        <span>FILTERS:</span>
      </div>

      {/* Risk Level Pills */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
        {riskLevels.map((lvl) => {
          const isSelected = filters.riskLevels.includes(lvl);
          const colors = {
            CRITICAL: { bg: 'rgba(239, 68, 68, 0.25)', border: 'rgba(239, 68, 68, 0.6)', text: '#fca5a5' },
            HIGH: { bg: 'rgba(249, 115, 22, 0.25)', border: 'rgba(249, 115, 22, 0.6)', text: '#fdba74' },
            MODERATE: { bg: 'rgba(245, 158, 11, 0.25)', border: 'rgba(245, 158, 11, 0.6)', text: '#fcd34d' },
            LOW: { bg: 'rgba(16, 185, 129, 0.25)', border: 'rgba(16, 185, 129, 0.6)', text: '#6ee7b7' },
          }[lvl];

          return (
            <button
              key={lvl}
              onClick={() => handleRiskToggle(lvl)}
              style={{
                fontSize: '11px',
                fontWeight: 600,
                padding: '4px 9px',
                borderRadius: '6px',
                cursor: 'pointer',
                border: `1px solid ${isSelected ? colors.border : 'var(--border-subtle)'}`,
                backgroundColor: isSelected ? colors.bg : 'rgba(255, 255, 255, 0.04)',
                color: isSelected ? colors.text : 'var(--text-secondary)',
                transition: 'all var(--trans-fast)'
              }}
            >
              {lvl}
            </button>
          );
        })}
      </div>

      <div style={{ width: '1px', height: '20px', backgroundColor: 'var(--border-subtle)', margin: '0 4px' }} />

      {/* Classification Filters */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
        {classifications.map((c) => {
          const isSelected = filters.classifications.includes(c.id);
          return (
            <button
              key={c.id}
              onClick={() => handleClassificationToggle(c.id)}
              style={{
                fontSize: '11px',
                fontWeight: 500,
                padding: '4px 9px',
                borderRadius: '6px',
                cursor: 'pointer',
                border: `1px solid ${isSelected ? 'var(--brand-primary)' : 'var(--border-subtle)'}`,
                backgroundColor: isSelected ? 'var(--brand-primary-glow)' : 'rgba(255, 255, 255, 0.04)',
                color: isSelected ? '#fff' : 'var(--text-secondary)',
                transition: 'all var(--trans-fast)'
              }}
            >
              {c.label}
            </button>
          );
        })}
      </div>

      <div style={{ width: '1px', height: '20px', backgroundColor: 'var(--border-subtle)', margin: '0 4px' }} />

      {/* Facility Select Dropdown */}
      <select
        value={filters.facilityId}
        onChange={handleFacilityChange}
        style={{
          backgroundColor: 'var(--bg-input)',
          border: '1px solid var(--border-medium)',
          borderRadius: '6px',
          color: 'var(--text-main)',
          fontSize: '12px',
          padding: '4px 10px',
          outline: 'none',
          cursor: 'pointer'
        }}
      >
        <option value="ALL">All Facilities (12)</option>
        {FACILITIES.map(f => (
          <option key={f.id} value={f.id}>{f.name} ({f.district})</option>
        ))}
      </select>

      {/* Anomaly Only Toggle */}
      <label
        style={{
          display: 'flex',
          alignItems: 'center',
          gap: '6px',
          fontSize: '12px',
          fontWeight: 600,
          color: filters.anomalyOnly ? '#f87171' : 'var(--text-secondary)',
          cursor: 'pointer',
          backgroundColor: filters.anomalyOnly ? 'rgba(239, 68, 68, 0.15)' : 'rgba(255, 255, 255, 0.04)',
          border: `1px solid ${filters.anomalyOnly ? 'rgba(239, 68, 68, 0.4)' : 'var(--border-subtle)'}`,
          padding: '4px 10px',
          borderRadius: '6px',
          userSelect: 'none'
        }}
      >
        <input
          type="checkbox"
          checked={filters.anomalyOnly}
          onChange={(e) => setFilters(prev => ({ ...prev, anomalyOnly: e.target.checked }))}
          style={{ accentColor: '#ef4444' }}
        />
        <span>Anomalies Only</span>
      </label>

      {/* Reset Filter Button */}
      {hasActiveFilters && (
        <button
          onClick={resetFilters}
          className="btn btn-secondary btn-sm"
          style={{ marginLeft: 'auto', fontSize: '11px', padding: '3px 8px' }}
        >
          <RotateCcw size={12} />
          <span>Reset</span>
        </button>
      )}
    </div>
  );
};

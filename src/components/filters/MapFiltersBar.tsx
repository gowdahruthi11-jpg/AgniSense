import React from 'react';
import { useFilters } from '../../app/providers/FilterProvider';
import { Classification } from '../../types';
import { Filter, RotateCcw } from 'lucide-react';

export const MapFiltersBar: React.FC = () => {
  const { filters, setFilters, resetFilters } = useFilters();

  const handleClassificationChange = (val: string) => {
    if (val === 'ALL') {
      setFilters(prev => ({ ...prev, classifications: [] }));
    } else {
      setFilters(prev => ({ ...prev, classifications: [val as Classification] }));
    }
  };

  const handleRiskChange = (val: string) => {
    if (val === 'ALL') {
      setFilters(prev => ({ ...prev, riskLevels: [] }));
    } else if (val === 'HIGH') {
      setFilters(prev => ({ ...prev, riskLevels: ['CRITICAL', 'HIGH'] }));
    } else if (val === 'MEDIUM') {
      setFilters(prev => ({ ...prev, riskLevels: ['MODERATE'] }));
    } else if (val === 'LOW') {
      setFilters(prev => ({ ...prev, riskLevels: ['LOW'] }));
    }
  };

  const handlePersistenceChange = (val: 'ALL' | 'ISOLATED' | 'PERSISTENT') => {
    setFilters(prev => ({ ...prev, persistence: val }));
  };

  const currentClassification = filters.classifications.length > 0 ? filters.classifications[0] : 'ALL';
  const currentRisk = filters.riskLevels.includes('HIGH') || filters.riskLevels.includes('CRITICAL')
    ? 'HIGH'
    : filters.riskLevels.includes('MODERATE')
      ? 'MEDIUM'
      : filters.riskLevels.includes('LOW')
        ? 'LOW'
        : 'ALL';
  const currentPersistence = (filters as any).persistence || 'ALL';

  return (
    <div
      style={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        flexWrap: 'wrap',
        gap: '8px',
        backgroundColor: '#ffffff',
        border: '1px solid var(--border-medium)',
        borderRadius: '8px',
        padding: '8px 14px',
        boxShadow: 'var(--shadow-sm)'
      }}
    >
      <div style={{ display: 'flex', alignItems: 'center', gap: '14px', flexWrap: 'wrap' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '5px', fontSize: '11px', fontWeight: 700, color: 'var(--text-main)' }}>
          <Filter size={13} color="var(--brand-primary)" />
          <span>MAP FILTERS:</span>
        </div>

        {/* Date Range Filter */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '5px', fontSize: '11.5px' }}>
          <span style={{ color: 'var(--text-muted)', fontWeight: 600 }}>Date:</span>
          <select
            value={filters.timeRange}
            onChange={(e) => setFilters(prev => ({ ...prev, timeRange: e.target.value as any }))}
            className="gis-input"
            style={{ padding: '3px 8px', height: '28px', fontSize: '11.5px' }}
          >
            <option value="all">All Dates</option>
            <option value="24h">Past 24 Hours</option>
            <option value="7d">Past 7 Days</option>
            <option value="30d">Past 30 Days</option>
          </select>
        </div>

        {/* Classification Filter */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '5px', fontSize: '11.5px' }}>
          <span style={{ color: 'var(--text-muted)', fontWeight: 600 }}>Classification:</span>
          <select
            value={currentClassification}
            onChange={(e) => handleClassificationChange(e.target.value)}
            className="gis-input"
            style={{ padding: '3px 8px', height: '28px', fontSize: '11.5px' }}
          >
            <option value="ALL">All Sources</option>
            <option value="INDUSTRIAL_FIRE">Industrial Fire</option>
            <option value="GAS_FLARE">Gas Flare</option>
            <option value="WILDFIRE">Wildfire</option>
            <option value="AGRICULTURAL_BURNING">Agricultural Burning</option>
            <option value="MINING">Mining / Industrial Heat</option>
          </select>
        </div>

        {/* Risk Filter */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '5px', fontSize: '11.5px' }}>
          <span style={{ color: 'var(--text-muted)', fontWeight: 600 }}>Risk:</span>
          <select
            value={currentRisk}
            onChange={(e) => handleRiskChange(e.target.value)}
            className="gis-input"
            style={{ padding: '3px 8px', height: '28px', fontSize: '11.5px' }}
          >
            <option value="ALL">All Risk Levels</option>
            <option value="HIGH">High Risk (🔴)</option>
            <option value="MEDIUM">Medium Risk (🟠)</option>
            <option value="LOW">Low Risk (🟢)</option>
          </select>
        </div>

        {/* Persistence Filter */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '5px', fontSize: '11.5px' }}>
          <span style={{ color: 'var(--text-muted)', fontWeight: 600 }}>Persistence:</span>
          <select
            value={currentPersistence}
            onChange={(e) => handlePersistenceChange(e.target.value as any)}
            className="gis-input"
            style={{ padding: '3px 8px', height: '28px', fontSize: '11.5px' }}
          >
            <option value="ALL">All Persistence</option>
            <option value="ISOLATED">Isolated (1 overpass)</option>
            <option value="PERSISTENT">Persistent (&gt;1 overpass)</option>
          </select>
        </div>
      </div>

      <button
        onClick={resetFilters}
        className="btn btn-secondary btn-sm"
        style={{ padding: '3px 8px', height: '28px', fontSize: '11px', color: 'var(--text-muted)' }}
        title="Reset all filters"
      >
        <RotateCcw size={11} />
        <span>Reset</span>
      </button>
    </div>
  );
};

import React, { useState } from 'react';
import { FilterBar } from '../components/filters/FilterBar';
import { useEvents } from '../hooks/useEvents';
import { useFilters } from '../app/providers/FilterProvider';
import { RiskBadge } from '../components/ui/RiskBadge';
import { ClassificationBadge } from '../components/ui/ClassificationBadge';
import { EmptyState } from '../components/ui/EmptyState';
import { AlertTriangle, ArrowUpDown, ChevronRight, Download } from 'lucide-react';
import { ThermalEvent } from '../types';

export const EventList: React.FC = () => {
  const { events, totalCount, filteredCount } = useEvents();
  const { setSelectedEventId, setIsEventDrawerOpen, resetFilters } = useFilters();
  const [sortField, setSortField] = useState<keyof ThermalEvent>('riskScore');
  const [sortAsc, setSortAsc] = useState(false);

  const handleSort = (field: keyof ThermalEvent) => {
    if (sortField === field) {
      setSortAsc(!sortAsc);
    } else {
      setSortField(field);
      setSortAsc(false);
    }
  };

  const sortedEvents = [...events].sort((a, b) => {
    let aVal = a[sortField];
    let bVal = b[sortField];
    if (aVal === undefined) aVal = 0;
    if (bVal === undefined) bVal = 0;

    if (aVal < bVal) return sortAsc ? -1 : 1;
    if (aVal > bVal) return sortAsc ? 1 : -1;
    return 0;
  });

  const handleRowClick = (eventId: string) => {
    setSelectedEventId(eventId);
    setIsEventDrawerOpen(true);
  };

  const handleExportJSON = () => {
    const dataStr = "data:text/json;charset=utf-8," + encodeURIComponent(JSON.stringify(events, null, 2));
    const downloadAnchor = document.createElement('a');
    downloadAnchor.setAttribute("href", dataStr);
    downloadAnchor.setAttribute("download", `agnisense_thermal_events_${new Date().toISOString().slice(0, 10)}.json`);
    document.body.appendChild(downloadAnchor);
    downloadAnchor.click();
    downloadAnchor.remove();
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%', width: '100%', overflow: 'hidden' }}>
      <FilterBar />

      {/* Action Header */}
      <div
        style={{
          padding: '16px 24px',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          borderBottom: '1px solid var(--border-subtle)',
          backgroundColor: 'rgba(15, 23, 42, 0.4)'
        }}
      >
        <div>
          <h2 style={{ fontSize: '18px', fontWeight: 800, color: '#fff' }}>
            Thermal Event Catalog
          </h2>
          <div style={{ fontSize: '12px', color: 'var(--text-muted)', marginTop: '2px' }}>
            Showing <strong style={{ color: '#fff' }}>{filteredCount}</strong> of <strong>{totalCount}</strong> prioritized thermal detections
          </div>
        </div>

        <button
          onClick={handleExportJSON}
          className="btn btn-secondary btn-sm"
          style={{ fontSize: '12px', display: 'flex', alignItems: 'center', gap: '6px' }}
        >
          <Download size={13} />
          <span>Export GeoJSON / Records</span>
        </button>
      </div>

      {/* Table Area */}
      <div style={{ flex: 1, overflowY: 'auto', padding: '20px 24px' }}>
        {sortedEvents.length === 0 ? (
          <EmptyState onAction={resetFilters} />
        ) : (
          <div className="glass-panel" style={{ overflow: 'hidden' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '13px' }}>
              <thead>
                <tr
                  style={{
                    borderBottom: '1px solid var(--border-medium)',
                    backgroundColor: 'rgba(15, 23, 42, 0.8)',
                    color: 'var(--text-muted)',
                    fontSize: '11px',
                    textTransform: 'uppercase',
                    letterSpacing: '0.05em'
                  }}
                >
                  <th
                    style={{ padding: '12px 14px', cursor: 'pointer' }}
                    onClick={() => handleSort('id')}
                  >
                    <div style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
                      <span>Event ID</span>
                      <ArrowUpDown size={12} />
                    </div>
                  </th>
                  <th style={{ padding: '12px 14px' }}>Classification</th>
                  <th style={{ padding: '12px 14px' }}>Facility / Spatial Join</th>
                  <th
                    style={{ padding: '12px 14px', cursor: 'pointer' }}
                    onClick={() => handleSort('thermalIntensity')}
                  >
                    <div style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
                      <span>Radiance (FRP)</span>
                      <ArrowUpDown size={12} />
                    </div>
                  </th>
                  <th style={{ padding: '12px 14px' }}>Land Cover</th>
                  <th style={{ padding: '12px 14px' }}>Overpass</th>
                  <th
                    style={{ padding: '12px 14px', cursor: 'pointer' }}
                    onClick={() => handleSort('baselineDeviation')}
                  >
                    <div style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
                      <span>Baseline Anomaly</span>
                      <ArrowUpDown size={12} />
                    </div>
                  </th>
                  <th
                    style={{ padding: '12px 14px', cursor: 'pointer' }}
                    onClick={() => handleSort('riskScore')}
                  >
                    <div style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
                      <span>Risk Score</span>
                      <ArrowUpDown size={12} />
                    </div>
                  </th>
                  <th style={{ padding: '12px 14px', textAlign: 'right' }}>Actions</th>
                </tr>
              </thead>
              <tbody>
                {sortedEvents.map((evt) => (
                  <tr
                    key={evt.id}
                    onClick={() => handleRowClick(evt.id)}
                    style={{
                      borderBottom: '1px solid var(--border-subtle)',
                      cursor: 'pointer',
                      transition: 'background var(--trans-fast)'
                    }}
                    onMouseEnter={(e) => (e.currentTarget.style.backgroundColor = 'rgba(255, 255, 255, 0.04)')}
                    onMouseLeave={(e) => (e.currentTarget.style.backgroundColor = 'transparent')}
                  >
                    <td style={{ padding: '12px 14px' }}>
                      <div style={{ fontWeight: 600, color: '#fff' }}>#{evt.id}</div>
                      <div style={{ fontSize: '11px', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)' }}>
                        {evt.sourceEventId}
                      </div>
                    </td>

                    <td style={{ padding: '12px 14px' }}>
                      <ClassificationBadge
                        classification={evt.classification}
                        confidence={evt.classificationConfidence}
                        showConfidence
                      />
                    </td>

                    <td style={{ padding: '12px 14px' }}>
                      <div style={{ fontWeight: 500, color: 'var(--text-main)' }}>
                        {evt.facilityName || 'Unassociated Location'}
                      </div>
                      <div style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
                        {evt.facilityDistanceKm ? `${evt.facilityDistanceKm} km from facility` : 'Open land'}
                      </div>
                    </td>

                    <td style={{ padding: '12px 14px' }}>
                      <div style={{ fontWeight: 700, color: 'var(--brand-orange)' }}>
                        {evt.thermalIntensity} MW
                      </div>
                      <div style={{ fontSize: '10px', color: 'var(--text-muted)' }}>
                        {evt.brightnessTemperature} K
                      </div>
                    </td>

                    <td style={{ padding: '12px 14px', fontSize: '12px', color: 'var(--text-secondary)' }}>
                      {evt.landCover}
                    </td>

                    <td style={{ padding: '12px 14px' }}>
                      <span
                        style={{
                          fontSize: '11px',
                          padding: '2px 6px',
                          borderRadius: '4px',
                          backgroundColor: evt.dayNight === 'N' ? 'rgba(59, 130, 246, 0.15)' : 'rgba(245, 158, 11, 0.15)',
                          color: evt.dayNight === 'N' ? '#60a5fa' : '#fbbf24',
                          fontWeight: 600
                        }}
                      >
                        {evt.dayNight === 'N' ? 'Night (Desc)' : 'Day (Asc)'}
                      </span>
                    </td>

                    <td style={{ padding: '12px 14px' }}>
                      {evt.isAnomaly ? (
                        <span
                          style={{
                            backgroundColor: 'rgba(239, 68, 68, 0.15)',
                            border: '1px solid rgba(239, 68, 68, 0.35)',
                            color: '#f87171',
                            padding: '3px 7px',
                            borderRadius: '4px',
                            fontSize: '11px',
                            fontWeight: 700,
                            display: 'inline-flex',
                            alignItems: 'center',
                            gap: '4px'
                          }}
                        >
                          <AlertTriangle size={11} />
                          <span>{evt.baselineDeviation}× Dev</span>
                        </span>
                      ) : (
                        <span style={{ color: 'var(--text-muted)', fontSize: '11px' }}>
                          Normal (1.0×)
                        </span>
                      )}
                    </td>

                    <td style={{ padding: '12px 14px' }}>
                      <RiskBadge level={evt.riskLevel} score={evt.riskScore} />
                    </td>

                    <td style={{ padding: '12px 14px', textAlign: 'right' }}>
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          handleRowClick(evt.id);
                        }}
                        className="btn btn-secondary btn-sm"
                        style={{ fontSize: '11px' }}
                      >
                        <span>Inspect</span>
                        <ChevronRight size={12} />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};

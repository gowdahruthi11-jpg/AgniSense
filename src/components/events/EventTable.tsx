import React, { useState, useMemo } from 'react';
import { useEvents } from '../../hooks/useEvents';
import { useFilters } from '../../app/providers/FilterProvider';
import { ThermalEvent } from '../../types';
import { RiskBadge } from '../ui/RiskBadge';
import { ClassificationBadge } from '../ui/ClassificationBadge';
import { ArrowUpDown, ChevronLeft, ChevronRight, Eye } from 'lucide-react';

type SortField = 'id' | 'observedAt' | 'latitude' | 'longitude' | 'classification' | 'thermalIntensity' | 'persistence' | 'riskScore';

export const EventTable: React.FC = () => {
  const { events } = useEvents();
  const { selectedEventId, setSelectedEventId, setIsEventDrawerOpen } = useFilters();

  const [sortField, setSortField] = useState<SortField>('observedAt');
  const [sortOrder, setSortOrder] = useState<'asc' | 'desc'>('desc');
  const [currentPage, setCurrentPage] = useState<number>(1);
  const pageSize = 8;

  const handleSort = (field: SortField) => {
    if (sortField === field) {
      setSortOrder(sortOrder === 'asc' ? 'desc' : 'asc');
    } else {
      setSortField(field);
      setSortOrder('desc');
    }
    setCurrentPage(1);
  };

  const sortedEvents = useMemo(() => {
    return [...events].sort((a, b) => {
      let valA: any;
      let valB: any;

      if (sortField === 'id') {
        valA = a.id;
        valB = b.id;
      } else if (sortField === 'observedAt') {
        valA = new Date(a.observedAt).getTime();
        valB = new Date(b.observedAt).getTime();
      } else if (sortField === 'latitude') {
        valA = a.latitude;
        valB = b.latitude;
      } else if (sortField === 'longitude') {
        valA = a.longitude;
        valB = b.longitude;
      } else if (sortField === 'classification') {
        valA = a.classification;
        valB = b.classification;
      } else if (sortField === 'thermalIntensity') {
        valA = a.thermalIntensity;
        valB = b.thermalIntensity;
      } else if (sortField === 'persistence') {
        valA = a.persistence7d || a.persistence30d || 1;
        valB = b.persistence7d || b.persistence30d || 1;
      } else if (sortField === 'riskScore') {
        valA = a.riskScore;
        valB = b.riskScore;
      }

      if (valA < valB) return sortOrder === 'asc' ? -1 : 1;
      if (valA > valB) return sortOrder === 'asc' ? 1 : -1;
      return 0;
    });
  }, [events, sortField, sortOrder]);

  const totalPages = Math.ceil(sortedEvents.length / pageSize) || 1;
  const paginatedEvents = sortedEvents.slice((currentPage - 1) * pageSize, currentPage * pageSize);

  const handleRowClick = (event: ThermalEvent) => {
    setSelectedEventId(event.id);
    setIsEventDrawerOpen(true);
  };

  return (
    <div className="gis-card" style={{ overflow: 'hidden' }}>
      {/* Table Header Controls */}
      <div className="gis-card-header" style={{ padding: '12px 16px', backgroundColor: '#f8fafc' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <span style={{ fontSize: '13px', fontWeight: 800, color: 'var(--text-main)' }}>
            EVENT REGISTRY & PRIORITIZED INCIDENTS
          </span>
          <span
            style={{
              fontSize: '11px',
              fontWeight: 700,
              backgroundColor: '#eff6ff',
              color: 'var(--brand-primary)',
              border: '1px solid #bfdbfe',
              padding: '1px 6px',
              borderRadius: '4px'
            }}
          >
            {events.length} Detections
          </span>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
            Page {currentPage} of {totalPages}
          </span>
          <div style={{ display: 'flex', gap: '4px' }}>
            <button
              onClick={() => setCurrentPage(p => Math.max(1, p - 1))}
              disabled={currentPage === 1}
              className="btn btn-secondary btn-sm"
              style={{ padding: '3px 6px' }}
            >
              <ChevronLeft size={13} />
            </button>
            <button
              onClick={() => setCurrentPage(p => Math.min(totalPages, p + 1))}
              disabled={currentPage === totalPages}
              className="btn btn-secondary btn-sm"
              style={{ padding: '3px 6px' }}
            >
              <ChevronRight size={13} />
            </button>
          </div>
        </div>
      </div>

      {/* Table Data */}
      <div style={{ overflowX: 'auto' }}>
        <table className="gis-table">
          <thead>
            <tr>
              <th onClick={() => handleSort('id')} style={{ cursor: 'pointer' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
                  <span>Event ID</span>
                  <ArrowUpDown size={11} color="#94a3b8" />
                </div>
              </th>
              <th onClick={() => handleSort('observedAt')} style={{ cursor: 'pointer' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
                  <span>Date/Time</span>
                  <ArrowUpDown size={11} color="#94a3b8" />
                </div>
              </th>
              <th onClick={() => handleSort('latitude')} style={{ cursor: 'pointer' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
                  <span>Latitude</span>
                  <ArrowUpDown size={11} color="#94a3b8" />
                </div>
              </th>
              <th onClick={() => handleSort('longitude')} style={{ cursor: 'pointer' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
                  <span>Longitude</span>
                  <ArrowUpDown size={11} color="#94a3b8" />
                </div>
              </th>
              <th onClick={() => handleSort('classification')} style={{ cursor: 'pointer' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
                  <span>Classification</span>
                  <ArrowUpDown size={11} color="#94a3b8" />
                </div>
              </th>
              <th onClick={() => handleSort('thermalIntensity')} style={{ cursor: 'pointer' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
                  <span>FRP (MW)</span>
                  <ArrowUpDown size={11} color="#94a3b8" />
                </div>
              </th>
              <th onClick={() => handleSort('persistence')} style={{ cursor: 'pointer' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
                  <span>Persistence</span>
                  <ArrowUpDown size={11} color="#94a3b8" />
                </div>
              </th>
              <th onClick={() => handleSort('riskScore')} style={{ cursor: 'pointer' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
                  <span>Risk</span>
                  <ArrowUpDown size={11} color="#94a3b8" />
                </div>
              </th>
              <th style={{ textAlign: 'right' }}>Action</th>
            </tr>
          </thead>
          <tbody>
            {paginatedEvents.length === 0 ? (
              <tr>
                <td colSpan={9} style={{ textAlign: 'center', padding: '24px', color: 'var(--text-muted)' }}>
                  No thermal events available for the selected period.
                </td>
              </tr>
            ) : (
              paginatedEvents.map((evt) => {
                const isSelected = evt.id === selectedEventId;
                const pCount = evt.persistence7d || evt.persistence30d || 1;
                const pLabel = pCount > 1 ? `${pCount} overpasses` : 'Isolated';

                return (
                  <tr
                    key={evt.id}
                    onClick={() => handleRowClick(evt)}
                    style={{
                      cursor: 'pointer',
                      backgroundColor: isSelected ? '#eff6ff' : 'transparent',
                      transition: 'background var(--trans-fast)'
                    }}
                  >
                    <td>
                      <span style={{ fontWeight: 700, color: isSelected ? 'var(--brand-primary)' : 'var(--text-main)', fontFamily: 'var(--font-mono)' }}>
                        #{evt.id}
                      </span>
                    </td>
                    <td>
                      <span style={{ color: 'var(--text-secondary)', fontSize: '12px' }}>
                        {new Date(evt.observedAt).toLocaleString()}
                      </span>
                    </td>
                    <td>
                      <span style={{ fontFamily: 'var(--font-mono)', fontSize: '11.5px', color: 'var(--text-main)' }}>
                        {evt.latitude.toFixed(4)}°N
                      </span>
                    </td>
                    <td>
                      <span style={{ fontFamily: 'var(--font-mono)', fontSize: '11.5px', color: 'var(--text-main)' }}>
                        {evt.longitude.toFixed(4)}°E
                      </span>
                    </td>
                    <td>
                      <ClassificationBadge classification={evt.classification} confidence={evt.classificationConfidence} showConfidence />
                    </td>
                    <td>
                      <span style={{ fontWeight: 700, color: 'var(--brand-orange)' }}>
                        {evt.thermalIntensity} MW
                      </span>
                    </td>
                    <td>
                      <span style={{ color: pCount > 1 ? 'var(--brand-primary)' : 'var(--text-muted)', fontWeight: pCount > 1 ? 600 : 400 }}>
                        {pLabel}
                      </span>
                    </td>
                    <td>
                      <RiskBadge level={evt.riskLevel} score={evt.riskScore} size="sm" />
                    </td>
                    <td style={{ textAlign: 'right' }}>
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          handleRowClick(evt);
                        }}
                        className={`btn btn-sm ${isSelected ? 'btn-primary' : 'btn-secondary'}`}
                        style={{ padding: '3px 8px', fontSize: '11px' }}
                      >
                        <Eye size={11} />
                        <span>Inspect</span>
                      </button>
                    </td>
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
};

import React, { useMemo, useState } from 'react';
import { MapContainer } from '../components/map/MapContainer';
import { ThreatPanel } from '../components/threat/ThreatPanel';
import { ThermalReconViewer } from '../components/thermal/ThermalReconViewer';
import { MapFiltersBar } from '../components/filters/MapFiltersBar';
import { useEvents } from '../hooks/useEvents';
import { useFilters } from '../app/providers/FilterProvider';
import { ThermalEvent } from '../types';
import { Scan, Layers } from 'lucide-react';

export const Dashboard: React.FC = () => {
  const { allEvents, events } = useEvents();
  const { setSelectedEventId, setIsEventDrawerOpen } = useFilters();
  const [thermalViewerEvent, setThermalViewerEvent] = useState<ThermalEvent | null>(null);

  const handleSelectEvent = (event: ThermalEvent) => {
    setSelectedEventId(event.id);
    setIsEventDrawerOpen(true);
  };

  return (
    <div
      style={{
        flex: 1,
        display: 'flex',
        flexDirection: 'column',
        overflow: 'hidden',
        backgroundColor: 'var(--bg-app)',
        position: 'relative',
      }}
    >
      {/* ── TOP: Compact Map Filters Bar ──────────────────────────── */}
      <div style={{ flexShrink: 0, borderBottom: '1px solid var(--border-subtle)' }}>
        <MapFiltersBar />
      </div>

      {/* ── MAIN: Map (65-75%) + Threat Panel (25-35%) ────────────── */}
      <div style={{ flex: 1, display: 'flex', overflow: 'hidden', minHeight: 0 }}>
        {/* Map area */}
        <div style={{ flex: 1, position: 'relative', overflow: 'hidden' }}>
          {/* Tactical corner overlays */}
          <div style={{ position: 'absolute', top: '10px', left: '10px', zIndex: 50, pointerEvents: 'none' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '6px', background: 'rgba(0,0,0,0.65)', border: '1px solid rgba(0,212,255,0.15)', borderRadius: '3px', padding: '4px 8px' }}>
              <Scan size={10} style={{ color: '#22d3ee' }} />
              <span style={{ fontFamily: 'var(--font-display)', fontSize: '9px', fontWeight: 600, color: '#22d3ee', letterSpacing: '0.1em' }}>
                THERMAL SURVEILLANCE ACTIVE
              </span>
            </div>
          </div>

          {/* Event count overlay */}
          <div style={{ position: 'absolute', top: '10px', right: '10px', zIndex: 50, pointerEvents: 'none' }}>
            <div style={{ display: 'flex', gap: '6px' }}>
              <div style={{ background: 'rgba(0,0,0,0.65)', border: '1px solid rgba(249,115,22,0.2)', borderRadius: '3px', padding: '4px 8px', textAlign: 'center' }}>
                <div style={{ fontFamily: 'var(--font-mono)', fontSize: '13px', fontWeight: 700, color: '#f97316', lineHeight: 1 }}>{events.length}</div>
                <div style={{ fontSize: '7px', color: 'var(--text-muted)', letterSpacing: '0.06em', marginTop: '2px' }}>HOTSPOTS</div>
              </div>
              {allEvents.filter(e => e.riskLevel === 'CRITICAL').length > 0 && (
                <div style={{ background: 'rgba(239,68,68,0.1)', border: '1px solid rgba(239,68,68,0.3)', borderRadius: '3px', padding: '4px 8px', textAlign: 'center', animation: 'pulse-live 2s infinite' }}>
                  <div style={{ fontFamily: 'var(--font-mono)', fontSize: '13px', fontWeight: 700, color: '#ef4444', lineHeight: 1 }}>{allEvents.filter(e => e.riskLevel === 'CRITICAL').length}</div>
                  <div style={{ fontSize: '7px', color: '#f87171', letterSpacing: '0.06em', marginTop: '2px' }}>CRITICAL</div>
                </div>
              )}
              {allEvents.filter(e => e.isAnomaly).length > 0 && (
                <div style={{ background: 'rgba(245,158,11,0.1)', border: '1px solid rgba(245,158,11,0.25)', borderRadius: '3px', padding: '4px 8px', textAlign: 'center' }}>
                  <div style={{ fontFamily: 'var(--font-mono)', fontSize: '13px', fontWeight: 700, color: '#f59e0b', lineHeight: 1 }}>{allEvents.filter(e => e.isAnomaly).length}</div>
                  <div style={{ fontSize: '7px', color: '#fbbf24', letterSpacing: '0.06em', marginTop: '2px' }}>ANOMALY</div>
                </div>
              )}
            </div>
          </div>

          <MapContainer height="100%" interactivePlayback={true} />

          {/* Thermal Recon Button: shown when an event is selected on map */}
          <ThermalReconButton onOpen={(evt) => setThermalViewerEvent(evt)} />
        </div>

        {/* Right Threat Monitoring Panel */}
        <ThreatPanel events={allEvents} onSelectEvent={handleSelectEvent} />
      </div>

      {/* ── THERMAL RECON VIEWER (modal) ──────────────────────────── */}
      {thermalViewerEvent && (
        <ThermalReconViewer
          event={thermalViewerEvent}
          onClose={() => setThermalViewerEvent(null)}
        />
      )}
    </div>
  );
};

// Floating "Open Thermal Recon" button attached to selected event
const ThermalReconButton: React.FC<{ onOpen: (evt: ThermalEvent) => void }> = ({ onOpen }) => {
  const { selectedEventId } = useFilters();
  const { allEvents } = useEvents();

  const selectedEvent = useMemo(
    () => allEvents.find(e => e.id === selectedEventId) || null,
    [allEvents, selectedEventId]
  );

  if (!selectedEvent) return null;

  return (
    <div
      style={{
        position: 'absolute', bottom: '16px', left: '50%',
        transform: 'translateX(-50%)',
        zIndex: 50,
        display: 'flex',
        alignItems: 'center',
        gap: '8px',
      }}
    >
      <button
        className="btn btn-thermal"
        style={{ fontSize: '10px', fontWeight: 700, padding: '6px 14px', letterSpacing: '0.06em', boxShadow: '0 4px 20px rgba(249,115,22,0.3)' }}
        onClick={() => onOpen(selectedEvent)}
      >
        <Layers size={12} />
        OPEN THERMAL RECON VIEWER
      </button>
    </div>
  );
};

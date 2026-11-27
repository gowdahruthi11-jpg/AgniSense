import React, { useMemo } from 'react';
import { ThermalEvent, Classification } from '../../types';
import { ShieldAlert, AlertTriangle, Flame, Zap, Search, ChevronRight } from 'lucide-react';
import { useFilters } from '../../app/providers/FilterProvider';
import { ClassificationBadge } from '../ui/ClassificationBadge';
import { RiskBadge } from '../ui/RiskBadge';

interface ThreatPanelProps {
  events: ThermalEvent[];
  onSelectEvent: (event: ThermalEvent) => void;
}

const CLASSIFICATION_META: Record<Classification, { label: string; color: string; bg: string; border: string }> = {
  GAS_FLARE:         { label: 'Gas Flares',          color: '#38bdf8', bg: 'rgba(56,189,248,0.08)',  border: 'rgba(56,189,248,0.2)' },
  INDUSTRIAL_FIRE:   { label: 'Industrial Fires',    color: '#ef4444', bg: 'rgba(239,68,68,0.08)',   border: 'rgba(239,68,68,0.2)' },
  MINING:            { label: 'Mining Fires',         color: '#d97706', bg: 'rgba(217,119,6,0.08)',   border: 'rgba(217,119,6,0.2)' },
  WILDFIRE:          { label: 'Wildfires',            color: '#ec4899', bg: 'rgba(236,72,153,0.08)',  border: 'rgba(236,72,153,0.2)' },
  AGRICULTURAL_BURNING: { label: 'Agricultural Burning', color: '#22c55e', bg: 'rgba(34,197,94,0.08)', border: 'rgba(34,197,94,0.2)' },
};

export const ThreatPanel: React.FC<ThreatPanelProps> = ({ events, onSelectEvent }) => {
  const { setFilters, setSelectedEventId, setIsEventDrawerOpen } = useFilters();

  // ── Threat Matrix counts ─────────────────────────────────────────
  const threatCounts = useMemo(() => ({
    total:    events.length,
    critical: events.filter(e => e.riskLevel === 'CRITICAL').length,
    high:     events.filter(e => e.riskLevel === 'HIGH').length,
    moderate: events.filter(e => e.riskLevel === 'MODERATE').length,
    low:      events.filter(e => e.riskLevel === 'LOW').length,
    anomaly:  events.filter(e => e.isAnomaly).length,
  }), [events]);

  // ── Classification breakdown ─────────────────────────────────────
  const classCounts = useMemo(() => {
    const counts: Partial<Record<Classification, number>> = {};
    for (const evt of events) {
      counts[evt.classification] = (counts[evt.classification] || 0) + 1;
    }
    return counts;
  }, [events]);

  // ── Incident review queue: high-risk + anomalous ─────────────────
  const reviewQueue = useMemo(() => {
    return events
      .filter(e => e.riskLevel === 'CRITICAL' || e.riskLevel === 'HIGH' || e.isAnomaly)
      .sort((a, b) => b.riskScore - a.riskScore)
      .slice(0, 8);
  }, [events]);

  const handleClassificationFilter = (cls: Classification) => {
    setFilters(prev => ({
      ...prev,
      classifications: prev.classifications.includes(cls)
        ? prev.classifications.filter(c => c !== cls)
        : [cls],
    }));
  };

  const handleOpenEvent = (evt: ThermalEvent) => {
    setSelectedEventId(evt.id);
    setIsEventDrawerOpen(true);
    onSelectEvent(evt);
  };

  return (
    <div
      style={{
        display: 'flex',
        flexDirection: 'column',
        gap: '0',
        height: '100%',
        overflowY: 'auto',
        background: 'var(--bg-sidebar)',
        borderLeft: '1px solid var(--border-tactical)',
        width: '260px',
        minWidth: '260px',
        flexShrink: 0,
      }}
    >
      {/* ── THREAT MATRIX ─────────────────────────────────────────── */}
      <PanelSection
        title="THREAT MATRIX"
        icon={<ShieldAlert size={10} />}
        accent="#ef4444"
      >
        <div style={{ padding: '10px 12px', display: 'flex', flexDirection: 'column', gap: '5px' }}>
          {/* Total */}
          <ThreatRow label="Total Thermal Events" count={threatCounts.total} color="#67e8f9" />

          {/* Risk level breakdown with progress bars */}
          <div style={{ marginTop: '2px', display: 'flex', flexDirection: 'column', gap: '4px' }}>
            <ThreatRiskRow level="CRITICAL" label="Critical" count={threatCounts.critical} total={threatCounts.total} color="#ef4444" />
            <ThreatRiskRow level="HIGH"     label="High Risk" count={threatCounts.high}     total={threatCounts.total} color="#f97316" />
            <ThreatRiskRow level="MODERATE" label="Moderate"  count={threatCounts.moderate} total={threatCounts.total} color="#f59e0b" />
            <ThreatRiskRow level="LOW"      label="Low Risk"  count={threatCounts.low}      total={threatCounts.total} color="#10b981" />
          </div>

          {/* Anomaly row */}
          <div
            style={{
              display: 'flex', alignItems: 'center', justifyContent: 'space-between',
              marginTop: '4px', padding: '5px 8px',
              background: 'rgba(245,158,11,0.06)', border: '1px solid rgba(245,158,11,0.18)',
              borderRadius: '3px',
              cursor: 'pointer',
            }}
            onClick={() => setFilters(prev => ({ ...prev, anomalyOnly: !prev.anomalyOnly }))}
          >
            <div style={{ display: 'flex', alignItems: 'center', gap: '5px' }}>
              <AlertTriangle size={10} style={{ color: '#fbbf24' }} />
              <span style={{ fontSize: '10px', fontWeight: 600, color: '#fbbf24' }}>Anomalous Events</span>
            </div>
            <span style={{ fontFamily: 'var(--font-mono)', fontSize: '12px', fontWeight: 700, color: '#fbbf24' }}>
              {threatCounts.anomaly}
            </span>
          </div>
        </div>
      </PanelSection>

      {/* ── CLASSIFICATION BREAKDOWN ──────────────────────────────── */}
      <PanelSection
        title="CLASSIFICATION BREAKDOWN"
        icon={<Flame size={10} />}
        accent="#f97316"
      >
        <div style={{ padding: '8px 12px', display: 'flex', flexDirection: 'column', gap: '4px' }}>
          {(Object.entries(CLASSIFICATION_META) as [Classification, typeof CLASSIFICATION_META[Classification]][]).map(([cls, meta]) => {
            const count = classCounts[cls] || 0;
            const pct = threatCounts.total > 0 ? (count / threatCounts.total) * 100 : 0;
            return (
              <button
                key={cls}
                onClick={() => handleClassificationFilter(cls)}
                style={{
                  display: 'flex', alignItems: 'center', justifyContent: 'space-between',
                  padding: '5px 8px',
                  background: count > 0 ? meta.bg : 'rgba(255,255,255,0.02)',
                  border: `1px solid ${count > 0 ? meta.border : 'var(--border-subtle)'}`,
                  borderRadius: '3px',
                  cursor: count > 0 ? 'pointer' : 'default',
                  transition: 'all var(--trans-fast)',
                  textAlign: 'left',
                  width: '100%',
                }}
              >
                <div style={{ display: 'flex', alignItems: 'center', gap: '6px', flex: 1 }}>
                  <div style={{ width: '6px', height: '6px', borderRadius: '1px', background: count > 0 ? meta.color : '#374151', flexShrink: 0 }} />
                  <span style={{ fontSize: '10px', fontWeight: 500, color: count > 0 ? meta.color : 'var(--text-dim)' }}>
                    {meta.label}
                  </span>
                </div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                  {count > 0 && (
                    <div style={{ width: '40px', height: '3px', background: 'rgba(255,255,255,0.06)', borderRadius: '1px', overflow: 'hidden' }}>
                      <div style={{ width: `${pct}%`, height: '100%', background: meta.color, borderRadius: '1px' }} />
                    </div>
                  )}
                  <span style={{ fontFamily: 'var(--font-mono)', fontSize: '11px', fontWeight: 700, color: count > 0 ? meta.color : 'var(--text-dim)', minWidth: '18px', textAlign: 'right' }}>
                    {count}
                  </span>
                </div>
              </button>
            );
          })}
        </div>
      </PanelSection>

      {/* ── INCIDENT REVIEW QUEUE ─────────────────────────────────── */}
      <PanelSection
        title={`INCIDENT REVIEW QUEUE (${reviewQueue.length})`}
        icon={<Search size={10} />}
        accent="#f59e0b"
        flex={1}
      >
        <div style={{ padding: '6px 12px', display: 'flex', flexDirection: 'column', gap: '5px', overflowY: 'auto', maxHeight: '360px' }}>
          {reviewQueue.length === 0 && (
            <div style={{ padding: '20px', textAlign: 'center', color: 'var(--text-dim)', fontSize: '11px' }}>
              No incidents requiring review
            </div>
          )}
          {reviewQueue.map((evt, idx) => (
            <ReviewQueueItem key={evt.id} event={evt} index={idx} onOpen={handleOpenEvent} />
          ))}
        </div>
      </PanelSection>

      {/* ── BOTTOM: Filter reset ──────────────────────────────────── */}
      <div style={{ padding: '8px 12px', borderTop: '1px solid var(--border-subtle)', background: 'rgba(0,0,0,0.2)' }}>
        <button
          className="btn btn-secondary"
          style={{ width: '100%', fontSize: '10px', padding: '4px 8px' }}
          onClick={() => setFilters(prev => ({ ...prev, classifications: [], riskLevels: [], anomalyOnly: false }))}
        >
          Reset All Filters
        </button>
      </div>
    </div>
  );
};

// ─── Sub-components ────────────────────────────────────────────────────────────

interface PanelSectionProps {
  title: string;
  icon: React.ReactNode;
  accent: string;
  children: React.ReactNode;
  flex?: number;
}

const PanelSection: React.FC<PanelSectionProps> = ({ title, icon, accent, children, flex }) => (
  <div
    style={{
      borderBottom: '1px solid var(--border-subtle)',
      flex: flex,
      display: 'flex',
      flexDirection: 'column',
      minHeight: 0,
    }}
  >
    {/* Section header */}
    <div
      style={{
        display: 'flex', alignItems: 'center', gap: '6px',
        padding: '7px 12px',
        borderBottom: '1px solid var(--border-subtle)',
        background: 'rgba(0,0,0,0.2)',
        flexShrink: 0,
      }}
    >
      <span style={{ color: accent }}>{icon}</span>
      <span style={{ fontSize: '9px', fontWeight: 700, letterSpacing: '0.1em', color: 'var(--text-muted)', textTransform: 'uppercase' }}>
        {title}
      </span>
    </div>
    {children}
  </div>
);

interface ThreatRowProps { label: string; count: number; color: string; }
const ThreatRow: React.FC<ThreatRowProps> = ({ label, count, color }) => (
  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '2px 0' }}>
    <span style={{ fontSize: '10px', color: 'var(--text-secondary)' }}>{label}</span>
    <span style={{ fontFamily: 'var(--font-mono)', fontSize: '14px', fontWeight: 700, color }}>{count}</span>
  </div>
);

interface ThreatRiskRowProps { level: string; label: string; count: number; total: number; color: string; }
const ThreatRiskRow: React.FC<ThreatRiskRowProps> = ({ label, count, total, color }) => {
  const pct = total > 0 ? (count / total) * 100 : 0;
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
      <div style={{ width: '6px', height: '6px', borderRadius: '50%', background: color, flexShrink: 0, boxShadow: `0 0 4px ${color}50` }} />
      <span style={{ fontSize: '10px', color: 'var(--text-secondary)', width: '60px', flexShrink: 0 }}>{label}</span>
      <div style={{ flex: 1, height: '4px', background: 'rgba(255,255,255,0.05)', borderRadius: '1px', overflow: 'hidden' }}>
        <div style={{ width: `${pct}%`, height: '100%', background: color, borderRadius: '1px', transition: 'width 0.5s ease' }} />
      </div>
      <span style={{ fontFamily: 'var(--font-mono)', fontSize: '10px', fontWeight: 700, color, minWidth: '20px', textAlign: 'right' }}>{count}</span>
    </div>
  );
};

interface ReviewQueueItemProps { event: ThermalEvent; index: number; onOpen: (e: ThermalEvent) => void; }
const ReviewQueueItem: React.FC<ReviewQueueItemProps> = ({ event, onOpen }) => {
  const isCritical = event.riskLevel === 'CRITICAL';
  const isAnomaly = event.isAnomaly;
  const borderColor = isCritical ? '#ef4444' : isAnomaly ? '#f59e0b' : '#374151';

  return (
    <div
      className="review-queue-item"
      style={{ borderLeftColor: borderColor }}
      onClick={() => onOpen(event)}
    >
      {/* Top row: ID + risk badge */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '5px' }}>
        <span style={{ fontFamily: 'var(--font-mono)', fontSize: '9px', color: 'var(--text-muted)', letterSpacing: '0.04em' }}>
          #{event.id.slice(0, 16)}…
        </span>
        <RiskBadge level={event.riskLevel} score={event.riskScore} size="sm" />
      </div>

      {/* Classification */}
      <div style={{ marginBottom: '5px' }}>
        <ClassificationBadge classification={event.classification} confidence={event.classificationConfidence} />
      </div>

      {/* Telemetry row */}
      <div style={{ display: 'flex', gap: '10px', marginBottom: '6px' }}>
        <div>
          <div className="telemetry-label">FRP</div>
          <div className="telemetry-value" style={{ fontSize: '10px' }}>{event.thermalIntensity} MW</div>
        </div>
        <div>
          <div className="telemetry-label">CONFIDENCE</div>
          <div className="telemetry-value" style={{ fontSize: '10px', textTransform: 'capitalize' }}>{event.confidence}</div>
        </div>
        {event.isAnomaly && (
          <div>
            <div className="telemetry-label">DEVIATION</div>
            <div style={{ fontFamily: 'var(--font-mono)', fontSize: '10px', color: '#fbbf24' }}>{event.baselineDeviation.toFixed(1)}×</div>
          </div>
        )}
      </div>

      {/* Coordinates */}
      <div style={{ fontSize: '9px', color: 'var(--text-dim)', fontFamily: 'var(--font-mono)', marginBottom: '6px' }}>
        {event.latitude.toFixed(4)}°N, {event.longitude.toFixed(4)}°E
      </div>

      {/* Action row */}
      <button
        className="btn btn-sm"
        style={{
          width: '100%',
          background: isCritical ? 'rgba(239,68,68,0.1)' : 'rgba(0,212,255,0.06)',
          border: `1px solid ${isCritical ? 'rgba(239,68,68,0.25)' : 'rgba(0,212,255,0.18)'}`,
          color: isCritical ? '#f87171' : '#67e8f9',
          fontSize: '9px',
          fontWeight: 600,
          padding: '4px',
          letterSpacing: '0.05em',
        }}
        onClick={(e) => { e.stopPropagation(); onOpen(event); }}
      >
        REVIEW EVENT <ChevronRight size={9} />
      </button>
    </div>
  );
};

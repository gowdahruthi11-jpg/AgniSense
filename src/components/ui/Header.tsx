import React, { useState, useEffect } from 'react';
import { useFilters } from '../../app/providers/FilterProvider';
import { useDataMode } from '../../app/providers/DataModeProvider';
import { Flame, ShieldCheck, Database, Satellite, Globe, Activity, Radio } from 'lucide-react';
import { useNavigate } from 'react-router-dom';

const useUTCClock = () => {
  const [time, setTime] = useState(() => new Date());
  useEffect(() => {
    const id = setInterval(() => setTime(new Date()), 1000);
    return () => clearInterval(id);
  }, []);
  return time;
};

export const Header: React.FC = () => {
  const { setHeroDemoActive, setSelectedEventId, setIsEventDrawerOpen } = useFilters();
  const { dataMode, isMLOnline, isBackendOnline, backendHealth } = useDataMode();
  const navigate = useNavigate();
  const now = useUTCClock();

  const utcTime = now.toISOString().substring(11, 19) + ' UTC';
  const utcDate = now.toISOString().substring(0, 10);

  const isFirmsLive = isBackendOnline && backendHealth?.firms?.configured;
  const isWorldCoverAvailable = isBackendOnline;

  const handleTriggerHeroDemo = () => {
    setHeroDemoActive(true);
    setSelectedEventId('evt_hero_dahej_892');
    setIsEventDrawerOpen(true);
    navigate('/map');
  };

  return (
    <header
      style={{
        height: '52px',
        backgroundColor: 'var(--bg-sidebar)',
        borderBottom: '1px solid var(--border-tactical)',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        padding: '0 16px',
        flexShrink: 0,
        zIndex: 50,
        position: 'relative',
      }}
    >
      {/* Subtle top glow line */}
      <div style={{ position: 'absolute', top: 0, left: 0, right: 0, height: '1px', background: 'linear-gradient(90deg, transparent, rgba(0,212,255,0.3), transparent)' }} />

      {/* LEFT: Brand + COMMAND CENTER + System Status */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '16px', flex: '0 0 auto' }}>
        {/* Logo */}
        <div
          onClick={() => navigate('/')}
          style={{ display: 'flex', alignItems: 'center', gap: '8px', cursor: 'pointer' }}
        >
          <div
            style={{
              width: '30px', height: '30px', borderRadius: '3px',
              background: 'linear-gradient(135deg, #ef4444 0%, #f97316 50%, #f59e0b 100%)',
              display: 'flex', alignItems: 'center', justifyContent: 'center',
              boxShadow: '0 0 16px rgba(239, 68, 68, 0.35)',
              flexShrink: 0,
            }}
          >
            <Flame size={16} color="#fff" />
          </div>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '5px' }}>
              <span style={{ fontFamily: 'var(--font-display)', fontSize: '13px', fontWeight: 700, color: '#f1f5f9', letterSpacing: '0.05em' }}>
                AGNISENSE
              </span>
              <span style={{ fontSize: '9px', fontWeight: 700, background: 'rgba(239,68,68,0.2)', border: '1px solid rgba(239,68,68,0.4)', color: '#f87171', padding: '1px 4px', borderRadius: '2px', letterSpacing: '0.04em' }}>
                AI
              </span>
            </div>
            <div style={{ fontSize: '8px', color: 'var(--text-muted)', fontWeight: 500, letterSpacing: '0.08em', textTransform: 'uppercase' }}>
              Geospatial Fire Intelligence
            </div>
          </div>
        </div>

        {/* Divider */}
        <div style={{ width: '1px', height: '28px', background: 'var(--border-subtle)' }} />

        {/* COMMAND CENTER label */}
        <div style={{ display: 'flex', flexDirection: 'column' }}>
          <span style={{ fontFamily: 'var(--font-display)', fontSize: '10px', fontWeight: 600, color: 'var(--brand-cyan-light)', letterSpacing: '0.15em', textTransform: 'uppercase' }}>
            COMMAND CENTER
          </span>
          <span style={{ fontSize: '8.5px', color: 'var(--text-muted)', letterSpacing: '0.06em' }}>
            South Asia Sector
          </span>
        </div>

        {/* Divider */}
        <div style={{ width: '1px', height: '28px', background: 'var(--border-subtle)' }} />

        {/* Status indicators strip */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          {/* Backend status */}
          <StatusPill
            icon={<Database size={9} />}
            label="BACKEND"
            active={isBackendOnline}
            activeLabel="LIVE"
            inactiveLabel="OFFLINE"
          />
          {/* FIRMS status */}
          <StatusPill
            icon={<Satellite size={9} />}
            label="FIRMS"
            active={!!isFirmsLive}
            activeLabel="LIVE"
            inactiveLabel="DEMO"
          />
          {/* ML status */}
          <StatusPill
            icon={<ShieldCheck size={9} />}
            label="ML"
            active={isMLOnline}
            activeLabel="ONLINE"
            inactiveLabel="OFFLINE"
          />
          {/* WorldCover */}
          <StatusPill
            icon={<Globe size={9} />}
            label="WORLDCVR"
            active={isWorldCoverAvailable}
            activeLabel="AVAIL"
            inactiveLabel="N/A"
          />
        </div>
      </div>

      {/* CENTER: Operating mode pill */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
        <OperatingModePill dataMode={dataMode} isFirmsLive={!!isFirmsLive} />
      </div>

      {/* RIGHT: Clock + Demo Scenario + User */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '10px', flex: '0 0 auto' }}>
        {/* UTC Clock */}
        <div
          style={{
            display: 'flex', flexDirection: 'column', alignItems: 'flex-end',
            background: 'rgba(0,0,0,0.25)', border: '1px solid var(--border-subtle)',
            borderRadius: '3px', padding: '3px 8px',
          }}
        >
          <span style={{ fontFamily: 'var(--font-mono)', fontSize: '12px', fontWeight: 600, color: 'var(--brand-cyan-light)', letterSpacing: '0.05em' }}>
            {utcTime}
          </span>
          <span style={{ fontFamily: 'var(--font-mono)', fontSize: '8px', color: 'var(--text-muted)', letterSpacing: '0.05em' }}>
            {utcDate}
          </span>
        </div>

        {/* Demo Scenario Button */}
        <button
          onClick={handleTriggerHeroDemo}
          className="btn"
          style={{
            background: 'rgba(239, 68, 68, 0.1)',
            border: '1px solid rgba(239, 68, 68, 0.3)',
            color: '#fca5a5',
            fontSize: '10px',
            fontWeight: 600,
            padding: '4px 10px',
            letterSpacing: '0.04em',
          }}
          title="Interactive demonstration: Narmada Petrochemicals escalation scenario"
        >
          <Activity size={10} />
          DEMO SCENARIO
        </button>

        {/* Operator pill */}
        <div
          style={{
            display: 'flex', alignItems: 'center', gap: '6px',
            padding: '3px 8px',
            borderRadius: '3px',
            background: 'rgba(255,255,255,0.03)',
            border: '1px solid var(--border-steel)',
          }}
        >
          <div
            style={{
              width: '20px', height: '20px', borderRadius: '2px',
              background: 'rgba(8, 145, 178, 0.3)',
              border: '1px solid rgba(8, 145, 178, 0.4)',
              display: 'flex', alignItems: 'center', justifyContent: 'center',
              color: '#67e8f9', fontSize: '8px', fontWeight: 700,
            }}
          >
            EA
          </div>
          <div>
            <div style={{ fontSize: '10px', fontWeight: 600, color: 'var(--text-main)', lineHeight: 1 }}>Env. Analyst</div>
            <div style={{ fontSize: '8px', color: 'var(--text-muted)', lineHeight: 1, marginTop: '1px' }}>OPS CONSOLE</div>
          </div>
        </div>
      </div>
    </header>
  );
};

// ─── Sub-components ───────────────────────────────────────────────────────────

interface StatusPillProps {
  icon: React.ReactNode;
  label: string;
  active: boolean;
  activeLabel: string;
  inactiveLabel: string;
}

const StatusPill: React.FC<StatusPillProps> = ({ icon, label, active, activeLabel, inactiveLabel }) => (
  <div
    style={{
      display: 'flex', alignItems: 'center', gap: '4px',
      padding: '2px 7px 2px 5px',
      borderRadius: '2px',
      background: active ? 'rgba(16,185,129,0.06)' : 'rgba(255,255,255,0.03)',
      border: `1px solid ${active ? 'rgba(16,185,129,0.2)' : 'rgba(255,255,255,0.06)'}`,
    }}
  >
    <span style={{ color: active ? '#34d399' : '#4b5563' }}>{icon}</span>
    <div>
      <div style={{ fontSize: '7px', fontWeight: 700, letterSpacing: '0.08em', color: 'var(--text-muted)', textTransform: 'uppercase', lineHeight: 1 }}>
        {label}
      </div>
      <div style={{
        fontSize: '8px', fontWeight: 600, lineHeight: 1, marginTop: '1px',
        color: active ? '#34d399' : '#6b7280',
      }}>
        {active ? activeLabel : inactiveLabel}
      </div>
    </div>
    <span
      className={active ? 'status-dot status-online' : 'status-dot status-offline'}
      style={{ marginLeft: '2px' }}
    />
  </div>
);

interface OperatingModePillProps {
  dataMode: 'LIVE' | 'DEMO';
  isFirmsLive: boolean;
}

const OperatingModePill: React.FC<OperatingModePillProps> = ({ dataMode, isFirmsLive }) => {
  const isActuallyLive = dataMode === 'LIVE' && isFirmsLive;
  const isLiveBackend = dataMode === 'LIVE' && !isFirmsLive;

  const config = isActuallyLive
    ? { label: 'LIVE', sublabel: 'NASA FIRMS · REAL-TIME', color: '#34d399', bg: 'rgba(16,185,129,0.08)', border: 'rgba(16,185,129,0.3)', dot: 'status-online' }
    : isLiveBackend
    ? { label: 'LIVE BACKEND', sublabel: 'DEMO DATA · DB CONNECTED', color: '#fbbf24', bg: 'rgba(245,158,11,0.08)', border: 'rgba(245,158,11,0.3)', dot: 'status-warning' }
    : { label: 'DEMO MODE', sublabel: 'SYNTHETIC DATA · OFFLINE', color: '#94a3b8', bg: 'rgba(100,116,139,0.08)', border: 'rgba(100,116,139,0.2)', dot: 'status-offline' };

  return (
    <div
      style={{
        display: 'flex', alignItems: 'center', gap: '8px',
        background: config.bg, border: `1px solid ${config.border}`,
        borderRadius: '3px', padding: '4px 12px',
      }}
    >
      <span className={`status-dot ${config.dot}`} />
      <div>
        <div style={{ fontFamily: 'var(--font-display)', fontSize: '10px', fontWeight: 700, color: config.color, letterSpacing: '0.1em' }}>
          {config.label}
        </div>
        <div style={{ fontSize: '8px', color: 'var(--text-muted)', letterSpacing: '0.06em', marginTop: '1px' }}>
          {config.sublabel}
        </div>
      </div>
      <Radio size={10} style={{ color: config.color, opacity: 0.7 }} />
    </div>
  );
};

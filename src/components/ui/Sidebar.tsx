import React, { useState } from 'react';
import { NavLink, useNavigate } from 'react-router-dom';
import {
  LayoutDashboard,
  Flame,
  Factory,
  BarChart3,
  Server,
  ShieldAlert,
  AlertTriangle,
  FileText,
  ChevronLeft,
  ChevronRight,
  Zap,
} from 'lucide-react';
import { useFilters } from '../../app/providers/FilterProvider';
import { useEvents } from '../../hooks/useEvents';

interface NavItem {
  label: string;
  shortLabel: string;
  to: string;
  icon: React.ElementType;
  badgeKey?: 'total' | 'critical' | 'anomaly' | 'facilities' | 'high';
  section: 'primary' | 'secondary' | 'system';
  action?: () => void;
}

export const Sidebar: React.FC = () => {
  const [collapsed, setCollapsed] = useState(false);
  const { setHeroDemoActive, setSelectedEventId, setIsEventDrawerOpen, setFilters } = useFilters();
  const { allEvents } = useEvents();
  const navigate = useNavigate();

  const totalCount = allEvents.length;
  const criticalCount = allEvents.filter(e => e.riskLevel === 'CRITICAL').length;
  const highCount = allEvents.filter(e => e.riskLevel === 'CRITICAL' || e.riskLevel === 'HIGH').length;
  const anomalyCount = allEvents.filter(e => e.isAnomaly).length;

  const badges: Record<string, number | undefined> = {
    total: totalCount || undefined,
    critical: criticalCount || undefined,
    high: highCount || undefined,
    anomaly: anomalyCount || undefined,
  };

  const navItems: NavItem[] = [
    { label: 'Command Center',    shortLabel: 'CMD',    to: '/',           icon: LayoutDashboard, section: 'primary' },
    { label: 'Thermal Events',    shortLabel: 'EVT',    to: '/events',     icon: Flame,           badgeKey: 'total', section: 'primary' },
    { label: 'Industrial Facilities', shortLabel: 'FAC', to: '/facilities', icon: Factory,         section: 'primary' },
    {
      label: 'Threat Matrix',     shortLabel: 'THR',    to: '/events',     icon: ShieldAlert,     badgeKey: 'critical', section: 'secondary',
      action: () => {
        setFilters(prev => ({ ...prev, riskLevels: ['CRITICAL', 'HIGH'] }));
        navigate('/events');
      }
    },
    {
      label: 'Incident Dossiers', shortLabel: 'INC',    to: '/events',     icon: FileText,        badgeKey: 'high', section: 'secondary',
      action: () => {
        setFilters(prev => ({ ...prev, riskLevels: ['CRITICAL', 'HIGH'] }));
        navigate('/events');
      }
    },
    {
      label: 'Anomaly Detection',  shortLabel: 'ANM',   to: '/events',     icon: AlertTriangle,   badgeKey: 'anomaly', section: 'secondary',
      action: () => {
        setFilters(prev => ({ ...prev, anomalyOnly: true }));
        navigate('/events');
      }
    },
    { label: 'Analytics',         shortLabel: 'ANA',    to: '/analytics',  icon: BarChart3,       section: 'system' },
    { label: 'System Status',     shortLabel: 'SYS',    to: '/system',     icon: Server,          section: 'system' },
  ];

  const handleOpenHero = () => {
    setHeroDemoActive(true);
    setSelectedEventId('evt_hero_dahej_892');
    setIsEventDrawerOpen(true);
    navigate('/map');
  };

  const renderBadge = (badgeKey?: string) => {
    if (!badgeKey) return null;
    const count = badges[badgeKey];
    if (!count) return null;
    const isAlert = badgeKey === 'critical' || badgeKey === 'anomaly';
    return (
      <span
        style={{
          fontSize: '9px',
          fontWeight: 700,
          background: isAlert ? 'rgba(239,68,68,0.15)' : 'rgba(0,212,255,0.08)',
          color: isAlert ? '#f87171' : '#67e8f9',
          border: `1px solid ${isAlert ? 'rgba(239,68,68,0.3)' : 'rgba(0,212,255,0.2)'}`,
          padding: '1px 5px',
          borderRadius: '2px',
          lineHeight: 1.4,
          minWidth: '20px',
          textAlign: 'center',
          flexShrink: 0,
        }}
      >
        {count > 999 ? '999+' : count}
      </span>
    );
  };

  const sectionPrimary = navItems.filter(n => n.section === 'primary');
  const sectionSecondary = navItems.filter(n => n.section === 'secondary');
  const sectionSystem = navItems.filter(n => n.section === 'system');

  const renderNavItem = (item: NavItem) => {
    const Icon = item.icon;
    return (
      <NavLink
        key={`${item.to}-${item.label}`}
        to={item.to}
        onClick={item.action}
        style={({ isActive }) => ({
          display: 'flex',
          alignItems: 'center',
          justifyContent: collapsed ? 'center' : 'space-between',
          padding: collapsed ? '9px' : '7px 10px',
          borderRadius: '3px',
          fontSize: '11px',
          fontWeight: isActive ? 700 : 500,
          color: isActive ? 'var(--brand-cyan-light)' : 'var(--text-secondary)',
          backgroundColor: isActive ? 'rgba(0, 212, 255, 0.07)' : 'transparent',
          border: `1px solid ${isActive ? 'rgba(0,212,255,0.18)' : 'transparent'}`,
          textDecoration: 'none',
          transition: 'all var(--trans-fast)',
          position: 'relative',
          cursor: 'pointer',
        })}
        title={collapsed ? item.label : undefined}
      >
        {({ isActive }) => (
          <>
            {isActive && !collapsed && (
              <span className="nav-active-indicator" />
            )}
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', paddingLeft: isActive && !collapsed ? '8px' : '0' }}>
              <Icon size={14} style={{ flexShrink: 0 }} />
              {!collapsed && <span style={{ letterSpacing: '0.02em' }}>{item.label}</span>}
            </div>
            {!collapsed && renderBadge(item.badgeKey)}
          </>
        )}
      </NavLink>
    );
  };

  const renderSectionLabel = (label: string) => {
    if (collapsed) {
      return (
        <div style={{ width: '100%', height: '1px', background: 'var(--border-subtle)', margin: '6px 0' }} />
      );
    }
    return (
      <div
        style={{
          fontSize: '8px',
          fontWeight: 700,
          textTransform: 'uppercase',
          letterSpacing: '0.12em',
          color: 'var(--text-dim)',
          padding: '8px 10px 3px 10px',
        }}
      >
        {label}
      </div>
    );
  };

  const sidebarWidth = collapsed ? '46px' : '196px';

  return (
    <aside
      style={{
        width: sidebarWidth,
        minWidth: sidebarWidth,
        backgroundColor: 'var(--bg-sidebar)',
        borderRight: '1px solid var(--border-tactical)',
        display: 'flex',
        flexDirection: 'column',
        flexShrink: 0,
        transition: 'width 200ms ease, min-width 200ms ease',
        overflow: 'hidden',
        position: 'relative',
      }}
    >
      {/* Collapse toggle */}
      <button
        onClick={() => setCollapsed(c => !c)}
        style={{
          position: 'absolute',
          bottom: '12px',
          right: collapsed ? '7px' : '8px',
          width: '24px',
          height: '24px',
          borderRadius: '3px',
          background: 'rgba(0,212,255,0.07)',
          border: '1px solid var(--border-tactical)',
          color: 'var(--text-muted)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          cursor: 'pointer',
          zIndex: 10,
          transition: 'all var(--trans-fast)',
          flexShrink: 0,
        }}
        title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
      >
        {collapsed ? <ChevronRight size={12} /> : <ChevronLeft size={12} />}
      </button>

      {/* Nav content */}
      <div style={{ flex: 1, overflowY: 'auto', overflowX: 'hidden', padding: '8px 6px', paddingBottom: '48px' }}>
        {/* Primary nav */}
        {renderSectionLabel('Intelligence')}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '2px' }}>
          {sectionPrimary.map(renderNavItem)}
        </div>

        {/* Secondary nav */}
        {renderSectionLabel('Operations')}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '2px' }}>
          {sectionSecondary.map(renderNavItem)}
        </div>

        {/* System nav */}
        {renderSectionLabel('Platform')}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '2px' }}>
          {sectionSystem.map(renderNavItem)}
        </div>

        {/* Demo quick-launch — hidden when collapsed */}
        {!collapsed && (
          <div
            style={{
              margin: '12px 0 4px',
              background: 'linear-gradient(145deg, rgba(239,68,68,0.08) 0%, rgba(3,8,18,0.6) 100%)',
              border: '1px solid rgba(239,68,68,0.2)',
              borderRadius: '3px',
              padding: '10px',
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', gap: '5px', marginBottom: '5px' }}>
              <Zap size={10} style={{ color: '#f87171' }} />
              <span style={{ fontSize: '9px', fontWeight: 700, color: '#fca5a5', letterSpacing: '0.06em', textTransform: 'uppercase' }}>
                Demo Scenario
              </span>
            </div>
            <p style={{ fontSize: '10px', color: 'var(--text-muted)', lineHeight: 1.4, marginBottom: '8px' }}>
              4-week escalation at Narmada Petrochem (Simulated)
            </p>
            <button
              onClick={handleOpenHero}
              className="btn"
              style={{
                width: '100%',
                background: 'rgba(239,68,68,0.15)',
                border: '1px solid rgba(239,68,68,0.3)',
                color: '#fca5a5',
                fontSize: '10px',
                fontWeight: 600,
                padding: '4px 8px',
              }}
            >
              Launch Walkthrough
            </button>
          </div>
        )}
      </div>
    </aside>
  );
};

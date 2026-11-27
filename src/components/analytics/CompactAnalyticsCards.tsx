import React from 'react';
import { useEvents } from '../../hooks/useEvents';
import { 
  ResponsiveContainer, 
  AreaChart, 
  Area, 
  BarChart, 
  Bar, 
  XAxis, 
  YAxis, 
  Tooltip, 
  CartesianGrid, 
  Cell 
} from 'recharts';
import { TIME_SERIES_ACTIVITY } from '../../data/analytics';
import { TrendingUp, PieChart as PieIcon, ShieldAlert, Repeat } from 'lucide-react';

export const CompactAnalyticsCards: React.FC = () => {
  const { events } = useEvents();

  // 1. Source Classification Counts (Real calculated data)
  const classificationData = [
    { name: 'Industrial Fire', count: events.filter(e => e.classification === 'INDUSTRIAL_FIRE').length, color: '#ef4444' },
    { name: 'Gas Flare', count: events.filter(e => e.classification === 'GAS_FLARE').length, color: '#2563eb' },
    { name: 'Wildfire', count: events.filter(e => e.classification === 'WILDFIRE').length, color: '#ec4899' },
    { name: 'Agri Burning', count: events.filter(e => e.classification === 'AGRICULTURAL_BURNING').length, color: '#16a34a' },
    { name: 'Mining Heat', count: events.filter(e => e.classification === 'MINING').length, color: '#eab308' },
    { name: 'Other', count: events.filter(e => !['INDUSTRIAL_FIRE', 'GAS_FLARE', 'WILDFIRE', 'AGRICULTURAL_BURNING', 'MINING'].includes(e.classification)).length, color: '#94a3b8' }
  ];

  // 2. Risk Distribution Counts
  const highRisk = events.filter(e => e.riskLevel === 'CRITICAL' || e.riskLevel === 'HIGH').length;
  const mediumRisk = events.filter(e => e.riskLevel === 'MODERATE').length;
  const lowRisk = events.filter(e => e.riskLevel === 'LOW').length;

  const riskData = [
    { name: 'High', count: highRisk, color: '#ef4444' },
    { name: 'Medium', count: mediumRisk, color: '#f59e0b' },
    { name: 'Low', count: lowRisk, color: '#10b981' }
  ];

  // 3. Persistence Analysis
  const isolated = events.filter(e => (e.persistence7d || e.persistence30d || 1) <= 1).length;
  const recurring = events.filter(e => {
    const p = e.persistence7d || e.persistence30d || 1;
    return p >= 2 && p <= 4;
  }).length;
  const persistent = events.filter(e => {
    const p = e.persistence7d || e.persistence30d || 1;
    return p >= 5;
  }).length;

  const persistenceData = [
    { name: 'Isolated', count: isolated, color: '#64748b' },
    { name: 'Recurring', count: recurring, color: '#38bdf8' },
    { name: 'Persistent', count: persistent, color: '#8b5cf6' }
  ];

  return (
    <div
      style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))',
        gap: '14px'
      }}
    >
      {/* 1. Thermal Activity Trend */}
      <div className="gis-card" style={{ padding: '14px', display: 'flex', flexDirection: 'column' }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '8px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
            <TrendingUp size={14} color="var(--brand-orange)" />
            <span style={{ fontSize: '12px', fontWeight: 700, color: 'var(--text-main)' }}>
              Thermal Activity Trend
            </span>
          </div>
          <span style={{ fontSize: '10.5px', color: 'var(--text-muted)' }}>Daily Detections</span>
        </div>

        <div style={{ flex: 1, minHeight: '130px', width: '100%' }}>
          <ResponsiveContainer width="100%" height={130}>
            <AreaChart data={TIME_SERIES_ACTIVITY.slice(-14)} margin={{ top: 5, right: 5, left: -25, bottom: 0 }}>
              <defs>
                <linearGradient id="trendGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#ea580c" stopOpacity={0.25} />
                  <stop offset="95%" stopColor="#ea580c" stopOpacity={0.0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="2 2" stroke="var(--border-subtle)" />
              <XAxis dataKey="date" stroke="#94a3b8" fontSize={9.5} tickLine={false} />
              <YAxis stroke="#94a3b8" fontSize={9.5} tickLine={false} />
              <Tooltip
                contentStyle={{
                  backgroundColor: '#ffffff',
                  borderColor: 'var(--border-medium)',
                  borderRadius: '6px',
                  fontSize: '11px',
                  boxShadow: 'var(--shadow-sm)'
                }}
              />
              <Area type="monotone" dataKey="detections" stroke="#ea580c" strokeWidth={1.8} fill="url(#trendGrad)" />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* 2. Source Classification */}
      <div className="gis-card" style={{ padding: '14px', display: 'flex', flexDirection: 'column' }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '8px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
            <PieIcon size={14} color="var(--brand-primary)" />
            <span style={{ fontSize: '12px', fontWeight: 700, color: 'var(--text-main)' }}>
              Source Classification
            </span>
          </div>
          <span style={{ fontSize: '10.5px', color: 'var(--text-muted)' }}>6 Categories</span>
        </div>

        <div style={{ flex: 1, minHeight: '130px', width: '100%' }}>
          <ResponsiveContainer width="100%" height={130}>
            <BarChart data={classificationData} layout="vertical" margin={{ top: 0, right: 15, left: 20, bottom: 0 }}>
              <CartesianGrid strokeDasharray="2 2" stroke="var(--border-subtle)" horizontal={false} />
              <XAxis type="number" stroke="#94a3b8" fontSize={9} tickLine={false} />
              <YAxis type="category" dataKey="name" stroke="var(--text-secondary)" fontSize={9.5} tickLine={false} width={75} />
              <Tooltip
                contentStyle={{
                  backgroundColor: '#ffffff',
                  borderColor: 'var(--border-medium)',
                  borderRadius: '6px',
                  fontSize: '11px'
                }}
              />
              <Bar dataKey="count" radius={[0, 4, 4, 0]}>
                {classificationData.map((entry, index) => (
                  <Cell key={`cell-${index}`} fill={entry.color} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* 3. Risk Distribution */}
      <div className="gis-card" style={{ padding: '14px', display: 'flex', flexDirection: 'column' }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '8px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
            <ShieldAlert size={14} color="var(--risk-critical)" />
            <span style={{ fontSize: '12px', fontWeight: 700, color: 'var(--text-main)' }}>
              Risk Distribution
            </span>
          </div>
          <span style={{ fontSize: '10.5px', color: 'var(--text-muted)' }}>High / Med / Low</span>
        </div>

        <div style={{ flex: 1, minHeight: '130px', width: '100%' }}>
          <ResponsiveContainer width="100%" height={130}>
            <BarChart data={riskData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
              <CartesianGrid strokeDasharray="2 2" stroke="var(--border-subtle)" vertical={false} />
              <XAxis dataKey="name" stroke="var(--text-secondary)" fontSize={10} tickLine={false} />
              <YAxis stroke="#94a3b8" fontSize={9} tickLine={false} />
              <Tooltip
                contentStyle={{
                  backgroundColor: '#ffffff',
                  borderColor: 'var(--border-medium)',
                  borderRadius: '6px',
                  fontSize: '11px'
                }}
              />
              <Bar dataKey="count" radius={[4, 4, 0, 0]}>
                {riskData.map((entry, index) => (
                  <Cell key={`risk-cell-${index}`} fill={entry.color} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* 4. Persistence Analysis */}
      <div className="gis-card" style={{ padding: '14px', display: 'flex', flexDirection: 'column' }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '8px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
            <Repeat size={14} color="#8b5cf6" />
            <span style={{ fontSize: '12px', fontWeight: 700, color: 'var(--text-main)' }}>
              Persistence Analysis
            </span>
          </div>
          <span style={{ fontSize: '10.5px', color: 'var(--text-muted)' }}>Temporal Recurrence</span>
        </div>

        <div style={{ flex: 1, minHeight: '130px', width: '100%' }}>
          <ResponsiveContainer width="100%" height={130}>
            <BarChart data={persistenceData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
              <CartesianGrid strokeDasharray="2 2" stroke="var(--border-subtle)" vertical={false} />
              <XAxis dataKey="name" stroke="var(--text-secondary)" fontSize={10} tickLine={false} />
              <YAxis stroke="#94a3b8" fontSize={9} tickLine={false} />
              <Tooltip
                contentStyle={{
                  backgroundColor: '#ffffff',
                  borderColor: 'var(--border-medium)',
                  borderRadius: '6px',
                  fontSize: '11px'
                }}
              />
              <Bar dataKey="count" radius={[4, 4, 0, 0]}>
                {persistenceData.map((entry, index) => (
                  <Cell key={`persist-cell-${index}`} fill={entry.color} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
};

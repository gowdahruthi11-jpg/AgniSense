import React from 'react';
import { TIME_SERIES_ACTIVITY, CLASSIFICATION_STATS, RISK_DISTRIBUTION } from '../data/analytics';
import { 
  ResponsiveContainer, 
  BarChart, 
  Bar, 
  XAxis, 
  YAxis, 
  Tooltip, 
  CartesianGrid, 
  Legend,
  PieChart,
  Pie,
  Cell
} from 'recharts';

export const Analytics: React.FC = () => {
  return (
    <div
      style={{
        flex: 1,
        overflowY: 'auto',
        padding: '24px',
        display: 'flex',
        flexDirection: 'column',
        gap: '24px'
      }}
    >
      <div>
        <h1 style={{ fontSize: '20px', fontWeight: 800, color: '#fff' }}>
          Geospatial Intelligence Analytics
        </h1>
        <p style={{ fontSize: '12px', color: 'var(--text-muted)', marginTop: '2px' }}>
          Statistical telemetry on thermal classifications, risk distributions, and regional baseline trends
        </p>
      </div>

      {/* Top Row Charts: Activity Breakdown + Risk Distribution */}
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: '1.6fr 1fr',
          gap: '20px'
        }}
      >
        {/* Multi-Class Timeline Stacked Bar */}
        <div className="glass-panel" style={{ padding: '20px', height: '380px', display: 'flex', flexDirection: 'column' }}>
          <div style={{ marginBottom: '14px' }}>
            <h3 style={{ fontSize: '15px', fontWeight: 700, color: '#fff' }}>
              Thermal Events by Classification (Past 30 Days)
            </h3>
            <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
              Temporal distribution across 5 primary taxonomic classes
            </span>
          </div>

          <div style={{ flex: 1, width: '100%' }}>
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={TIME_SERIES_ACTIVITY} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.06)" />
                <XAxis dataKey="date" stroke="#64748b" fontSize={11} tickLine={false} />
                <YAxis stroke="#64748b" fontSize={11} tickLine={false} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: 'rgba(15, 23, 42, 0.95)',
                    borderColor: 'var(--border-medium)',
                    borderRadius: '8px',
                    fontSize: '11px',
                    color: '#fff'
                  }}
                />
                <Legend wrapperStyle={{ fontSize: '11px' }} />
                <Bar dataKey="gasFlare" stackId="a" fill="#3b82f6" name="Gas Flare" />
                <Bar dataKey="industrialFire" stackId="a" fill="#ef4444" name="Industrial Fire" />
                <Bar dataKey="mining" stackId="a" fill="#eab308" name="Mining / Kilns" />
                <Bar dataKey="agriBurn" stackId="a" fill="#22c55e" name="Agricultural Burn" />
                <Bar dataKey="wildfire" stackId="a" fill="#ec4899" name="Wildfire" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Classification Share Pie Chart */}
        <div className="glass-panel" style={{ padding: '20px', height: '380px', display: 'flex', flexDirection: 'column' }}>
          <div style={{ marginBottom: '10px' }}>
            <h3 style={{ fontSize: '15px', fontWeight: 700, color: '#fff' }}>
              Taxonomic Class Proportions
            </h3>
            <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
              Demo event classification distribution
            </span>
          </div>

          <div style={{ flex: 1, width: '100%', minHeight: '180px' }}>
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={CLASSIFICATION_STATS}
                  dataKey="count"
                  nameKey="name"
                  cx="50%"
                  cy="50%"
                  innerRadius={55}
                  outerRadius={85}
                  paddingAngle={3}
                >
                  {CLASSIFICATION_STATS.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip
                  contentStyle={{
                    backgroundColor: 'rgba(15, 23, 42, 0.95)',
                    borderColor: 'var(--border-medium)',
                    borderRadius: '8px',
                    fontSize: '11px',
                    color: '#fff'
                  }}
                />
              </PieChart>
            </ResponsiveContainer>
          </div>

          {/* Legend list */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: '6px', paddingTop: '10px', borderTop: '1px solid var(--border-subtle)' }}>
            {CLASSIFICATION_STATS.map((item) => (
              <div key={item.name} style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', fontSize: '11px' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                  <span style={{ width: '8px', height: '8px', borderRadius: '50%', backgroundColor: item.color }} />
                  <span style={{ color: 'var(--text-main)' }}>{item.name}</span>
                </div>
                <div style={{ fontWeight: 600, color: 'var(--text-secondary)' }}>
                  {item.count} ({item.percentage}%)
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Risk Distribution Breakdown */}
      <div className="glass-panel" style={{ padding: '20px' }}>
        <h3 style={{ fontSize: '15px', fontWeight: 700, color: '#fff', marginBottom: '4px' }}>
          Operational Risk Distribution
        </h3>
        <p style={{ fontSize: '11px', color: 'var(--text-muted)', marginBottom: '16px' }}>
          PRD Section 3.11: Transform multiple signals into an explainable 0–100 risk score
        </p>

        <div
          style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))',
            gap: '14px'
          }}
        >
          {RISK_DISTRIBUTION.map((r) => (
            <div
              key={r.level}
              style={{
                backgroundColor: 'rgba(15, 23, 42, 0.6)',
                border: `1px solid ${r.color}35`,
                borderRadius: '8px',
                padding: '14px 16px'
              }}
            >
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                <span style={{ fontSize: '12px', fontWeight: 700, color: r.color }}>{r.level}</span>
                <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>{r.percentage}%</span>
              </div>
              <div style={{ fontSize: '24px', fontWeight: 800, color: '#fff', marginTop: '6px' }}>
                {r.count}
              </div>
              <div
                style={{
                  width: '100%',
                  height: '4px',
                  backgroundColor: 'rgba(255,255,255,0.06)',
                  borderRadius: '2px',
                  marginTop: '10px',
                  overflow: 'hidden'
                }}
              >
                <div style={{ width: `${r.percentage}%`, height: '100%', backgroundColor: r.color }} />
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

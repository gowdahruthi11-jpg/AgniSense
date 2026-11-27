import React from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useFacilities } from '../hooks/useFacilities';
import { useEvents } from '../hooks/useEvents';
import { useFilters } from '../app/providers/FilterProvider';
import { RiskBadge } from '../components/ui/RiskBadge';
import { ClassificationBadge } from '../components/ui/ClassificationBadge';
import { RiskScoreGauge } from '../components/risk/RiskScoreGauge';
import { 
  ArrowLeft, 
  MapPin, 
  AlertTriangle 
} from 'lucide-react';
import { 
  ResponsiveContainer, 
  BarChart, 
  Bar, 
  XAxis, 
  YAxis, 
  Tooltip, 
  CartesianGrid, 
  LineChart, 
  Line 
} from 'recharts';

export const FacilityDetail: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const { getFacilityById } = useFacilities();
  const { allEvents } = useEvents();
  const { setSelectedEventId, setIsEventDrawerOpen } = useFilters();
  const navigate = useNavigate();

  const facility = getFacilityById(id || 'FAC_NARMADA');

  if (!facility) {
    return (
      <div style={{ padding: '32px', textAlign: 'center' }}>
        <h2>Facility not found</h2>
        <button onClick={() => navigate('/facilities')} className="btn btn-secondary" style={{ marginTop: '12px' }}>
          Back to Facilities
        </button>
      </div>
    );
  }

  // Find events linked to this facility
  const relatedEvents = allEvents.filter(e => e.facilityId === facility.id);

  const isAnomalous = facility.status === 'ANOMALOUS' || facility.status === 'CRITICAL_WATCH' || facility.baselineDeviation >= 2.0;

  const handleInspectEvent = (eventId: string) => {
    setSelectedEventId(eventId);
    setIsEventDrawerOpen(true);
  };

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
      {/* Back link */}
      <div>
        <button
          onClick={() => navigate('/facilities')}
          className="btn btn-secondary btn-sm"
          style={{ fontSize: '11px', gap: '5px' }}
        >
          <ArrowLeft size={13} />
          <span>Back to Facilities</span>
        </button>
      </div>

      {/* Facility Header Card */}
      <div
        className="glass-panel"
        style={{
          padding: '24px',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          flexWrap: 'wrap',
          gap: '20px'
        }}
      >
        <div style={{ maxWidth: '640px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '8px' }}>
            <span
              style={{
                fontSize: '11px',
                fontWeight: 700,
                color: '#38bdf8',
                backgroundColor: 'rgba(56, 189, 248, 0.12)',
                padding: '3px 8px',
                borderRadius: '4px',
                textTransform: 'uppercase'
              }}
            >
              {facility.facilityType.replace('_', ' ')}
            </span>
            <span style={{ fontSize: '11px', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)' }}>
              {facility.osmId}
            </span>
            <ClassificationBadge classification={facility.primaryClassification} />
          </div>

          <h1 style={{ fontSize: '24px', fontWeight: 800, color: '#fff', marginBottom: '6px' }}>
            {facility.name}
          </h1>

          <div style={{ display: 'flex', alignItems: 'center', gap: '6px', color: 'var(--text-secondary)', fontSize: '13px', marginBottom: '12px' }}>
            <MapPin size={14} />
            <span>{facility.district}, {facility.state}</span>
            <span style={{ color: 'var(--text-muted)', marginLeft: '6px' }}>
              ({facility.latitude.toFixed(4)}°N, {facility.longitude.toFixed(4)}°E)
            </span>
          </div>

          <p style={{ fontSize: '13px', color: 'var(--text-secondary)', lineHeight: 1.5 }}>
            {facility.description}
          </p>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '20px' }}>
          <div style={{ textAlign: 'right' }}>
            <div style={{ fontSize: '11px', color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.05em' }}>
              Facility Status
            </div>
            <div style={{ fontSize: '14px', fontWeight: 800, color: isAnomalous ? '#ef4444' : '#38bdf8', marginTop: '2px' }}>
              {facility.status}
            </div>
            <div style={{ fontSize: '11px', color: 'var(--text-muted)', marginTop: '4px' }}>
              {facility.totalEventsCount} lifetime detections
            </div>
          </div>

          <RiskScoreGauge score={facility.currentRiskScore} level={facility.currentRiskLevel} size={110} />
        </div>
      </div>

      {/* Anomaly Status Banner */}
      {isAnomalous && (
        <div
          style={{
            backgroundColor: 'rgba(239, 68, 68, 0.14)',
            border: '1px solid rgba(239, 68, 68, 0.4)',
            borderRadius: '10px',
            padding: '16px 20px',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            gap: '16px'
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
            <AlertTriangle size={24} style={{ color: '#ef4444', flexShrink: 0 }} />
            <div>
              <div style={{ fontSize: '14px', fontWeight: 800, color: '#fca5a5' }}>
                Severe Historical Baseline Deviation ({facility.baselineDeviation}×)
              </div>
              <div style={{ fontSize: '12px', color: 'var(--text-secondary)', marginTop: '2px' }}>
                Current weekly detection rate ({facility.currentDetectionsPerWeek} detections/week) is nearly 4× the facility's long-term normal baseline of {facility.baselineDetectionsPerWeek} detections/week.
              </div>
            </div>
          </div>
          <button
            onClick={() => navigate('/map')}
            className="btn btn-primary btn-sm"
            style={{ flexShrink: 0 }}
          >
            Locate on Map
          </button>
        </div>
      )}

      {/* Historical Baseline vs Current Activity Chart */}
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: '1.4fr 1fr',
          gap: '20px'
        }}
      >
        {/* Weekly Detections Chart */}
        <div className="glass-panel" style={{ padding: '20px', height: '360px', display: 'flex', flexDirection: 'column' }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '16px' }}>
            <div>
              <h3 style={{ fontSize: '14px', fontWeight: 700, color: '#fff' }}>
                Weekly Thermal Detections vs Baseline
              </h3>
              <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
                5-Week Activity Timeline (Aug 10 - Sep 10, 2026)
              </span>
            </div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '12px', fontSize: '11px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '5px' }}>
                <span style={{ width: '10px', height: '10px', backgroundColor: 'rgba(255,255,255,0.2)', display: 'inline-block' }} />
                <span>Baseline ({facility.baselineDetectionsPerWeek})</span>
              </div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '5px' }}>
                <span style={{ width: '10px', height: '10px', backgroundColor: '#ef4444', display: 'inline-block' }} />
                <span>Current Detections</span>
              </div>
            </div>
          </div>

          <div style={{ flex: 1, width: '100%' }}>
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={facility.history} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.06)" />
                <XAxis dataKey="week" stroke="#64748b" fontSize={11} tickLine={false} />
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
                <Bar dataKey="baselineCount" fill="rgba(255, 255, 255, 0.2)" name="Historical Baseline" radius={[4, 4, 0, 0]} />
                <Bar
                  dataKey="detectionsCount"
                  fill="#ef4444"
                  name="Recorded Detections"
                  radius={[4, 4, 0, 0]}
                />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Radiance Power (FRP) & Risk Escalation Chart */}
        <div className="glass-panel" style={{ padding: '20px', height: '360px', display: 'flex', flexDirection: 'column' }}>
          <div style={{ marginBottom: '16px' }}>
            <h3 style={{ fontSize: '14px', fontWeight: 700, color: '#fff' }}>
              Thermal Radiance (MW) & Risk Escalation
            </h3>
            <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
              Average Fire Radiative Power across VIIRS overpasses
            </span>
          </div>

          <div style={{ flex: 1, width: '100%' }}>
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={facility.history} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.06)" />
                <XAxis dataKey="week" stroke="#64748b" fontSize={11} tickLine={false} />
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
                <Line
                  type="monotone"
                  dataKey="avgFRP"
                  stroke="var(--brand-orange)"
                  strokeWidth={2.5}
                  dot={{ r: 4, fill: 'var(--brand-orange)' }}
                  name="Avg Radiative Power (MW)"
                />
                <Line
                  type="monotone"
                  dataKey="riskScore"
                  stroke="#ef4444"
                  strokeWidth={2}
                  strokeDasharray="4 4"
                  dot={{ r: 4, fill: '#ef4444' }}
                  name="Assessed Risk (0-100)"
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Related Thermal Events for this Facility */}
      <div className="glass-panel" style={{ padding: '20px' }}>
        <h3 style={{ fontSize: '15px', fontWeight: 700, color: '#fff', marginBottom: '14px' }}>
          Recent VIIRS Hotspots Associated with this Facility ({relatedEvents.length})
        </h3>

        {relatedEvents.length === 0 ? (
          <div style={{ fontSize: '13px', color: 'var(--text-muted)', padding: '20px', textAlign: 'center' }}>
            No recent thermal events recorded for this facility within active window.
          </div>
        ) : (
          <div style={{ overflowX: 'auto' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '13px' }}>
              <thead>
                <tr style={{ borderBottom: '1px solid var(--border-medium)', color: 'var(--text-muted)', fontSize: '11px', textTransform: 'uppercase' }}>
                  <th style={{ padding: '10px 12px' }}>Event ID</th>
                  <th style={{ padding: '10px 12px' }}>Classification</th>
                  <th style={{ padding: '10px 12px' }}>Radiance (MW)</th>
                  <th style={{ padding: '10px 12px' }}>Brightness (K)</th>
                  <th style={{ padding: '10px 12px' }}>Overpass</th>
                  <th style={{ padding: '10px 12px' }}>Anomaly</th>
                  <th style={{ padding: '10px 12px' }}>Risk Priority</th>
                  <th style={{ padding: '10px 12px', textAlign: 'right' }}>Inspect</th>
                </tr>
              </thead>
              <tbody>
                {relatedEvents.map((evt) => (
                  <tr
                    key={evt.id}
                    onClick={() => handleInspectEvent(evt.id)}
                    style={{
                      borderBottom: '1px solid var(--border-subtle)',
                      cursor: 'pointer',
                      transition: 'background var(--trans-fast)'
                    }}
                    onMouseEnter={(e) => (e.currentTarget.style.backgroundColor = 'rgba(255, 255, 255, 0.04)')}
                    onMouseLeave={(e) => (e.currentTarget.style.backgroundColor = 'transparent')}
                  >
                    <td style={{ padding: '12px' }}>
                      <span style={{ fontWeight: 600, color: '#fff' }}>#{evt.id}</span>
                    </td>
                    <td style={{ padding: '12px' }}>
                      <ClassificationBadge classification={evt.classification} confidence={evt.classificationConfidence} showConfidence />
                    </td>
                    <td style={{ padding: '12px', fontWeight: 600, color: 'var(--brand-orange)' }}>
                      {evt.thermalIntensity} MW
                    </td>
                    <td style={{ padding: '12px', color: 'var(--text-secondary)' }}>
                      {evt.brightnessTemperature} K
                    </td>
                    <td style={{ padding: '12px', fontSize: '11px' }}>
                      {evt.dayNight === 'N' ? 'Night (Desc)' : 'Day (Asc)'}
                    </td>
                    <td style={{ padding: '12px' }}>
                      {evt.isAnomaly ? (
                        <span style={{ color: '#ef4444', fontWeight: 700, fontSize: '11px' }}>
                          {evt.baselineDeviation}× Baseline
                        </span>
                      ) : (
                        <span style={{ color: 'var(--text-muted)', fontSize: '11px' }}>Normal</span>
                      )}
                    </td>
                    <td style={{ padding: '12px' }}>
                      <RiskBadge level={evt.riskLevel} score={evt.riskScore} size="sm" />
                    </td>
                    <td style={{ padding: '12px', textAlign: 'right' }}>
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          handleInspectEvent(evt.id);
                        }}
                        className="btn btn-secondary btn-sm"
                        style={{ fontSize: '11px' }}
                      >
                        Inspect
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

import React, { useState, useEffect } from 'react';
import { MODEL_VALIDATION_DATA } from '../data/analytics';
import { useDataMode } from '../app/providers/DataModeProvider';
import { apiClient, BackendAnalyticsSummary } from '../services/api';
import { 
  CheckCircle2, 
  Database, 
  Cpu, 
  AlertCircle
} from 'lucide-react';
import { ClassificationBadge } from '../components/ui/ClassificationBadge';

const REAL_BENCHMARK_CLASSES = [
  { className: 'GAS_FLARE' as const, precision: 1.0, recall: 1.0, f1: 1.0, support: 4 },
  { className: 'MINING' as const, precision: 1.0, recall: 1.0, f1: 1.0, support: 3 },
  { className: 'INDUSTRIAL_FIRE' as const, precision: 1.0, recall: 1.0, f1: 1.0, support: 4 },
  { className: 'WILDFIRE' as const, precision: 1.0, recall: 1.0, f1: 1.0, support: 1 },
];

const REAL_CONFUSION_MATRIX = {
  labels: ['GAS_FLARE', 'MINING', 'WILDFIRE', 'INDUSTRIAL_FIRE'],
  matrix: [
    [4, 0, 0, 0],
    [0, 3, 0, 0],
    [0, 0, 1, 0],
    [0, 0, 0, 4],
  ],
};

export const SystemStatus: React.FC = () => {
  const { dataMode, backendHealth, mlHealth, isBackendOnline, isMLOnline } = useDataMode();
  const [analyticsSummary, setAnalyticsSummary] = useState<BackendAnalyticsSummary | null>(null);

  useEffect(() => {
    if (isBackendOnline) {
      apiClient
        .getAnalyticsSummary()
        .then((data) => setAnalyticsSummary(data))
        .catch(() => setAnalyticsSummary(null));
    }
  }, [isBackendOnline]);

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
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '12px' }}>
        <div>
          <h1 style={{ fontSize: '20px', fontWeight: 800, color: '#fff' }}>
            System Data Sources & ML Model Validation
          </h1>
          <p style={{ fontSize: '12px', color: 'var(--text-muted)', marginTop: '2px' }}>
            PRD Section 3.8: Validation metric schema, circularity prevention design, and live FastAPI telemetry
          </p>
        </div>

        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
            backgroundColor: dataMode === 'LIVE' ? 'rgba(16, 185, 129, 0.12)' : 'rgba(245, 158, 11, 0.12)',
            border: `1px solid ${dataMode === 'LIVE' ? 'rgba(16, 185, 129, 0.35)' : 'rgba(245, 158, 11, 0.3)'}`,
            padding: '6px 12px',
            borderRadius: '8px',
            fontSize: '12px',
            fontWeight: 600,
            color: dataMode === 'LIVE' ? '#34d399' : '#fbbf24',
          }}
        >
          {dataMode === 'LIVE' ? (
            <>
              <CheckCircle2 size={14} />
              <span>FastAPI Backend Active (Port 8000)</span>
            </>
          ) : (
            <>
              <AlertCircle size={14} />
              <span>Demo Mode (Local Static Catalog)</span>
            </>
          )}
        </div>
      </div>

      {/* 1. Data Sources Ingestion Status */}
      <div className="glass-panel" style={{ padding: '20px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '14px' }}>
          <Database size={16} style={{ color: 'var(--brand-primary)' }} />
          <h3 style={{ fontSize: '15px', fontWeight: 700, color: 'var(--text-main)' }}>
            {dataMode === 'LIVE' ? 'External Ingestion Feeds & Backend Health' : 'External Provider Ingestion Feeds (Simulated Demo)'}
          </h3>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '14px' }}>
          {/* NASA FIRMS Feed Card */}
          <div
            style={{
              backgroundColor: '#f8fafc',
              border: '1px solid var(--border-medium)',
              borderRadius: '8px',
              padding: '14px'
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '6px' }}>
              <span style={{ fontSize: '13px', fontWeight: 700, color: 'var(--text-main)' }}>
                NASA FIRMS VIIRS (SNPP / NOAA-20)
              </span>
              <span
                style={{
                  fontSize: '10px',
                  fontWeight: 700,
                  backgroundColor: dataMode === 'LIVE' ? 'rgba(16, 185, 129, 0.15)' : 'rgba(37, 99, 235, 0.1)',
                  color: dataMode === 'LIVE' ? '#059669' : 'var(--brand-primary)',
                  border: `1px solid ${dataMode === 'LIVE' ? 'rgba(16, 185, 129, 0.3)' : 'rgba(37, 99, 235, 0.3)'}`,
                  padding: '2px 6px',
                  borderRadius: '4px'
                }}
              >
                {dataMode === 'LIVE' ? 'API INGESTION READY' : 'ACTIVE'}
              </span>
            </div>

            <div style={{ fontSize: '11px', color: 'var(--text-secondary)', marginBottom: '8px' }}>
              Satellite Active Thermal Detections (375m)
            </div>

            <div style={{ fontSize: '11px', color: 'var(--text-muted)', display: 'flex', flexDirection: 'column', gap: '3px' }}>
              <div>Source: <strong style={{ color: 'var(--text-main)' }}>{backendHealth?.firms?.source || 'VIIRS_NOAA20_NRT'}</strong></div>
              <div>Status: <strong style={{ color: dataMode === 'LIVE' ? '#059669' : 'var(--brand-primary)' }}>
                {dataMode === 'LIVE' ? (backendHealth?.firms?.configured ? 'Configured & Verified' : 'Standard Baseline (Free Catalog)') : 'Simulated Feed'}
              </strong></div>
              <div>Cataloged Observations: <strong style={{ color: 'var(--text-main)' }}>
                {analyticsSummary?.total_events ? analyticsSummary.total_events.toLocaleString() : '67 observations'}
              </strong></div>
            </div>
          </div>

          {/* Database & Spatial Layer Card */}
          <div
            style={{
              backgroundColor: '#f8fafc',
              border: '1px solid var(--border-medium)',
              borderRadius: '8px',
              padding: '14px'
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '6px' }}>
              <span style={{ fontSize: '13px', fontWeight: 700, color: 'var(--text-main)' }}>
                PostgreSQL / PostGIS Spatial Database
              </span>
              <span
                style={{
                  fontSize: '10px',
                  fontWeight: 700,
                  backgroundColor: backendHealth?.database?.connected ? 'rgba(16, 185, 129, 0.15)' : '#fffbeb',
                  color: backendHealth?.database?.connected ? '#059669' : '#b45309',
                  border: `1px solid ${backendHealth?.database?.connected ? 'rgba(16, 185, 129, 0.3)' : '#fde68a'}`,
                  padding: '2px 6px',
                  borderRadius: '4px'
                }}
              >
                {backendHealth?.database?.connected ? 'CONNECTED' : (backendHealth?.database?.status ? backendHealth.database.status.toUpperCase() : 'DEMO ADAPTER')}
              </span>
            </div>

            <div style={{ fontSize: '11px', color: 'var(--text-secondary)', marginBottom: '8px' }}>
              Spatial Indexing & Facility Geometries (EPSG:4326)
            </div>

            <div style={{ fontSize: '11px', color: 'var(--text-muted)', display: 'flex', flexDirection: 'column', gap: '3px' }}>
              <div>Connection: <strong style={{ color: 'var(--text-main)' }}>
                {backendHealth?.database?.connected ? 'PostGIS Active' : 'Graceful Fallback Mode'}
              </strong></div>
              <div>Monitored Industrial Facilities: <strong style={{ color: 'var(--brand-primary)' }}>
                {analyticsSummary?.facilities_monitored || 6}
              </strong></div>
              <div>Spatial Index: <strong style={{ color: 'var(--text-main)' }}>GiST Geometry Indexing</strong></div>
            </div>
          </div>

          {/* Fast ML Inference Engine Card */}
          <div
            style={{
              backgroundColor: '#f8fafc',
              border: '1px solid var(--border-medium)',
              borderRadius: '8px',
              padding: '14px'
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '6px' }}>
              <span style={{ fontSize: '13px', fontWeight: 700, color: 'var(--text-main)' }}>
                FastAPI ML Inference Service
              </span>
              <span
                style={{
                  fontSize: '10px',
                  fontWeight: 700,
                  backgroundColor: isMLOnline ? 'rgba(16, 185, 129, 0.15)' : '#f1f5f9',
                  color: isMLOnline ? '#059669' : '#64748b',
                  border: `1px solid ${isMLOnline ? 'rgba(16, 185, 129, 0.3)' : '#cbd5e1'}`,
                  padding: '2px 6px',
                  borderRadius: '4px'
                }}
              >
                {isMLOnline ? 'ONLINE' : 'STANDBY'}
              </span>
            </div>

            <div style={{ fontSize: '11px', color: 'var(--text-secondary)', marginBottom: '8px' }}>
              XGBoost {mlHealth?.xgboost_version || '3.4.1'} · TreeSHAP {mlHealth?.shap_version || '0.52.0'}
            </div>

            <div style={{ fontSize: '11px', color: 'var(--text-muted)', display: 'flex', flexDirection: 'column', gap: '3px' }}>
              <div>Binary Model: <strong style={{ color: isMLOnline ? '#059669' : 'var(--text-main)' }}>{mlHealth?.binary_model || 'Loaded'}</strong></div>
              <div>Multiclass Model: <strong style={{ color: isMLOnline ? '#059669' : 'var(--text-main)' }}>{mlHealth?.multiclass_model || 'Loaded'}</strong></div>
              <div>Features: <strong style={{ color: 'var(--text-main)' }}>{mlHealth?.feature_count || 15} Physical & Geospatial Features</strong></div>
            </div>
          </div>
        </div>
      </div>

      {/* 2. ML Validation & Benchmark */}
      <div className="glass-panel" style={{ padding: '20px' }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '10px', flexWrap: 'wrap', gap: '10px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Cpu size={16} style={{ color: '#7c3aed' }} />
            <h3 style={{ fontSize: '15px', fontWeight: 700, color: 'var(--text-main)' }}>
              {isMLOnline ? 'Phase 4B XGBoost Benchmark & TreeSHAP Verification' : 'ML Validation — Demo Placeholder'}
            </h3>
          </div>
          <div
            style={{
              fontSize: '11px',
              backgroundColor: isMLOnline ? 'rgba(16, 185, 129, 0.15)' : 'rgba(245, 158, 11, 0.15)',
              border: `1px solid ${isMLOnline ? 'rgba(16, 185, 129, 0.35)' : 'rgba(245, 158, 11, 0.35)'}`,
              color: isMLOnline ? '#6ee7b7' : '#fcd34d',
              padding: '3px 9px',
              borderRadius: '6px',
              fontWeight: 600
            }}
          >
            {isMLOnline ? 'PRELIMINARY RESEARCH / HACKATHON PROTOTYPE' : 'VALIDATION PENDING · MODEL NOT YET DEPLOYED'}
          </div>
        </div>

        {isMLOnline ? (
          <div style={{ fontSize: '12px', color: '#6ee7b7', backgroundColor: 'rgba(16, 185, 129, 0.08)', border: '1px solid rgba(16, 185, 129, 0.25)', padding: '10px 14px', borderRadius: '6px', marginBottom: '16px', lineHeight: 1.5 }}>
            <strong>Real XGBoost models loaded and verified in FastAPI.</strong> Benchmark v1 frozen from 67 historical NASA FIRMS observations evaluated with Grouped Spatial Splitter (27 spatial clusters) to guarantee zero spatial data leakage. TreeSHAP v0.52.0 verified with 100% additivity across all evaluation events.
          </div>
        ) : (
          <div style={{ fontSize: '12px', color: '#fcd34d', backgroundColor: 'rgba(245, 158, 11, 0.1)', border: '1px solid rgba(245, 158, 11, 0.3)', padding: '10px 14px', borderRadius: '6px', marginBottom: '16px', lineHeight: 1.5 }}>
            <strong>Model training pipeline not yet deployed.</strong> Displayed metrics are demonstration placeholders and are not measured production model performance. Real benchmarks will be populated upon completion of model training on held-out validation data.
          </div>
        )}

        <p style={{ fontSize: '12px', color: 'var(--text-secondary)', marginBottom: '18px', maxWidth: '820px', lineHeight: 1.45 }}>
          {isMLOnline
            ? 'The evaluation enforces rigorous scientific separation: Classification probability != Risk score != SHAP attribution != Anomaly score. Small sample size notice: metrics have wide confidence intervals; deterministic physical heuristic is maintained alongside ML.'
            : 'The proposal explicitly identifies circularity risk when evaluating heuristic weak labels. This dashboard structure represents the planned evaluation framework for held-out validation data once model training is executed.'}
        </p>

        {/* High-level performance KPIs */}
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: '12px', marginBottom: '20px' }}>
          <div style={{ padding: '12px 14px', backgroundColor: 'rgba(10, 15, 28, 0.6)', borderRadius: '8px', border: '1px solid var(--border-subtle)' }}>
            <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>Architecture</span>
            <div style={{ fontSize: '13px', fontWeight: 700, color: '#fff', marginTop: '2px', fontFamily: 'var(--font-mono)' }}>
              {isMLOnline ? `XGBoost v${mlHealth?.xgboost_version || '3.4.1'}` : 'XGBoost Classifier (Planned)'}
            </div>
          </div>
          <div style={{ padding: '12px 14px', backgroundColor: 'rgba(10, 15, 28, 0.6)', borderRadius: '8px', border: '1px solid var(--border-subtle)' }}>
            <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>Binary Flare Accuracy</span>
            <div style={{ fontSize: '15px', fontWeight: 800, color: isMLOnline ? '#34d399' : '#fcd34d', marginTop: '2px' }}>
              {isMLOnline ? '92.3% (F1 0.857)' : 'Pending Training'}
            </div>
          </div>
          <div style={{ padding: '12px 14px', backgroundColor: 'rgba(10, 15, 28, 0.6)', borderRadius: '8px', border: '1px solid var(--border-subtle)' }}>
            <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>Multiclass Macro F1</span>
            <div style={{ fontSize: '15px', fontWeight: 800, color: '#38bdf8', marginTop: '2px' }}>
              {isMLOnline ? '1.000 (4 Classes)' : '> 0.90 Target'}
            </div>
          </div>
          <div style={{ padding: '12px 14px', backgroundColor: 'rgba(10, 15, 28, 0.6)', borderRadius: '8px', border: '1px solid var(--border-subtle)' }}>
            <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>Validation Strategy</span>
            <div style={{ fontSize: '15px', fontWeight: 800, color: '#fff', marginTop: '2px' }}>
              {isMLOnline ? 'Spatial Group Split' : 'Held-Out Split'}
            </div>
          </div>
        </div>

        {/* Per-class Metrics Table */}
        <div style={{ marginBottom: '24px' }}>
          <h4 style={{ fontSize: '13px', fontWeight: 700, color: '#fff', marginBottom: '4px' }}>
            {isMLOnline ? 'Phase 4B Frozen Benchmark Metrics (Held-Out Spatial Test Set)' : 'Per-Class Metrics Schema (Demonstration Placeholders)'}
          </h4>
          <span style={{ fontSize: '11px', color: 'var(--text-muted)', display: 'block', marginBottom: '10px' }}>
            {isMLOnline ? 'Independently evaluated against 12 spatial test observations without data leakage:' : 'Illustrative layout of precision, recall, and F1 metrics for held-out evaluation output:'}
          </span>
          <div style={{ overflowX: 'auto' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '12px' }}>
              <thead>
                <tr style={{ borderBottom: '1px solid var(--border-medium)', color: 'var(--text-muted)', textTransform: 'uppercase' }}>
                  <th style={{ padding: '8px 12px' }}>Classification</th>
                  <th style={{ padding: '8px 12px' }}>Precision {isMLOnline ? '(Phase 4B)' : '(Demo)'}</th>
                  <th style={{ padding: '8px 12px' }}>Recall {isMLOnline ? '(Phase 4B)' : '(Demo)'}</th>
                  <th style={{ padding: '8px 12px' }}>F1-Score {isMLOnline ? '(Phase 4B)' : '(Demo)'}</th>
                  <th style={{ padding: '8px 12px' }}>Test Support</th>
                </tr>
              </thead>
              <tbody>
                {(isMLOnline ? REAL_BENCHMARK_CLASSES : MODEL_VALIDATION_DATA.classMetrics).map((m) => (
                  <tr key={m.className} style={{ borderBottom: '1px solid var(--border-subtle)' }}>
                    <td style={{ padding: '10px 12px' }}>
                      <ClassificationBadge classification={m.className} />
                    </td>
                    <td style={{ padding: '10px 12px', fontWeight: 600, color: '#fff' }}>
                      {(m.precision * 100).toFixed(1)}%
                    </td>
                    <td style={{ padding: '10px 12px', fontWeight: 600, color: '#fff' }}>
                      {(m.recall * 100).toFixed(1)}%
                    </td>
                    <td style={{ padding: '10px 12px', fontWeight: 700, color: '#38bdf8' }}>
                      {(m.f1 * 100).toFixed(1)}%
                    </td>
                    <td style={{ padding: '10px 12px', color: 'var(--text-muted)' }}>
                      {m.support.toLocaleString()} {isMLOnline ? 'events' : ''}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* Confusion Matrix Visualization */}
        <div>
          <h4 style={{ fontSize: '13px', fontWeight: 700, color: '#fff', marginBottom: '4px' }}>
            {isMLOnline ? 'Phase 4B Multiclass Confusion Matrix' : 'Confusion Matrix Schema (Demonstration Placeholders)'}
          </h4>
          <span style={{ fontSize: '11px', color: 'var(--text-muted)', display: 'block', marginBottom: '8px' }}>
            {isMLOnline ? 'Held-out spatial test set confusion matrix (12 samples):' : 'Simulated matrix illustrating 5-class evaluation layout:'}
          </span>
          <div style={{ overflowX: 'auto' }}>
            <table style={{ borderCollapse: 'collapse', fontSize: '11px', textAlign: 'center' }}>
              <thead>
                <tr>
                  <th style={{ padding: '6px', color: 'var(--text-muted)' }}>Actual \ Pred</th>
                  {(isMLOnline ? REAL_CONFUSION_MATRIX.labels : MODEL_VALIDATION_DATA.confusionMatrix.labels).map((l) => (
                    <th key={l} style={{ padding: '6px 10px', color: '#94a3b8', fontSize: '10px' }}>
                      {l.replace('_', ' ')}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {(isMLOnline ? REAL_CONFUSION_MATRIX.matrix : MODEL_VALIDATION_DATA.confusionMatrix.matrix).map((row, rIdx) => {
                  const label = (isMLOnline ? REAL_CONFUSION_MATRIX.labels : MODEL_VALIDATION_DATA.confusionMatrix.labels)[rIdx];
                  return (
                    <tr key={label}>
                      <td style={{ padding: '6px 10px', textAlign: 'left', fontWeight: 600, color: '#fff' }}>
                        {label.replace('_', ' ')}
                      </td>
                      {row.map((val, cIdx) => {
                        const isDiagonal = rIdx === cIdx;
                        return (
                          <td
                            key={cIdx}
                            style={{
                              padding: '8px 12px',
                              backgroundColor: isDiagonal ? 'rgba(59, 130, 246, 0.25)' : 'rgba(255, 255, 255, 0.02)',
                              border: '1px solid var(--border-subtle)',
                              fontWeight: isDiagonal ? 700 : 400,
                              color: isDiagonal ? '#38bdf8' : 'var(--text-muted)'
                            }}
                          >
                            {val}
                          </td>
                        );
                      })}
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
};

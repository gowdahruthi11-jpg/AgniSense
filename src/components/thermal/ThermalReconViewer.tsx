import React, { useRef, useEffect, useState, useCallback } from 'react';
import { ThermalEvent } from '../../types';
import { X, ZoomIn, Crosshair, Camera, Download, RotateCcw, Thermometer } from 'lucide-react';

type Palette = 'IRON' | 'FLIR' | 'INFERNO' | 'RAINBOW';
type ZoomLevel = 1 | 2 | 4;

interface ThermalReconViewerProps {
  event: ThermalEvent;
  onClose: () => void;
}

// Thermal palette definitions (RGB gradient stops at positions 0-255)
const PALETTES: Record<Palette, Array<[number, number, number, number]>> = {
  IRON: [
    [0, 0, 0, 0], [60, 0, 0, 130], [128, 60, 0, 200],
    [190, 180, 30, 0], [220, 255, 180, 60], [255, 255, 255, 255],
  ],
  FLIR: [
    [0, 20, 20, 80], [64, 0, 60, 160], [128, 120, 0, 200],
    [192, 255, 140, 0], [230, 255, 255, 80], [255, 255, 255, 255],
  ],
  INFERNO: [
    [0, 0, 0, 4], [64, 40, 11, 84], [128, 155, 23, 78],
    [192, 240, 100, 20], [230, 255, 220, 10], [255, 252, 255, 164],
  ],
  RAINBOW: [
    [0, 0, 0, 128], [51, 0, 0, 255], [102, 0, 255, 255],
    [153, 0, 255, 0], [204, 255, 255, 0], [255, 255, 0, 0],
  ],
};

function getPaletteColor(palette: Palette, t: number): [number, number, number] {
  const stops = PALETTES[palette];
  const v = t * 255;
  let s0 = stops[0], s1 = stops[stops.length - 1];
  for (let i = 0; i < stops.length - 1; i++) {
    if (v >= stops[i][0] && v <= stops[i + 1][0]) {
      s0 = stops[i]; s1 = stops[i + 1]; break;
    }
  }
  const frac = s1[0] === s0[0] ? 0 : (v - s0[0]) / (s1[0] - s0[0]);
  return [
    Math.round(s0[1] + (s1[1] - s0[1]) * frac),
    Math.round(s0[2] + (s1[2] - s0[2]) * frac),
    Math.round(s0[3] + (s1[3] - s0[3]) * frac),
  ];
}

function renderThermalCanvas(
  canvas: HTMLCanvasElement,
  event: ThermalEvent,
  palette: Palette,
  zoom: ZoomLevel
) {
  const ctx = canvas.getContext('2d');
  if (!ctx) return;

  const W = canvas.width;
  const H = canvas.height;

  // Background
  ctx.fillStyle = '#050105';
  ctx.fillRect(0, 0, W, H);

  // FIRMS-derived thermal visualization using actual FRP + brightness
  const frp = event.thermalIntensity;
  const brightness = event.brightnessTemperature;
  const t31 = event.evidence?.firmsViirs?.brightnessT31 || 295;

  // Normalize thermal intensity for visualization
  // FRP range roughly 0-2000 MW for industrial / flare events
  const frpNorm = Math.min(frp / 500, 1.0);
  const tempNorm = Math.min((brightness - 280) / 200, 1.0);
  const bgTempNorm = Math.min((t31 - 260) / 80, 1.0);

  const imageData = ctx.createImageData(W, H);
  const data = imageData.data;

  const cx = W / 2;
  const cy = H / 2;

  // Render each pixel based on FIRMS-derived values
  for (let y = 0; y < H; y++) {
    for (let x = 0; x < W; x++) {
      const dx = (x - cx) / (W * 0.35 * zoom);
      const dy = (y - cy) / (H * 0.35 * zoom);
      const dist = Math.sqrt(dx * dx + dy * dy);

      // Multiple Gaussian blobs to simulate hotspot morphology
      const hotspot1 = Math.exp(-dist * dist * 6);
      const hotspot2 = Math.exp(-Math.pow(Math.sqrt((x - cx * 0.85) ** 2 / (W * 0.12) ** 2 + (y - cy * 1.05) ** 2 / (H * 0.1) ** 2), 2) * 4);

      // Combine: core from FRP, diffuse from temperature
      const core = hotspot1 * frpNorm * 0.85;
      const diffuse = hotspot2 * tempNorm * 0.4;
      const ambient = bgTempNorm * 0.08;

      // Slight spatial variation (structured noise based on position)
      const noise = (Math.sin(x * 0.4 + y * 0.3) * 0.5 + 0.5) * 0.04;

      const thermal = Math.min(1.0, core + diffuse + ambient + noise);

      const [r, g, b] = getPaletteColor(palette, thermal);
      const idx = (y * W + x) * 4;
      data[idx]     = r;
      data[idx + 1] = g;
      data[idx + 2] = b;
      data[idx + 3] = 255;
    }
  }

  ctx.putImageData(imageData, 0, 0);

  // Tactical crosshair overlay
  const crossColor = 'rgba(0, 212, 255, 0.7)';
  ctx.strokeStyle = crossColor;
  ctx.lineWidth = 1;
  ctx.setLineDash([4, 6]);

  // Horizontal
  ctx.beginPath();
  ctx.moveTo(cx - 60, cy);
  ctx.lineTo(cx - 12, cy);
  ctx.moveTo(cx + 12, cy);
  ctx.lineTo(cx + 60, cy);
  ctx.stroke();

  // Vertical
  ctx.beginPath();
  ctx.moveTo(cx, cy - 60);
  ctx.lineTo(cx, cy - 12);
  ctx.moveTo(cx, cy + 12);
  ctx.lineTo(cx, cy + 60);
  ctx.stroke();

  // Center ring
  ctx.setLineDash([]);
  ctx.beginPath();
  ctx.arc(cx, cy, 10, 0, 2 * Math.PI);
  ctx.strokeStyle = 'rgba(0, 212, 255, 0.5)';
  ctx.lineWidth = 1;
  ctx.stroke();

  // Target lock label
  ctx.font = '9px JetBrains Mono, monospace';
  ctx.fillStyle = 'rgba(0, 212, 255, 0.7)';
  ctx.textAlign = 'center';
  ctx.fillText('[ TARGET LOCK // FIRMS ]', cx, cy + 28);

  // Corner tactical brackets
  const bLen = 16;
  ctx.strokeStyle = 'rgba(0, 212, 255, 0.4)';
  ctx.lineWidth = 1.5;
  ctx.setLineDash([]);
  const margin = 16;
  // TL
  ctx.beginPath(); ctx.moveTo(margin + bLen, margin); ctx.lineTo(margin, margin); ctx.lineTo(margin, margin + bLen); ctx.stroke();
  // TR
  ctx.beginPath(); ctx.moveTo(W - margin - bLen, margin); ctx.lineTo(W - margin, margin); ctx.lineTo(W - margin, margin + bLen); ctx.stroke();
  // BL
  ctx.beginPath(); ctx.moveTo(margin + bLen, H - margin); ctx.lineTo(margin, H - margin); ctx.lineTo(margin, H - margin - bLen); ctx.stroke();
  // BR
  ctx.beginPath(); ctx.moveTo(W - margin - bLen, H - margin); ctx.lineTo(W - margin, H - margin); ctx.lineTo(W - margin, H - margin - bLen); ctx.stroke();
}

export const ThermalReconViewer: React.FC<ThermalReconViewerProps> = ({ event, onClose }) => {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [palette, setPalette] = useState<Palette>('IRON');
  const [zoom, setZoom] = useState<ZoomLevel>(1);
  const [captureMsg, setCaptureMsg] = useState('');

  const renderCanvas = useCallback(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    renderThermalCanvas(canvas, event, palette, zoom);
  }, [event, palette, zoom]);

  useEffect(() => {
    renderCanvas();
  }, [renderCanvas]);

  const handleCapture = () => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const link = document.createElement('a');
    link.download = `agnisense_thermal_${event.id}_${Date.now()}.png`;
    link.href = canvas.toDataURL('image/png');
    link.click();
    setCaptureMsg('Image captured');
    setTimeout(() => setCaptureMsg(''), 2000);
  };

  const handleExportEvidence = () => {
    const lines = [
      `AGNISENSE AI — THERMAL EVENT EVIDENCE SUMMARY`,
      `Event ID: ${event.id}`,
      `Source Event ID: ${event.sourceEventId}`,
      `Latitude: ${event.latitude}`,
      `Longitude: ${event.longitude}`,
      `Acquisition Time: ${event.observedAt}`,
      `Satellite: ${event.evidence?.firmsViirs?.satellite || 'Unknown'}`,
      `Instrument: VIIRS`,
      `FRP (MW): ${event.thermalIntensity}`,
      `Brightness Temp T4 (K): ${event.brightnessTemperature}`,
      `Brightness Temp T31 (K): ${event.evidence?.firmsViirs?.brightnessT31 || 'N/A'}`,
      `Confidence: ${event.confidence}`,
      `Day/Night: ${event.dayNight}`,
      `Classification: ${event.classification}`,
      `Risk Level: ${event.riskLevel}`,
      `Risk Score: ${event.riskScore}`,
      `Anomaly: ${event.isAnomaly ? 'YES' : 'NO'}`,
      `Baseline Deviation: ${event.baselineDeviation.toFixed(2)}x`,
      ``,
      `NOTE: Thermal signature visualization is FIRMS-derived — not raw satellite imagery.`,
      `Source: NASA FIRMS / VIIRS Active Fire product.`,
      `Exported by AgniSense AI Phase 9 Command Center`,
    ];
    const blob = new Blob([lines.join('\n')], { type: 'text/plain' });
    const link = document.createElement('a');
    link.download = `agnisense_evidence_${event.id}.txt`;
    link.href = URL.createObjectURL(blob);
    link.click();
    setCaptureMsg('Evidence exported');
    setTimeout(() => setCaptureMsg(''), 2000);
  };

  const acqDate = event.observedAt ? new Date(event.observedAt).toISOString().replace('T', ' ').substring(0, 16) + ' UTC' : 'N/A';
  const satellite = event.evidence?.firmsViirs?.satellite || 'SNPP/VIIRS';
  const t31 = event.evidence?.firmsViirs?.brightnessT31;

  return (
    <div
      style={{
        position: 'fixed', inset: 0, zIndex: 400,
        background: 'rgba(0, 0, 0, 0.88)',
        display: 'flex', alignItems: 'center', justifyContent: 'center',
        backdropFilter: 'blur(4px)',
        animation: 'fadeIn 0.2s ease forwards',
      }}
      onClick={(e) => { if (e.target === e.currentTarget) onClose(); }}
    >
      <div
        style={{
          background: 'var(--bg-surface)',
          border: '1px solid rgba(0,212,255,0.2)',
          borderRadius: '4px',
          width: '820px',
          maxWidth: '96vw',
          maxHeight: '92vh',
          display: 'flex',
          flexDirection: 'column',
          overflow: 'hidden',
          boxShadow: '0 32px 80px rgba(0,0,0,0.8), 0 0 40px rgba(0,212,255,0.08)',
          animation: 'fadeInScale 0.25s ease forwards',
        }}
      >
        {/* ── HEADER ────────────────────────────────────────────── */}
        <div
          style={{
            display: 'flex', alignItems: 'center', justifyContent: 'space-between',
            padding: '10px 16px',
            background: 'rgba(0,0,0,0.3)',
            borderBottom: '1px solid rgba(0,212,255,0.12)',
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <div
              style={{
                background: 'rgba(249,115,22,0.15)', border: '1px solid rgba(249,115,22,0.3)',
                borderRadius: '2px', width: '28px', height: '28px',
                display: 'flex', alignItems: 'center', justifyContent: 'center',
              }}
            >
              <Thermometer size={14} style={{ color: '#f97316' }} />
            </div>
            <div>
              <div style={{ fontFamily: 'var(--font-display)', fontSize: '11px', fontWeight: 600, color: '#f97316', letterSpacing: '0.1em' }}>
                THERMAL RECONNAISSANCE VIEWER
              </div>
              <div style={{ fontFamily: 'var(--font-mono)', fontSize: '9px', color: 'var(--text-muted)', letterSpacing: '0.04em' }}>
                {event.id}
              </div>
            </div>
          </div>
          <button
            onClick={onClose}
            style={{ background: 'none', border: 'none', color: 'var(--text-muted)', cursor: 'pointer', display: 'flex', alignItems: 'center', justifyContent: 'center', padding: '4px' }}
          >
            <X size={16} />
          </button>
        </div>

        {/* ── MAIN CONTENT ──────────────────────────────────────── */}
        <div style={{ display: 'flex', flex: 1, overflow: 'hidden' }}>
          {/* Canvas */}
          <div style={{ flex: 1, position: 'relative', background: '#050105' }}>
            {/* Disclaimer banner */}
            <div
              style={{
                position: 'absolute', top: 0, left: 0, right: 0, zIndex: 10,
                background: 'rgba(0,0,0,0.75)',
                borderBottom: '1px solid rgba(0,212,255,0.1)',
                padding: '4px 12px',
                display: 'flex', alignItems: 'center', gap: '6px',
              }}
            >
              <span style={{ fontSize: '8px', fontWeight: 700, color: '#22d3ee', letterSpacing: '0.1em', textTransform: 'uppercase' }}>
                THERMAL SIGNATURE VISUALIZATION — FIRMS-DERIVED
              </span>
              <span style={{ fontSize: '8px', color: 'var(--text-dim)', letterSpacing: '0.04em' }}>
                · Not raw sensor imagery · Based on FRP + Brightness Temperature measurements
              </span>
            </div>

            {/* Coordinate overlay (top-left) */}
            <div
              style={{
                position: 'absolute', top: '32px', left: '12px', zIndex: 10,
                background: 'rgba(0,0,0,0.7)', border: '1px solid rgba(0,212,255,0.15)',
                borderRadius: '3px', padding: '6px 10px',
              }}
            >
              <div style={{ fontFamily: 'var(--font-mono)', fontSize: '10px', color: '#67e8f9', lineHeight: 1.6 }}>
                <div>LAT: {event.latitude.toFixed(5)}° N</div>
                <div>LNG: {event.longitude.toFixed(5)}° E</div>
              </div>
            </div>

            {/* Thermal readout (top-right) */}
            <div
              style={{
                position: 'absolute', top: '32px', right: '12px', zIndex: 10,
                background: 'rgba(0,0,0,0.7)', border: '1px solid rgba(249,115,22,0.2)',
                borderRadius: '3px', padding: '6px 10px',
              }}
            >
              <div style={{ fontFamily: 'var(--font-mono)', fontSize: '10px', color: '#fb923c', lineHeight: 1.6 }}>
                <div>ZOOM: {zoom}×</div>
                <div>PEAK FRP: {event.thermalIntensity} MW</div>
                <div>BRIGHT T4: {event.brightnessTemperature} K</div>
                {t31 && <div>BRIGHT T31: {t31} K</div>}
              </div>
            </div>

            <canvas
              ref={canvasRef}
              width={560}
              height={400}
              style={{ width: '100%', height: '100%', display: 'block', objectFit: 'contain', imageRendering: zoom > 1 ? 'pixelated' : 'auto' }}
            />
          </div>

          {/* Right: Telemetry panel */}
          <div
            style={{
              width: '200px',
              flexShrink: 0,
              background: 'rgba(0,0,0,0.3)',
              borderLeft: '1px solid rgba(0,212,255,0.1)',
              overflowY: 'auto',
              padding: '12px',
              display: 'flex',
              flexDirection: 'column',
              gap: '14px',
            }}
          >
            <div>
              <div style={{ fontSize: '8px', fontWeight: 700, letterSpacing: '0.12em', color: '#22d3ee', textTransform: 'uppercase', marginBottom: '8px', borderBottom: '1px solid rgba(0,212,255,0.1)', paddingBottom: '4px' }}>
                TELEMETRY
              </div>
              <TelemetryRow label="ACQUISITION" value={acqDate} />
              <TelemetryRow label="SATELLITE" value={satellite} />
              <TelemetryRow label="INSTRUMENT" value="VIIRS" />
              <TelemetryRow label="FRP" value={`${event.thermalIntensity} MW`} highlight />
              <TelemetryRow label="BRIGHT T4" value={`${event.brightnessTemperature} K`} highlight />
              {t31 ? (
                <TelemetryRow label="BRIGHT T31" value={`${t31} K`} />
              ) : (
                <TelemetryRow label="BRIGHT T31" value="N/A" dim />
              )}
              <TelemetryRow label="CONFIDENCE" value={event.confidence.toUpperCase()} />
              <TelemetryRow label="DAY/NIGHT" value={event.dayNight === 'D' ? 'Daytime' : 'Nighttime'} />
            </div>

            <div>
              <div style={{ fontSize: '8px', fontWeight: 700, letterSpacing: '0.12em', color: '#22d3ee', textTransform: 'uppercase', marginBottom: '8px', borderBottom: '1px solid rgba(0,212,255,0.1)', paddingBottom: '4px' }}>
                AI ASSESSMENT
              </div>
              <TelemetryRow label="CLASSIFICATION" value={event.classification.replace(/_/g, ' ')} />
              <TelemetryRow label="RISK LEVEL" value={event.riskLevel} highlight={event.riskLevel === 'CRITICAL' || event.riskLevel === 'HIGH'} />
              <TelemetryRow label="RISK SCORE" value={`${event.riskScore}/100`} />
              <TelemetryRow label="ANOMALY" value={event.isAnomaly ? `YES (${event.baselineDeviation.toFixed(1)}×)` : 'NO'} highlight={event.isAnomaly} />
            </div>

            {event.facilityName && (
              <div>
                <div style={{ fontSize: '8px', fontWeight: 700, letterSpacing: '0.12em', color: '#22d3ee', textTransform: 'uppercase', marginBottom: '8px', borderBottom: '1px solid rgba(0,212,255,0.1)', paddingBottom: '4px' }}>
                  NEAREST FACILITY
                </div>
                <TelemetryRow label="FACILITY" value={event.facilityName} />
                {event.facilityDistanceKm !== undefined && (
                  <TelemetryRow label="DISTANCE" value={`${event.facilityDistanceKm.toFixed(2)} km`} />
                )}
              </div>
            )}

            {/* Data disclaimer */}
            <div
              style={{
                fontSize: '8px', color: 'var(--text-dim)', lineHeight: 1.5,
                padding: '6px', background: 'rgba(0,0,0,0.2)', borderRadius: '2px',
                border: '1px solid var(--border-subtle)',
              }}
            >
              Visualization derived from NASA FIRMS/VIIRS measurements. FRP and brightness temperature are satellite-derived thermal anomaly values, not optical imagery.
            </div>
          </div>
        </div>

        {/* ── CONTROLS ──────────────────────────────────────────── */}
        <div
          style={{
            display: 'flex', alignItems: 'center', justifyContent: 'space-between',
            padding: '8px 16px',
            background: 'rgba(0,0,0,0.35)',
            borderTop: '1px solid rgba(0,212,255,0.1)',
            gap: '12px',
          }}
        >
          {/* Palette selector */}
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
            <span style={{ fontSize: '9px', fontWeight: 700, color: 'var(--text-muted)', letterSpacing: '0.08em' }}>PALETTE:</span>
            {(['IRON', 'FLIR', 'INFERNO', 'RAINBOW'] as Palette[]).map(p => (
              <button
                key={p}
                className="btn btn-sm"
                onClick={() => setPalette(p)}
                style={{
                  background: palette === p ? 'rgba(249,115,22,0.2)' : 'rgba(255,255,255,0.04)',
                  border: `1px solid ${palette === p ? 'rgba(249,115,22,0.4)' : 'var(--border-steel)'}`,
                  color: palette === p ? '#fb923c' : 'var(--text-muted)',
                  fontWeight: palette === p ? 700 : 500,
                  fontSize: '9px',
                  padding: '3px 7px',
                }}
              >
                {p}
              </button>
            ))}
          </div>

          {/* Zoom controls */}
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
            <span style={{ fontSize: '9px', fontWeight: 700, color: 'var(--text-muted)', letterSpacing: '0.08em' }}>ZOOM:</span>
            {([1, 2, 4] as ZoomLevel[]).map(z => (
              <button
                key={z}
                className="btn btn-sm"
                onClick={() => setZoom(z)}
                style={{
                  background: zoom === z ? 'rgba(0,212,255,0.12)' : 'rgba(255,255,255,0.04)',
                  border: `1px solid ${zoom === z ? 'rgba(0,212,255,0.35)' : 'var(--border-steel)'}`,
                  color: zoom === z ? '#67e8f9' : 'var(--text-muted)',
                  fontWeight: zoom === z ? 700 : 500,
                  fontSize: '9px',
                  padding: '3px 7px',
                }}
              >
                {z}×
              </button>
            ))}
          </div>

          {/* Action buttons */}
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
            {captureMsg && (
              <span style={{ fontSize: '9px', color: '#34d399', animation: 'fadeIn 0.2s' }}>{captureMsg}</span>
            )}
            <button className="btn btn-sm btn-secondary" onClick={handleCapture} style={{ gap: '4px', fontSize: '10px' }}>
              <Camera size={11} /> Capture
            </button>
            <button className="btn btn-sm btn-secondary" onClick={handleExportEvidence} style={{ gap: '4px', fontSize: '10px' }}>
              <Download size={11} /> Export Evidence
            </button>
            <button className="btn btn-sm btn-thermal" onClick={onClose} style={{ gap: '4px', fontSize: '10px' }}>
              <RotateCcw size={11} /> Return to Command
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};

// Telemetry row helper
const TelemetryRow: React.FC<{ label: string; value: string; highlight?: boolean; dim?: boolean }> = ({ label, value, highlight, dim }) => (
  <div style={{ marginBottom: '7px' }}>
    <div style={{ fontSize: '7px', fontWeight: 700, letterSpacing: '0.1em', color: 'var(--text-muted)', textTransform: 'uppercase', lineHeight: 1, marginBottom: '2px' }}>
      {label}
    </div>
    <div style={{
      fontFamily: 'var(--font-mono)', fontSize: '10px', fontWeight: 600,
      color: dim ? 'var(--text-dim)' : highlight ? '#fbbf24' : 'var(--brand-cyan-light)',
      wordBreak: 'break-word',
    }}>
      {value}
    </div>
  </div>
);

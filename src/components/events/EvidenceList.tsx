import React from 'react';
import { DataSourceEvidence } from '../../types';
import { Satellite, MapPin, Globe, Eye, CloudOff } from 'lucide-react';

interface EvidenceListProps {
  evidence?: DataSourceEvidence | null;
}

export const EvidenceList: React.FC<EvidenceListProps> = ({ evidence }) => {
  if (!evidence) {
    return null;
  }

  const firms = evidence.firmsViirs;
  const osm = evidence.osmInfrastructure;
  const worldCover = evidence.worldCover;
  const sentinel2 = evidence.sentinel2;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
      <div style={{ fontSize: '12px', fontWeight: 600, color: 'var(--text-secondary)' }}>
        Multi-Source Provenance & Evidence
      </div>

      {/* 1. NASA FIRMS / VIIRS Detection Source */}
      {firms && (
        <div
          style={{
            padding: '12px',
            backgroundColor: '#f8fafc',
            border: '1px solid var(--border-medium)',
            borderRadius: '8px'
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '6px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
              <Satellite size={14} style={{ color: 'var(--brand-orange)' }} />
              <span style={{ fontSize: '12px', fontWeight: 700, color: 'var(--text-main)' }}>
                NASA FIRMS / VIIRS 375m
              </span>
            </div>
            <span
              style={{
                fontSize: '10px',
                backgroundColor: 'rgba(16, 185, 129, 0.15)',
                color: '#059669',
                border: '1px solid rgba(16, 185, 129, 0.3)',
                padding: '1px 6px',
                borderRadius: '4px',
                fontWeight: 700
              }}
            >
              PRIMARY FEED
            </span>
          </div>
          <div style={{ fontSize: '11px', color: 'var(--text-secondary)', display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '6px' }}>
            <div>Satellite: <strong style={{ color: 'var(--text-main)' }}>{firms.satellite || 'SNPP'}</strong></div>
            <div>Overpass: <strong style={{ color: 'var(--text-main)' }}>{firms.dayNight === 'N' ? 'Night (Desc)' : 'Day (Asc)'}</strong></div>
            <div>Radiative Power: <strong style={{ color: 'var(--brand-orange)' }}>{firms.frp ?? 0} MW</strong></div>
            <div>Brightness (I-4): <strong style={{ color: 'var(--text-main)' }}>{firms.brightnessTi4 ?? 0} K</strong></div>
          </div>
        </div>
      )}

      {/* 2. OpenStreetMap Spatial Infrastructure Context */}
      {osm && (
        <div
          style={{
            padding: '12px',
            backgroundColor: '#f8fafc',
            border: '1px solid var(--border-medium)',
            borderRadius: '8px'
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '6px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
              <MapPin size={14} style={{ color: 'var(--brand-primary)' }} />
              <span style={{ fontSize: '12px', fontWeight: 700, color: 'var(--text-main)' }}>
                OSM Industrial Infrastructure
              </span>
            </div>
            <span
              style={{
                fontSize: '10px',
                backgroundColor: osm.status === 'IDENTIFIED' ? 'rgba(37, 99, 235, 0.1)' : '#f1f5f9',
                color: osm.status === 'IDENTIFIED' ? 'var(--brand-primary)' : 'var(--text-muted)',
                border: '1px solid var(--border-medium)',
                padding: '1px 6px',
                borderRadius: '4px',
                fontWeight: 700
              }}
            >
              {osm.status === 'IDENTIFIED' ? 'FACILITY COINCIDENCE' : 'NO FACILITY'}
            </span>
          </div>
          {osm.status === 'IDENTIFIED' ? (
            <div style={{ fontSize: '11px', color: 'var(--text-secondary)' }}>
              <div>Facility: <strong style={{ color: 'var(--text-main)' }}>{osm.facilityName || 'Identified Plant'}</strong></div>
              <div style={{ marginTop: '2px' }}>Distance: <strong style={{ color: 'var(--brand-primary)' }}>{osm.distanceKm ?? 0} km</strong> · {osm.facilityType || 'Industrial'}</div>
            </div>
          ) : (
            <div style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
              Nearest facility {osm.distanceKm ? `${osm.distanceKm} km away` : '>30 km away'}. Non-industrial location context preserved.
            </div>
          )}
        </div>
      )}

      {/* 3. ESA WorldCover Context */}
      {worldCover && (
        <div
          style={{
            padding: '12px',
            backgroundColor: '#f8fafc',
            border: '1px solid var(--border-medium)',
            borderRadius: '8px'
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '6px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
              <Globe size={14} style={{ color: '#16a34a' }} />
              <span style={{ fontSize: '12px', fontWeight: 700, color: 'var(--text-main)' }}>
                ESA WorldCover 10m
              </span>
            </div>
            <span style={{ fontSize: '10px', color: '#16a34a', fontWeight: 700 }}>Code {worldCover.code ?? 10}</span>
          </div>
          <div style={{ fontSize: '11px', color: 'var(--text-secondary)' }}>
            Surface Class: <strong style={{ color: 'var(--text-main)' }}>{worldCover.landCoverClass || 'Land cover classified'}</strong>
          </div>
        </div>
      )}

      {/* 4. Sentinel-2 Optical / Multispectral Verification */}
      {sentinel2 && (
        <div
          style={{
            padding: '12px',
            backgroundColor: '#f8fafc',
            border: '1px solid var(--border-medium)',
            borderRadius: '8px'
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '6px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
              {sentinel2.status === 'CLOUD_OBSCURED' ? (
                <CloudOff size={14} style={{ color: '#d97706' }} />
              ) : (
                <Eye size={14} style={{ color: '#9333ea' }} />
              )}
              <span style={{ fontSize: '12px', fontWeight: 700, color: 'var(--text-main)' }}>
                Sentinel-2 Optical Context
              </span>
            </div>
            <span
              style={{
                fontSize: '10px',
                backgroundColor: sentinel2.status === 'AVAILABLE' ? 'rgba(147, 51, 234, 0.1)' : 'rgba(245, 158, 11, 0.12)',
                color: sentinel2.status === 'AVAILABLE' ? '#7e22ce' : '#b45309',
                border: `1px solid ${sentinel2.status === 'AVAILABLE' ? 'rgba(147, 51, 234, 0.25)' : 'rgba(245, 158, 11, 0.25)'}`,
                padding: '1px 6px',
                borderRadius: '4px',
                fontWeight: 700
              }}
            >
              {sentinel2.status === 'AVAILABLE' ? 'OPTICAL CONFIRMED' : 'CLOUD OBSCURED'}
            </span>
          </div>
          {sentinel2.status === 'AVAILABLE' ? (
            <div style={{ fontSize: '11px', color: 'var(--text-secondary)' }}>
              <div>Acquisition: <strong style={{ color: 'var(--text-main)' }}>{sentinel2.acquisitionDate ? new Date(sentinel2.acquisitionDate).toLocaleDateString() : 'Recent'}</strong> · NDVI: <strong style={{ color: '#7e22ce' }}>{sentinel2.ndvi ?? 'N/A'}</strong></div>
              {sentinel2.opticalChange && (
                <div style={{ marginTop: '3px', color: 'var(--text-secondary)' }}>{sentinel2.opticalChange}</div>
              )}
            </div>
          ) : (
            <div style={{ fontSize: '11px', color: '#b45309', backgroundColor: '#fffbeb', padding: '6px 8px', borderRadius: '4px', border: '1px solid #fde68a' }}>
              Satellite optical context unavailable due to cloud cover. Classification fallback relies on FIRMS thermal detection and spatial OSM facility proximity features.
            </div>
          )}
        </div>
      )}
    </div>
  );
};

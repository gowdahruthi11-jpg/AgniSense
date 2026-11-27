import React, { useState, useRef, useEffect } from 'react';
import { MapContainer as LeafletMap, TileLayer, Marker, Popup, useMap, Circle, useMapEvents } from 'react-leaflet';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import '../../styles/map.css';
import { useEvents } from '../../hooks/useEvents';
import { useFacilities } from '../../hooks/useFacilities';
import { useFilters } from '../../app/providers/FilterProvider';
import { ThermalEvent, Facility } from '../../types';
import { RiskBadge } from '../ui/RiskBadge';
import { ClassificationBadge } from '../ui/ClassificationBadge';
import { 
  Layers, 
  Map as MapIcon, 
  Satellite, 
  Columns, 
  Maximize2, 
  Crosshair, 
  Search, 
  Play, 
  Pause, 
  ChevronRight
} from 'lucide-react';
import { useNavigate } from 'react-router-dom';

// Public GIS Basemaps — No API Key Required
const TILE_OSM_MAP = 'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png';
const ATTR_OSM = '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors';

const TILE_ESRI_SATELLITE = 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}';
const ATTR_ESRI = 'Tiles &copy; Esri &mdash; Source: Esri, i-cubed, USDA, USGS, AEX, GeoEye, Getmapping, Aerogrid, IGN, IGP, UPR-EGP, and the GIS User Community';

const TILE_ESRI_ROADS = 'https://server.arcgisonline.com/ArcGIS/rest/services/Reference/World_Transportation/MapServer/tile/{z}/{y}/{x}';
const TILE_ESRI_BOUNDARIES = 'https://server.arcgisonline.com/ArcGIS/rest/services/Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}';

// Classification-specific marker colors (tactical palette)
const CLASSIFICATION_COLORS: Record<string, { fill: string; glow: string }> = {
  GAS_FLARE:            { fill: '#38bdf8', glow: 'rgba(56,189,248,0.5)' },
  INDUSTRIAL_FIRE:      { fill: '#ef4444', glow: 'rgba(239,68,68,0.6)' },
  MINING:               { fill: '#d97706', glow: 'rgba(217,119,6,0.5)' },
  WILDFIRE:             { fill: '#ec4899', glow: 'rgba(236,72,153,0.5)' },
  AGRICULTURAL_BURNING: { fill: '#22c55e', glow: 'rgba(34,197,94,0.4)' },
};

// Center map controller helper
const MapCenterController: React.FC<{ center: [number, number]; zoom?: number }> = ({ center, zoom }) => {
  const map = useMap();
  useEffect(() => {
    if (center) {
      map.setView(center, zoom || map.getZoom(), { animate: true });
    }
  }, [center, zoom, map]);
  return null;
};

// Map synchronizer for Split View
const MapSyncWatcher: React.FC<{ onSync: (center: [number, number], zoom: number) => void }> = ({ onSync }) => {
  const map = useMap();
  useMapEvents({
    moveend: () => {
      const c = map.getCenter();
      onSync([c.lat, c.lng], map.getZoom());
    }
  });
  return null;
};

// Create classification-specific tactical marker icon
const createThermalMarkerIcon = (event: ThermalEvent, isSelected: boolean) => {
  const isCritical = event.riskLevel === 'CRITICAL';
  const isHigh = event.riskLevel === 'HIGH';

  // Classification-specific color
  const classColors = CLASSIFICATION_COLORS[event.classification] || { fill: '#94a3b8', glow: 'rgba(148,163,184,0.4)' };
  const fill = classColors.fill;
  const glow = classColors.glow;

  // Size by risk
  const size = isCritical ? 22 : isHigh ? 18 : 14;
  const border = isSelected
    ? `2px solid #fff; box-shadow: 0 0 0 2px ${fill}, 0 0 16px ${glow};`
    : `1.5px solid rgba(255,255,255,0.6); box-shadow: 0 0 8px ${glow};`;

  const html = `
    <div class="agnisense-thermal-marker" style="width: ${size}px; height: ${size}px;">
      ${(isCritical || isHigh) ? `<div class="marker-pulse" style="background-color: ${fill};"></div>` : ''}
      <div class="marker-inner" style="background-color: ${fill}; border: ${border};"></div>
    </div>
  `;

  return L.divIcon({
    html,
    className: 'agnisense-marker-wrapper',
    iconSize: [size, size],
    iconAnchor: [size / 2, size / 2],
    popupAnchor: [0, -size / 2]
  });
};

// Create tactical facility diamond marker
const createFacilityMarkerIcon = (facility: Facility, isSelected: boolean) => {
  const isHighRisk = facility.currentRiskLevel === 'CRITICAL' || facility.currentRiskLevel === 'HIGH';
  const borderColor = isSelected ? '#f97316' : (isHighRisk ? '#ef4444' : '#0891b2');
  const glowColor = isSelected ? 'rgba(249,115,22,0.5)' : isHighRisk ? 'rgba(239,68,68,0.4)' : 'rgba(8,145,178,0.4)';
  const glow = `box-shadow: 0 0 ${isSelected ? '12px' : '6px'} ${glowColor};`;
  const html = `
    <div class="agnisense-facility-marker" style="width: 20px; height: 20px; ${glow}" title="${facility.name}">
      <div class="facility-diamond" style="border-color: ${borderColor};">
        <div class="facility-diamond-inner" style="background-color: ${borderColor};"></div>
      </div>
    </div>
  `;

  return L.divIcon({
    html,
    className: 'agnisense-facility-wrapper',
    iconSize: [20, 20],
    iconAnchor: [10, 10],
    popupAnchor: [0, -10]
  });
};

interface LayersRendererProps {
  tileUrl: string;
  attribution: string;
  events: ThermalEvent[];
  facilities: Facility[];
  selectedEventId: string | null;
  onSelectEvent: (event: ThermalEvent) => void;
  onSelectFacility: (id: string) => void;
  layers: {
    thermalEvents: boolean;
    facilities: boolean;
    riskZones: boolean;
    satelliteContext: boolean;
    roads: boolean;
    adminBoundaries: boolean;
  };
}

const MapLayersRenderer: React.FC<LayersRendererProps> = ({
  tileUrl,
  attribution,
  events,
  facilities,
  selectedEventId,
  onSelectEvent,
  onSelectFacility,
  layers
}) => {
  return (
    <>
      <TileLayer
        attribution={attribution}
        url={tileUrl}
        maxZoom={19}
      />

      {layers.roads && (
        <TileLayer
          url={TILE_ESRI_ROADS}
          maxZoom={19}
          opacity={0.8}
        />
      )}

      {layers.adminBoundaries && (
        <TileLayer
          url={TILE_ESRI_BOUNDARIES}
          maxZoom={19}
          opacity={0.8}
        />
      )}

      {/* Risk Zones (2.5 km operational buffer around high risk detections) */}
      {layers.riskZones && events.filter(e => e.riskLevel === 'CRITICAL' || e.riskLevel === 'HIGH').map((evt) => (
        <Circle
          key={`zone-${evt.id}`}
          center={[evt.latitude, evt.longitude]}
          radius={2500}
          pathOptions={{
            color: '#ef4444',
            fillColor: '#ef4444',
            fillOpacity: 0.12,
            weight: 1.5,
            dashArray: '4, 4'
          }}
        />
      ))}

      {/* Industrial Facilities Layer */}
      {layers.facilities && facilities.map((facility) => (
        <Marker
          key={facility.id}
          position={[facility.latitude, facility.longitude]}
          icon={createFacilityMarkerIcon(facility, false)}
        >
          <Popup>
            <div style={{ padding: '12px', minWidth: '220px' }}>
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '6px' }}>
                <span style={{ fontSize: '10.5px', fontWeight: 700, color: 'var(--brand-primary)' }}>FACILITY</span>
                <RiskBadge level={facility.currentRiskLevel} score={facility.currentRiskScore} size="sm" />
              </div>
              <div style={{ fontSize: '13.5px', fontWeight: 700, color: 'var(--text-main)', marginBottom: '4px' }}>
                {facility.name}
              </div>
              <div style={{ fontSize: '11px', color: 'var(--text-muted)', marginBottom: '8px' }}>
                {facility.district}, {facility.state}
              </div>
              <div style={{ fontSize: '11.5px', color: 'var(--text-secondary)', marginBottom: '10px' }}>
                Weekly Baseline: <strong>{facility.baselineDetectionsPerWeek}</strong> · Current: <strong style={{ color: facility.baselineDeviation > 2 ? '#ef4444' : 'inherit' }}>{facility.currentDetectionsPerWeek}</strong> ({facility.baselineDeviation}×)
              </div>
              <button
                onClick={() => onSelectFacility(facility.id)}
                className="btn btn-primary btn-sm"
                style={{ width: '100%', fontSize: '11px', padding: '5px 8px' }}
              >
                Inspect Facility History <ChevronRight size={12} />
              </button>
            </div>
          </Popup>
        </Marker>
      ))}

      {/* Thermal Hotspots Layer */}
      {layers.thermalEvents && events.map((evt) => {
        const isSelected = evt.id === selectedEventId;
        return (
          <Marker
            key={evt.id}
            position={[evt.latitude, evt.longitude]}
            icon={createThermalMarkerIcon(evt, isSelected)}
            eventHandlers={{
              click: () => onSelectEvent(evt)
            }}
          >
            <Popup>
              <div style={{ padding: '12px', minWidth: '240px' }}>
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '8px' }}>
                  <ClassificationBadge classification={evt.classification} confidence={evt.classificationConfidence} showConfidence />
                  <RiskBadge level={evt.riskLevel} score={evt.riskScore} size="sm" />
                </div>
                <div style={{ fontSize: '13.5px', fontWeight: 700, color: 'var(--text-main)', marginBottom: '4px' }}>
                  {evt.facilityName || `${evt.classification.replace(/_/g, ' ')} Hotspot`}
                </div>
                <div style={{ fontSize: '11px', color: 'var(--text-muted)', marginBottom: '8px' }}>
                  FRP: <strong style={{ color: 'var(--brand-orange)' }}>{evt.thermalIntensity} MW</strong> · Brightness: <strong>{evt.brightnessTemperature} K</strong>
                </div>
                {evt.isAnomaly && (
                  <div
                    style={{
                      padding: '4px 8px',
                      backgroundColor: 'var(--risk-critical-bg)',
                      border: '1px solid var(--risk-critical-border)',
                      borderRadius: '4px',
                      color: 'var(--risk-critical)',
                      fontSize: '11px',
                      fontWeight: 600,
                      marginBottom: '8px'
                    }}
                  >
                    ⚠ {evt.baselineDeviation}× Baseline Anomaly
                  </div>
                )}
                <button
                  onClick={() => onSelectEvent(evt)}
                  className="btn btn-primary btn-sm"
                  style={{ width: '100%', fontSize: '11px' }}
                >
                  Open Incident Intelligence <ChevronRight size={12} />
                </button>
              </div>
            </Popup>
          </Marker>
        );
      })}
    </>
  );
};

interface MapContainerProps {
  height?: string;
  focusEventId?: string | null;
  interactivePlayback?: boolean;
}

export const MapContainer: React.FC<MapContainerProps> = ({
  height = '100%',
  focusEventId,
  interactivePlayback = true
}) => {
  const { events, selectedEvent } = useEvents();
  const { facilities } = useFacilities();
  const { 
    selectedEventId, 
    setSelectedEventId, 
    setIsEventDrawerOpen, 
    mapLayerVisibility, 
    setMapLayerVisibility 
  } = useFilters();

  const containerRef = useRef<HTMLDivElement>(null);
  const navigate = useNavigate();

  // Basemap View Modes: 'map' | 'satellite' | 'split'
  // Default to satellite view for tactical command center experience
  const [viewMode, setViewMode] = useState<'map' | 'satellite' | 'split'>('satellite');

  // Controls State
  const [showLayerMenu, setShowLayerMenu] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [mapCenter, setMapCenter] = useState<[number, number]>([21.85, 72.35]);
  const [mapZoom, setMapZoom] = useState<number>(8);
  const [playbackTimeIndex, setPlaybackTimeIndex] = useState(10);
  const [isPlaying, setIsPlaying] = useState(false);

  // Extended Layers state
  const [extraLayers, setExtraLayers] = useState({
    roads: false,
    adminBoundaries: false,
    riskZones: true
  });

  useEffect(() => {
    if (focusEventId) {
      setSelectedEventId(focusEventId);
    }
  }, [focusEventId, setSelectedEventId]);

  const mergedLayers = {
    thermalEvents: mapLayerVisibility.thermalEvents,
    facilities: mapLayerVisibility.facilities,
    riskZones: extraLayers.riskZones,
    satelliteContext: mapLayerVisibility.satelliteContext,
    roads: extraLayers.roads,
    adminBoundaries: extraLayers.adminBoundaries
  };

  const handleMarkerClick = (event: ThermalEvent) => {
    setSelectedEventId(event.id);
    setIsEventDrawerOpen(true);
  };

  const handleFacilityClick = (facilityId: string) => {
    navigate(`/facilities/${facilityId}`);
  };

  const handleLocateDefault = () => {
    if (selectedEvent) {
      setMapCenter([selectedEvent.latitude, selectedEvent.longitude]);
      setMapZoom(11);
    } else if (events.length > 0) {
      setMapCenter([events[0].latitude, events[0].longitude]);
      setMapZoom(9);
    } else {
      setMapCenter([21.85, 72.35]);
      setMapZoom(8);
    }
  };

  const handleToggleFullscreen = () => {
    if (!containerRef.current) return;
    if (!document.fullscreenElement) {
      containerRef.current.requestFullscreen().catch(() => {});
    } else {
      document.exitFullscreen().catch(() => {});
    }
  };

  const handleSearchLocation = (e: React.FormEvent) => {
    e.preventDefault();
    if (!searchQuery.trim()) return;

    const coordMatch = searchQuery.match(/(-?\d+\.?\d*)\s*,\s*(-?\d+\.?\d*)/);
    if (coordMatch) {
      const lat = parseFloat(coordMatch[1]);
      const lon = parseFloat(coordMatch[2]);
      if (!isNaN(lat) && !isNaN(lon)) {
        setMapCenter([lat, lon]);
        setMapZoom(12);
        return;
      }
    }

    const matchedFac = facilities.find(f => f.name.toLowerCase().includes(searchQuery.toLowerCase()));
    if (matchedFac) {
      setMapCenter([matchedFac.latitude, matchedFac.longitude]);
      setMapZoom(12);
      return;
    }

    const matchedEvt = events.find(e => 
      e.id.toLowerCase().includes(searchQuery.toLowerCase()) || 
      (e.facilityName && e.facilityName.toLowerCase().includes(searchQuery.toLowerCase()))
    );
    if (matchedEvt) {
      setMapCenter([matchedEvt.latitude, matchedEvt.longitude]);
      setMapZoom(12);
      setSelectedEventId(matchedEvt.id);
    }
  };

  const handleMapSync = (center: [number, number], zoom: number) => {
    setMapCenter(center);
    setMapZoom(zoom);
  };

  return (
    <div
      ref={containerRef}
      style={{
        position: 'relative',
        width: '100%',
        height,
        borderRadius: '10px',
        overflow: 'hidden',
        border: '1px solid var(--border-medium)',
        backgroundColor: '#e2e8f0'
      }}
    >
      {viewMode === 'split' ? (
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', width: '100%', height: '100%', gap: '2px', backgroundColor: '#cbd5e1' }}>
          {/* Left: OpenStreetMap Standard */}
          <div style={{ position: 'relative', width: '100%', height: '100%' }}>
            <div
              style={{
                position: 'absolute',
                top: '8px',
                left: '8px',
                zIndex: 999,
                backgroundColor: 'rgba(255, 255, 255, 0.92)',
                padding: '3px 8px',
                borderRadius: '5px',
                fontSize: '11px',
                fontWeight: 700,
                color: '#0f172a',
                border: '1px solid #cbd5e1',
                boxShadow: 'var(--shadow-sm)'
              }}
            >
              🗺️ OpenStreetMap
            </div>
            <LeafletMap
              center={mapCenter}
              zoom={mapZoom}
              scrollWheelZoom={true}
              style={{ height: '100%', width: '100%' }}
              zoomControl={false}
            >
              <MapCenterController center={mapCenter} zoom={mapZoom} />
              <MapSyncWatcher onSync={handleMapSync} />
              <MapLayersRenderer
                tileUrl={TILE_OSM_MAP}
                attribution={ATTR_OSM}
                events={events}
                facilities={facilities}
                selectedEventId={selectedEventId}
                onSelectEvent={handleMarkerClick}
                onSelectFacility={handleFacilityClick}
                layers={mergedLayers}
              />
            </LeafletMap>
          </div>

          {/* Right: Esri World Imagery Satellite */}
          <div style={{ position: 'relative', width: '100%', height: '100%' }}>
            <div
              style={{
                position: 'absolute',
                top: '8px',
                left: '8px',
                zIndex: 999,
                backgroundColor: 'rgba(15, 23, 42, 0.85)',
                padding: '3px 8px',
                borderRadius: '5px',
                fontSize: '11px',
                fontWeight: 700,
                color: '#ffffff',
                border: '1px solid rgba(255, 255, 255, 0.2)',
                boxShadow: 'var(--shadow-sm)'
              }}
            >
              🛰️ Esri Satellite
            </div>
            <LeafletMap
              center={mapCenter}
              zoom={mapZoom}
              scrollWheelZoom={true}
              style={{ height: '100%', width: '100%' }}
              zoomControl={false}
            >
              <MapCenterController center={mapCenter} zoom={mapZoom} />
              <MapSyncWatcher onSync={handleMapSync} />
              <MapLayersRenderer
                tileUrl={TILE_ESRI_SATELLITE}
                attribution={ATTR_ESRI}
                events={events}
                facilities={facilities}
                selectedEventId={selectedEventId}
                onSelectEvent={handleMarkerClick}
                onSelectFacility={handleFacilityClick}
                layers={mergedLayers}
              />
            </LeafletMap>
          </div>
        </div>
      ) : (
        <LeafletMap
          center={mapCenter}
          zoom={mapZoom}
          scrollWheelZoom={true}
          style={{ height: '100%', width: '100%' }}
          zoomControl={false}
        >
          <MapCenterController center={mapCenter} zoom={mapZoom} />
          <MapSyncWatcher onSync={handleMapSync} />
          <MapLayersRenderer
            tileUrl={viewMode === 'map' ? TILE_OSM_MAP : TILE_ESRI_SATELLITE}
            attribution={viewMode === 'map' ? ATTR_OSM : ATTR_ESRI}
            events={events}
            facilities={facilities}
            selectedEventId={selectedEventId}
            onSelectEvent={handleMarkerClick}
            onSelectFacility={handleFacilityClick}
            layers={mergedLayers}
          />
        </LeafletMap>
      )}

      {/* Top-Left: View Mode Toggles — Tactical Style */}
      <div
        style={{
          position: 'absolute',
          top: '12px',
          left: '12px',
          zIndex: 1000,
          display: 'flex',
          backgroundColor: 'rgba(7, 16, 31, 0.88)',
          borderRadius: '3px',
          padding: '2px',
          boxShadow: '0 4px 16px rgba(0,0,0,0.5)',
          border: '1px solid rgba(0,212,255,0.15)',
          gap: '2px',
          backdropFilter: 'blur(6px)',
        }}
      >
        <button
          onClick={() => setViewMode('map')}
          className="btn btn-sm"
          style={{
            backgroundColor: viewMode === 'map' ? 'rgba(0,212,255,0.12)' : 'transparent',
            color: viewMode === 'map' ? '#67e8f9' : 'var(--text-muted)',
            border: `1px solid ${viewMode === 'map' ? 'rgba(0,212,255,0.3)' : 'transparent'}`,
            padding: '3px 8px',
            fontSize: '10px',
            fontWeight: 600,
            letterSpacing: '0.04em',
          }}
          title="OpenStreetMap Standard Vector Tiles"
        >
          <MapIcon size={11} />
          <span>MAP</span>
        </button>

        <button
          onClick={() => setViewMode('satellite')}
          className="btn btn-sm"
          style={{
            backgroundColor: viewMode === 'satellite' ? 'rgba(0,212,255,0.12)' : 'transparent',
            color: viewMode === 'satellite' ? '#67e8f9' : 'var(--text-muted)',
            border: `1px solid ${viewMode === 'satellite' ? 'rgba(0,212,255,0.3)' : 'transparent'}`,
            padding: '3px 8px',
            fontSize: '10px',
            fontWeight: 600,
            letterSpacing: '0.04em',
          }}
          title="Esri World Imagery Satellite Basemap"
        >
          <Satellite size={11} />
          <span>SATELLITE</span>
        </button>

        <button
          onClick={() => setViewMode('split')}
          className="btn btn-sm"
          style={{
            backgroundColor: viewMode === 'split' ? 'rgba(0,212,255,0.12)' : 'transparent',
            color: viewMode === 'split' ? '#67e8f9' : 'var(--text-muted)',
            border: `1px solid ${viewMode === 'split' ? 'rgba(0,212,255,0.3)' : 'transparent'}`,
            padding: '3px 8px',
            fontSize: '10px',
            fontWeight: 600,
            letterSpacing: '0.04em',
          }}
          title="Dual Synchronized View"
        >
          <Columns size={11} />
          <span>SPLIT</span>
        </button>
      </div>

      {/* Top-Right: Map Controls (Search, Locate, Layers, Fullscreen) — Tactical */}
      <div
        style={{
          position: 'absolute',
          top: '12px',
          right: '12px',
          zIndex: 1000,
          display: 'flex',
          alignItems: 'center',
          gap: '5px',
        }}
      >
        <form onSubmit={handleSearchLocation} style={{ position: 'relative' }}>
          <input
            type="text"
            placeholder="Search location, event ID..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="gis-input"
            style={{
              height: '28px',
              paddingLeft: '26px',
              fontSize: '10px',
              width: '170px',
              background: 'rgba(7,16,31,0.9)',
              border: '1px solid rgba(0,212,255,0.18)',
              color: 'var(--text-main)',
              backdropFilter: 'blur(6px)',
            }}
          />
          <Search size={11} color="#4a5a72" style={{ position: 'absolute', left: '8px', top: '50%', transform: 'translateY(-50%)' }} />
        </form>

        <button
          onClick={handleLocateDefault}
          className="btn btn-icon"
          style={{ width: '28px', height: '28px', background: 'rgba(7,16,31,0.88)', border: '1px solid rgba(0,212,255,0.18)', backdropFilter: 'blur(6px)' }}
          title="Recenter Map"
        >
          <Crosshair size={13} color="#67e8f9" />
        </button>

        <div style={{ position: 'relative' }}>
          <button
            onClick={() => setShowLayerMenu(!showLayerMenu)}
            className="btn btn-sm"
            style={{
              height: '28px',
              padding: '0 10px',
              fontSize: '10px',
              fontWeight: 600,
              background: showLayerMenu ? 'rgba(0,212,255,0.12)' : 'rgba(7,16,31,0.88)',
              border: `1px solid ${showLayerMenu ? 'rgba(0,212,255,0.3)' : 'rgba(0,212,255,0.18)'}`,
              color: showLayerMenu ? '#67e8f9' : 'var(--text-secondary)',
              backdropFilter: 'blur(6px)',
              display: 'flex',
              alignItems: 'center',
              gap: '5px',
              letterSpacing: '0.04em',
            }}
          >
            <Layers size={11} />
            <span>LAYERS</span>
          </button>

          {showLayerMenu && (
            <div
              style={{
                position: 'absolute',
                top: '34px',
                right: 0,
                backgroundColor: 'var(--bg-elevated)',
                border: '1px solid rgba(0,212,255,0.2)',
                borderRadius: '3px',
                boxShadow: '0 12px 32px rgba(0,0,0,0.7)',
                padding: '10px',
                width: '200px',
                zIndex: 1100,
                display: 'flex',
                flexDirection: 'column',
                gap: '6px',
                backdropFilter: 'blur(8px)',
              }}
            >
              <div style={{ fontSize: '8px', fontWeight: 700, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.1em', marginBottom: '2px' }}>
                GIS LAYERS
              </div>

              {[
                { label: `Thermal Hotspots (${events.length})`, checked: mapLayerVisibility.thermalEvents, onChange: (v: boolean) => setMapLayerVisibility(prev => ({ ...prev, thermalEvents: v })), accent: '#f97316' },
                { label: `Facilities (${facilities.length})`, checked: mapLayerVisibility.facilities, onChange: (v: boolean) => setMapLayerVisibility(prev => ({ ...prev, facilities: v })), accent: '#0891b2' },
                { label: 'Risk Zones (2.5km)', checked: extraLayers.riskZones, onChange: () => setExtraLayers(prev => ({ ...prev, riskZones: !prev.riskZones })), accent: '#ef4444' },
                { label: 'Roads', checked: extraLayers.roads, onChange: () => setExtraLayers(prev => ({ ...prev, roads: !prev.roads })), accent: '#94a3b8' },
                { label: 'Admin Boundaries', checked: extraLayers.adminBoundaries, onChange: () => setExtraLayers(prev => ({ ...prev, adminBoundaries: !prev.adminBoundaries })), accent: '#94a3b8' },
              ].map(layer => (
                <label key={layer.label} style={{ display: 'flex', alignItems: 'center', gap: '7px', fontSize: '11px', cursor: 'pointer', color: layer.checked ? 'var(--text-main)' : 'var(--text-muted)' }}>
                  <input
                    type="checkbox"
                    checked={layer.checked}
                    onChange={(e) => layer.onChange(e.target.checked)}
                    style={{ accentColor: layer.accent, width: '12px', height: '12px' }}
                  />
                  <span>{layer.label}</span>
                </label>
              ))}
            </div>
          )}
        </div>

        <button
          onClick={handleToggleFullscreen}
          className="btn btn-icon"
          style={{ width: '28px', height: '28px', background: 'rgba(7,16,31,0.88)', border: '1px solid rgba(0,212,255,0.18)', backdropFilter: 'blur(6px)' }}
          title="Toggle Fullscreen"
        >
          <Maximize2 size={12} color="#67e8f9" />
        </button>
      </div>

      {/* Floating Bottom-Left: Classification Map Legend */}
      <div
        style={{
          position: 'absolute',
          bottom: '12px',
          left: '12px',
          zIndex: 1000,
          backgroundColor: 'rgba(7, 16, 31, 0.88)',
          backdropFilter: 'blur(8px)',
          border: '1px solid rgba(0,212,255,0.12)',
          borderRadius: '3px',
          padding: '6px 10px',
          boxShadow: '0 4px 16px rgba(0,0,0,0.5)',
          display: 'flex',
          alignItems: 'center',
          gap: '10px',
          fontSize: '10px',
        }}
      >
        <span style={{ fontWeight: 700, color: 'var(--text-muted)', fontSize: '8px', textTransform: 'uppercase', letterSpacing: '0.08em' }}>
          CLASSIFICATION:
        </span>
        {[
          { label: 'Gas Flare', color: '#38bdf8' },
          { label: 'Ind. Fire', color: '#ef4444' },
          { label: 'Mining', color: '#d97706' },
          { label: 'Wildfire', color: '#ec4899' },
          { label: 'Agri', color: '#22c55e' },
        ].map(item => (
          <div key={item.label} style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
            <span style={{ width: '7px', height: '7px', borderRadius: '50%', backgroundColor: item.color, display: 'inline-block', boxShadow: `0 0 5px ${item.color}80` }} />
            <span style={{ color: 'var(--text-secondary)', fontWeight: 500, fontSize: '9px' }}>{item.label}</span>
          </div>
        ))}
        <div style={{ borderLeft: '1px solid rgba(0,212,255,0.1)', paddingLeft: '8px', display: 'flex', alignItems: 'center', gap: '4px' }}>
          <span style={{ width: '8px', height: '8px', border: '1.5px solid #0891b2', transform: 'rotate(45deg)', display: 'inline-block' }} />
          <span style={{ color: 'var(--text-secondary)', fontWeight: 500, fontSize: '9px' }}>Facility</span>
        </div>
      </div>

      {/* Floating Bottom-Right: Historical Playback Slider */}
      {interactivePlayback && (
        <div
          style={{
            position: 'absolute',
            bottom: '12px',
            right: '12px',
            zIndex: 1000,
            padding: '6px 12px',
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
            backgroundColor: 'rgba(7, 16, 31, 0.88)',
            backdropFilter: 'blur(6px)',
            border: '1px solid rgba(0,212,255,0.12)',
            borderRadius: '3px',
            boxShadow: '0 4px 16px rgba(0,0,0,0.5)',
            minWidth: '240px',
          }}
        >
          <button
            onClick={() => setIsPlaying(!isPlaying)}
            className="btn btn-icon"
            style={{ width: '24px', height: '24px', borderRadius: '50%', background: 'rgba(0,212,255,0.1)', border: '1px solid rgba(0,212,255,0.25)' }}
            title={isPlaying ? 'Pause Historical Playback' : 'Play Historical Playback'}
          >
            {isPlaying ? <Pause size={10} color="#67e8f9" /> : <Play size={10} fill="#67e8f9" color="#67e8f9" />}
          </button>
          <div style={{ flex: 1 }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '8px', color: 'var(--text-muted)', marginBottom: '3px', letterSpacing: '0.04em' }}>
              <span>HISTORICAL REPLAY</span>
              <strong style={{ color: '#67e8f9' }}>30-DAY WINDOW</strong>
            </div>
            <input
              type="range"
              min={0}
              max={10}
              value={playbackTimeIndex}
              onChange={(e) => setPlaybackTimeIndex(Number(e.target.value))}
              style={{
                width: '100%',
                accentColor: '#0891b2',
                height: '3px',
                cursor: 'pointer',
              }}
            />
          </div>
        </div>
      )}
    </div>
  );
};

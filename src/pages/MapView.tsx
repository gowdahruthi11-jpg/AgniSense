import React from 'react';
import { MapContainer } from '../components/map/MapContainer';
import { FilterBar } from '../components/filters/FilterBar';

export const MapView: React.FC = () => {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%', width: '100%', overflow: 'hidden' }}>
      <FilterBar />
      <div style={{ flex: 1, position: 'relative', width: '100%', height: '100%' }}>
        <MapContainer height="100%" interactivePlayback={true} />
      </div>
    </div>
  );
};

import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { FilterProvider } from './app/providers/FilterProvider';
import { DataModeProvider } from './app/providers/DataModeProvider';
import { AppShell } from './components/ui/AppShell';
import { Dashboard } from './pages/Dashboard';
import { MapView } from './pages/MapView';
import { EventList } from './pages/EventList';
import { FacilityList } from './pages/FacilityList';
import { FacilityDetail } from './pages/FacilityDetail';
import { Analytics } from './pages/Analytics';
import { SystemStatus } from './pages/SystemStatus';

export const App: React.FC = () => {
  return (
    <DataModeProvider>
      <FilterProvider>
        <BrowserRouter>
          <Routes>
            <Route path="/" element={<AppShell />}>
              <Route index element={<Dashboard />} />
              <Route path="map" element={<MapView />} />
              <Route path="events" element={<EventList />} />
              <Route path="facilities" element={<FacilityList />} />
              <Route path="facilities/:id" element={<FacilityDetail />} />
              <Route path="analytics" element={<Analytics />} />
              <Route path="system" element={<SystemStatus />} />
              <Route path="*" element={<Navigate to="/" replace />} />
            </Route>
          </Routes>
        </BrowserRouter>
      </FilterProvider>
    </DataModeProvider>
  );
};

export default App;

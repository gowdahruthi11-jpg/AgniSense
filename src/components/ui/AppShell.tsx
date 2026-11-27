import React from 'react';
import { Outlet } from 'react-router-dom';
import { Header } from './Header';
import { Sidebar } from './Sidebar';
import { EventDrawer } from '../events/EventDrawer';
import { HeroScenarioModal } from '../events/HeroScenarioModal';

export const AppShell: React.FC = () => {
  return (
    <div
      style={{
        display: 'flex',
        flexDirection: 'column',
        height: '100vh',
        width: '100vw',
        overflow: 'hidden',
        backgroundColor: 'var(--bg-app)'
      }}
    >
      <Header />
      <div style={{ display: 'flex', flex: 1, overflow: 'hidden', position: 'relative' }}>
        <Sidebar />
        <main style={{ flex: 1, display: 'flex', flexDirection: 'column', overflow: 'hidden', position: 'relative' }}>
          <Outlet />
        </main>
      </div>

      {/* Global Slide-In Event Drawer */}
      <EventDrawer />

      {/* Global Interactive Hero Scenario Demo Floating Overlay */}
      <HeroScenarioModal />
    </div>
  );
};

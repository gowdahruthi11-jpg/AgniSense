import React, { createContext, useContext, useState, ReactNode } from 'react';
import { EventFilterState, MapLayerVisibility } from '../../types';

interface FilterContextType {
  filters: EventFilterState;
  setFilters: React.Dispatch<React.SetStateAction<EventFilterState>>;
  resetFilters: () => void;
  selectedEventId: string | null;
  setSelectedEventId: (id: string | null) => void;
  selectedFacilityId: string | null;
  setSelectedFacilityId: (id: string | null) => void;
  isEventDrawerOpen: boolean;
  setIsEventDrawerOpen: (open: boolean) => void;
  mapLayerVisibility: MapLayerVisibility;
  setMapLayerVisibility: React.Dispatch<React.SetStateAction<MapLayerVisibility>>;
  heroDemoActive: boolean;
  setHeroDemoActive: (active: boolean) => void;
  heroDemoStep: number;
  setHeroDemoStep: (step: number) => void;
}

const DEFAULT_FILTERS: EventFilterState = {
  searchQuery: '',
  riskLevels: [],
  classifications: [],
  facilityId: 'ALL',
  anomalyOnly: false,
  timeRange: 'all',
  minRiskScore: 0
};

const DEFAULT_LAYERS: MapLayerVisibility = {
  thermalEvents: true,
  facilities: true,
  anomaliesOnly: false,
  heatDensity: false,
  satelliteContext: true
};

const FilterContext = createContext<FilterContextType | undefined>(undefined);

export const FilterProvider: React.FC<{ children: ReactNode }> = ({ children }) => {
  const [filters, setFilters] = useState<EventFilterState>(DEFAULT_FILTERS);
  const [selectedEventId, setSelectedEventId] = useState<string | null>('evt_hero_dahej_892');
  const [selectedFacilityId, setSelectedFacilityId] = useState<string | null>(null);
  const [isEventDrawerOpen, setIsEventDrawerOpen] = useState<boolean>(false);
  const [mapLayerVisibility, setMapLayerVisibility] = useState<MapLayerVisibility>(DEFAULT_LAYERS);
  const [heroDemoActive, setHeroDemoActive] = useState<boolean>(false);
  const [heroDemoStep, setHeroDemoStep] = useState<number>(4); // Default to current phase

  const resetFilters = () => {
    setFilters(DEFAULT_FILTERS);
  };

  return (
    <FilterContext.Provider
      value={{
        filters,
        setFilters,
        resetFilters,
        selectedEventId,
        setSelectedEventId,
        selectedFacilityId,
        setSelectedFacilityId,
        isEventDrawerOpen,
        setIsEventDrawerOpen,
        mapLayerVisibility,
        setMapLayerVisibility,
        heroDemoActive,
        setHeroDemoActive,
        heroDemoStep,
        setHeroDemoStep
      }}
    >
      {children}
    </FilterContext.Provider>
  );
};

export const useFilters = () => {
  const context = useContext(FilterContext);
  if (!context) {
    throw new Error('useFilters must be used within a FilterProvider');
  }
  return context;
};

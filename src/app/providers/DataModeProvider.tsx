import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import { apiClient, HealthResponse, MLHealthResponse } from '../../services/api';

export type DataMode = 'DEMO' | 'LIVE';

export interface DataModeContextValue {
  dataMode: DataMode;
  backendHealth: HealthResponse | null;
  mlHealth: MLHealthResponse | null;
  isBackendOnline: boolean;
  isMLOnline: boolean;
  loading: boolean;
  forceDemoMode: boolean;
  setForceDemoMode: (val: boolean) => void;
  refresh: () => Promise<void>;
}

const DataModeContext = createContext<DataModeContextValue | undefined>(undefined);

export const DataModeProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [backendHealth, setBackendHealth] = useState<HealthResponse | null>(null);
  const [mlHealth, setMLHealth] = useState<MLHealthResponse | null>(null);
  const [isBackendOnline, setIsBackendOnline] = useState<boolean>(false);
  const [isMLOnline, setIsMLOnline] = useState<boolean>(false);
  const [loading, setLoading] = useState<boolean>(true);
  const [forceDemoMode, setForceDemoMode] = useState<boolean>(false);

  const checkConnectivity = useCallback(async () => {
    let backendOk = false;
    let mlOk = false;

    try {
      const bh = await apiClient.getHealth();
      if (bh && bh.status === 'ok') {
        setBackendHealth(bh);
        backendOk = true;
      } else {
        setBackendHealth(bh);
      }
    } catch {
      setBackendHealth(null);
      backendOk = false;
    }

    try {
      const mh = await apiClient.getMLHealth();
      if (mh && (mh.status === 'healthy' || mh.binary_model === 'loaded')) {
        setMLHealth(mh);
        mlOk = true;
      } else {
        setMLHealth(mh);
      }
    } catch {
      setMLHealth(null);
      mlOk = false;
    }

    setIsBackendOnline(backendOk);
    setIsMLOnline(mlOk);
    setLoading(false);
  }, []);

  useEffect(() => {
    checkConnectivity();
    // Silent periodic re-check every 60 seconds
    const interval = setInterval(checkConnectivity, 60000);
    return () => clearInterval(interval);
  }, [checkConnectivity]);

  const dataMode: DataMode = !forceDemoMode && isBackendOnline ? 'LIVE' : 'DEMO';

  return (
    <DataModeContext.Provider
      value={{
        dataMode,
        backendHealth,
        mlHealth,
        isBackendOnline,
        isMLOnline,
        loading,
        forceDemoMode,
        setForceDemoMode,
        refresh: checkConnectivity,
      }}
    >
      {children}
    </DataModeContext.Provider>
  );
};

export const useDataMode = (): DataModeContextValue => {
  const context = useContext(DataModeContext);
  if (!context) {
    throw new Error('useDataMode must be used within a DataModeProvider');
  }
  return context;
};

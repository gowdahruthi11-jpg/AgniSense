import { useState, useEffect, useMemo, useCallback } from 'react';
import { FACILITIES } from '../data/facilities';
import { Facility } from '../types';
import { useDataMode } from '../app/providers/DataModeProvider';
import { liveEventProvider } from '../services/api';

export const useFacilities = (searchQuery: string = '') => {
  const { dataMode } = useDataMode();
  const [rawFacilities, setRawFacilities] = useState<Facility[]>(FACILITIES);
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  const fetchFacilities = useCallback(async () => {
    if (dataMode === 'DEMO') {
      setRawFacilities(FACILITIES);
      setLoading(false);
      setError(null);
      return;
    }

    setLoading(true);
    setError(null);

    try {
      const items = await liveEventProvider.getFacilities();
      if (items && items.length > 0) {
        setRawFacilities(items);
      } else {
        setRawFacilities(FACILITIES);
      }
    } catch (err: any) {
      setRawFacilities(FACILITIES);
      setError(err?.message || 'Failed to fetch facilities');
    } finally {
      setLoading(false);
    }
  }, [dataMode]);

  useEffect(() => {
    fetchFacilities();
  }, [fetchFacilities]);

  const filteredFacilities = useMemo(() => {
    if (!searchQuery.trim()) return rawFacilities;
    const q = searchQuery.toLowerCase();
    return rawFacilities.filter((f: Facility) => 
      f.name.toLowerCase().includes(q) ||
      f.district.toLowerCase().includes(q) ||
      f.facilityType.toLowerCase().includes(q) ||
      f.primaryClassification.toLowerCase().includes(q)
    );
  }, [rawFacilities, searchQuery]);

  const getFacilityById = (id: string): Facility | undefined => {
    return rawFacilities.find((f) => f.id === id);
  };

  return {
    facilities: filteredFacilities,
    allFacilities: rawFacilities,
    getFacilityById,
    totalCount: rawFacilities.length,
    loading,
    error,
    refreshFacilities: fetchFacilities,
  };
};

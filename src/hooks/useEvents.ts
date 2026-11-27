import { useState, useEffect, useMemo, useCallback } from 'react';
import { THERMAL_EVENTS } from '../data/events';
import { ThermalEvent } from '../types';
import { useFilters } from '../app/providers/FilterProvider';
import { useDataMode } from '../app/providers/DataModeProvider';
import { liveEventProvider } from '../services/api';

export const useEvents = () => {
  const { filters, selectedEventId } = useFilters();
  const { dataMode } = useDataMode();

  const [rawEvents, setRawEvents] = useState<ThermalEvent[]>(THERMAL_EVENTS);
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  const fetchEvents = useCallback(async () => {
    if (dataMode === 'DEMO') {
      setRawEvents(THERMAL_EVENTS);
      setLoading(false);
      setError(null);
      return;
    }

    setLoading(true);
    setError(null);

    try {
      const items = await liveEventProvider.getEvents();
      // If live returns events (or fallback demo), update state
      if (items && items.length > 0) {
        setRawEvents(items);
      } else {
        setRawEvents(THERMAL_EVENTS);
      }
    } catch (err: any) {
      // Fallback to local demo on network failure
      setRawEvents(THERMAL_EVENTS);
      setError(err?.message || 'Failed to fetch live events');
    } finally {
      setLoading(false);
    }
  }, [dataMode]);

  useEffect(() => {
    fetchEvents();
  }, [fetchEvents]);

  const filteredEvents = useMemo(() => {
    return rawEvents.filter((evt: ThermalEvent) => {
      // Risk level filter
      if (filters.riskLevels.length > 0 && !filters.riskLevels.includes(evt.riskLevel)) {
        return false;
      }

      // Classification filter
      if (filters.classifications.length > 0 && !filters.classifications.includes(evt.classification)) {
        return false;
      }

      // Facility ID filter
      if (filters.facilityId !== 'ALL' && evt.facilityId !== filters.facilityId) {
        return false;
      }

      // Anomaly only filter
      if (filters.anomalyOnly && !evt.isAnomaly) {
        return false;
      }

      // Min risk score
      if (evt.riskScore < filters.minRiskScore) {
        return false;
      }

      // Search query filter
      if (filters.searchQuery.trim()) {
        const query = filters.searchQuery.toLowerCase();
        const matchesFacility = evt.facilityName?.toLowerCase().includes(query) || false;
        const matchesId = evt.id.toLowerCase().includes(query) || evt.sourceEventId.toLowerCase().includes(query);
        const matchesClass = evt.classification.toLowerCase().includes(query);
        const matchesLandCover = evt.landCover.toLowerCase().includes(query);
        if (!matchesFacility && !matchesId && !matchesClass && !matchesLandCover) {
          return false;
        }
      }

      return true;
    });
  }, [rawEvents, filters]);

  const selectedEvent = useMemo(() => {
    if (!selectedEventId) return rawEvents[0] || null;
    return rawEvents.find((e) => e.id === selectedEventId) || rawEvents[0] || null;
  }, [selectedEventId, rawEvents]);

  return {
    events: filteredEvents,
    allEvents: rawEvents,
    selectedEvent,
    totalCount: rawEvents.length,
    filteredCount: filteredEvents.length,
    loading,
    error,
    refreshEvents: fetchEvents,
  };
};

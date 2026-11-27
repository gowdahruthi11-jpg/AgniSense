import React, { useState, useEffect, useRef } from 'react';
import { Search, X, Factory, Flame } from 'lucide-react';
import { useFilters } from '../../app/providers/FilterProvider';
import { useEvents } from '../../hooks/useEvents';
import { useFacilities } from '../../hooks/useFacilities';
import { useDebounce } from '../../hooks/useDebounce';
import { RiskBadge } from './RiskBadge';
import { useNavigate } from 'react-router-dom';

export const SearchBar: React.FC = () => {
  const { filters, setFilters, setSelectedEventId, setIsEventDrawerOpen } = useFilters();
  const [localQuery, setLocalQuery] = useState(filters.searchQuery);
  const [showDropdown, setShowDropdown] = useState(false);
  const debouncedQuery = useDebounce(localQuery, 250);
  const { events } = useEvents();
  const { facilities } = useFacilities(debouncedQuery);
  const containerRef = useRef<HTMLDivElement>(null);
  const navigate = useNavigate();

  useEffect(() => {
    setFilters(prev => ({ ...prev, searchQuery: debouncedQuery }));
  }, [debouncedQuery, setFilters]);

  // Handle clicking outside to close search dropdown
  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setShowDropdown(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const clearSearch = () => {
    setLocalQuery('');
    setFilters(prev => ({ ...prev, searchQuery: '' }));
    setShowDropdown(false);
  };

  const handleSelectEvent = (eventId: string) => {
    setSelectedEventId(eventId);
    setIsEventDrawerOpen(true);
    setShowDropdown(false);
    navigate('/map');
  };

  const handleSelectFacility = (facilityId: string) => {
    setShowDropdown(false);
    navigate(`/facilities/${facilityId}`);
  };

  return (
    <div ref={containerRef} style={{ position: 'relative', width: '380px', maxWidth: '100%' }}>
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          gap: '8px',
          backgroundColor: 'var(--bg-input)',
          border: '1px solid var(--border-medium)',
          borderRadius: '8px',
          padding: '6px 12px',
          transition: 'all var(--trans-fast)'
        }}
      >
        <Search size={15} style={{ color: 'var(--text-muted)', flexShrink: 0 }} />
        <input
          type="text"
          value={localQuery}
          onChange={(e) => {
            setLocalQuery(e.target.value);
            setShowDropdown(true);
          }}
          onFocus={() => setShowDropdown(true)}
          placeholder="Search facility, event ID, classification..."
          style={{
            background: 'transparent',
            border: 'none',
            outline: 'none',
            color: 'var(--text-main)',
            fontSize: '13px',
            width: '100%'
          }}
        />
        {localQuery && (
          <button
            onClick={clearSearch}
            style={{
              background: 'transparent',
              border: 'none',
              cursor: 'pointer',
              color: 'var(--text-muted)',
              display: 'flex',
              padding: 0
            }}
          >
            <X size={14} />
          </button>
        )}
      </div>

      {/* Instant Search Results Dropdown */}
      {showDropdown && localQuery.trim().length > 1 && (
        <div
          style={{
            position: 'absolute',
            top: 'calc(100% + 6px)',
            left: 0,
            right: 0,
            backgroundColor: 'var(--bg-elevated)',
            border: '1px solid var(--border-medium)',
            borderRadius: '10px',
            boxShadow: 'var(--shadow-lg)',
            zIndex: 10000,
            maxHeight: '340px',
            overflowY: 'auto',
            padding: '8px'
          }}
        >
          {/* Facilities Results */}
          {facilities.length > 0 && (
            <div style={{ marginBottom: '10px' }}>
              <div
                style={{
                  fontSize: '11px',
                  fontWeight: 600,
                  textTransform: 'uppercase',
                  letterSpacing: '0.05em',
                  color: 'var(--text-muted)',
                  padding: '4px 8px'
                }}
              >
                Facilities ({facilities.length})
              </div>
              {facilities.slice(0, 3).map((f) => (
                <div
                  key={f.id}
                  onClick={() => handleSelectFacility(f.id)}
                  style={{
                    padding: '8px 10px',
                    borderRadius: '6px',
                    cursor: 'pointer',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    transition: 'background var(--trans-fast)'
                  }}
                  onMouseEnter={(e) => (e.currentTarget.style.backgroundColor = 'rgba(255, 255, 255, 0.06)')}
                  onMouseLeave={(e) => (e.currentTarget.style.backgroundColor = 'transparent')}
                >
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px', minWidth: 0 }}>
                    <Factory size={14} style={{ color: '#38bdf8', flexShrink: 0 }} />
                    <div style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                      <div style={{ fontSize: '13px', fontWeight: 500, color: 'var(--text-main)' }}>
                        {f.name}
                      </div>
                      <div style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
                        {f.district}, {f.state}
                      </div>
                    </div>
                  </div>
                  <RiskBadge level={f.currentRiskLevel} score={f.currentRiskScore} size="sm" />
                </div>
              ))}
            </div>
          )}

          {/* Thermal Events Results */}
          <div>
            <div
              style={{
                fontSize: '11px',
                fontWeight: 600,
                textTransform: 'uppercase',
                letterSpacing: '0.05em',
                color: 'var(--text-muted)',
                padding: '4px 8px'
              }}
            >
              Thermal Events ({events.length})
            </div>
            {events.length === 0 ? (
              <div style={{ padding: '8px', fontSize: '12px', color: 'var(--text-muted)', textAlign: 'center' }}>
                No matching events found
              </div>
            ) : (
              events.slice(0, 4).map((evt) => (
                <div
                  key={evt.id}
                  onClick={() => handleSelectEvent(evt.id)}
                  style={{
                    padding: '8px 10px',
                    borderRadius: '6px',
                    cursor: 'pointer',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    transition: 'background var(--trans-fast)'
                  }}
                  onMouseEnter={(e) => (e.currentTarget.style.backgroundColor = 'rgba(255, 255, 255, 0.06)')}
                  onMouseLeave={(e) => (e.currentTarget.style.backgroundColor = 'transparent')}
                >
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px', minWidth: 0 }}>
                    <Flame size={14} style={{ color: 'var(--brand-orange)', flexShrink: 0 }} />
                    <div style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                      <div style={{ fontSize: '12px', fontWeight: 500, color: 'var(--text-main)' }}>
                        {evt.facilityName || `${evt.classification} Hotspot`}
                      </div>
                      <div style={{ fontSize: '10px', color: 'var(--text-muted)' }}>
                        {evt.sourceEventId} · {evt.thermalIntensity} MW
                      </div>
                    </div>
                  </div>
                  <RiskBadge level={evt.riskLevel} score={evt.riskScore} size="sm" />
                </div>
              ))
            )}
          </div>
        </div>
      )}
    </div>
  );
};

import React from 'react';
import { useFilters } from '../../app/providers/FilterProvider';
import { HERO_DEMO_STEPS } from '../../data/heroScenario';
import { RiskBadge } from '../ui/RiskBadge';
import { Sparkles, ChevronLeft, ChevronRight, X, ArrowRight } from 'lucide-react';

export const HeroScenarioModal: React.FC = () => {
  const { heroDemoActive, setHeroDemoActive, heroDemoStep, setHeroDemoStep, setSelectedEventId, setIsEventDrawerOpen } = useFilters();

  if (!heroDemoActive) return null;

  const currentStep = HERO_DEMO_STEPS[heroDemoStep - 1] || HERO_DEMO_STEPS[3];

  const handleNext = () => {
    if (heroDemoStep < 4) {
      setHeroDemoStep(heroDemoStep + 1);
    }
  };

  const handlePrev = () => {
    if (heroDemoStep > 1) {
      setHeroDemoStep(heroDemoStep - 1);
    }
  };

  const handleInspectCurrentEvent = () => {
    setSelectedEventId('evt_hero_dahej_892');
    setIsEventDrawerOpen(true);
  };

  return (
    <div
      style={{
        position: 'fixed',
        bottom: '24px',
        left: '240px',
        right: '24px',
        maxWidth: '820px',
        margin: '0 auto',
        backgroundColor: 'rgba(15, 23, 42, 0.95)',
        backdropFilter: 'blur(16px)',
        WebkitBackdropFilter: 'blur(16px)',
        border: '1px solid rgba(239, 68, 68, 0.4)',
        boxShadow: '0 12px 38px rgba(0, 0, 0, 0.75), 0 0 24px rgba(239, 68, 68, 0.25)',
        borderRadius: '14px',
        padding: '20px 24px',
        zIndex: 9990,
        animation: 'fadeIn 0.3s cubic-bezier(0.16, 1, 0.3, 1) forwards'
      }}
    >
      {/* Header bar */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '14px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <div
            style={{
              padding: '4px 8px',
              backgroundColor: 'rgba(239, 68, 68, 0.2)',
              border: '1px solid rgba(239, 68, 68, 0.5)',
              borderRadius: '6px',
              color: '#f87171',
              fontSize: '11px',
              fontWeight: 700,
              display: 'flex',
              alignItems: 'center',
              gap: '5px'
            }}
          >
            <Sparkles size={12} />
            <span>INTERACTIVE SCENARIO · DEMO SIMULATION</span>
          </div>
          <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
            Step {currentStep.stepNumber} of 4 (Deterministic Scenario: Narmada Petrochemical Complex)
          </span>
        </div>

        <button
          onClick={() => setHeroDemoActive(false)}
          className="btn btn-secondary btn-icon"
          style={{ width: '28px', height: '28px' }}
        >
          <X size={14} />
        </button>
      </div>

      {/* Main Content Area */}
      <div style={{ display: 'grid', gridTemplateColumns: '1.4fr 1fr', gap: '20px', alignItems: 'center' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '4px' }}>
            <h3 style={{ fontSize: '17px', fontWeight: 800, color: '#fff' }}>
              {currentStep.title}
            </h3>
            <RiskBadge level={currentStep.riskLevel} score={currentStep.riskScore} size="sm" />
          </div>
          <div style={{ fontSize: '12px', color: 'var(--text-highlight)', marginBottom: '8px', fontWeight: 500 }}>
            {currentStep.timeframe} · {currentStep.subtitle}
          </div>
          <p style={{ fontSize: '13px', color: 'var(--text-secondary)', lineHeight: 1.45, marginBottom: '10px' }}>
            {currentStep.operationalNarrative}
          </p>
          <div style={{ fontSize: '12px', color: '#cbd5e1', backgroundColor: 'rgba(255, 255, 255, 0.04)', padding: '8px 12px', borderRadius: '6px', borderLeft: '3px solid var(--brand-primary)' }}>
            <strong style={{ color: '#fff' }}>SHAP Explainability: </strong>{currentStep.shapHighlight}
          </div>
        </div>

        {/* Telemetry & Action Box */}
        <div
          style={{
            backgroundColor: 'rgba(10, 15, 28, 0.7)',
            border: '1px solid var(--border-medium)',
            borderRadius: '10px',
            padding: '14px'
          }}
        >
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px', marginBottom: '12px' }}>
            <div>
              <div style={{ fontSize: '10px', color: 'var(--text-muted)' }}>Detections / Wk</div>
              <div style={{ fontSize: '16px', fontWeight: 700, color: '#fff' }}>
                {currentStep.detectionsCount}
              </div>
            </div>
            <div>
              <div style={{ fontSize: '10px', color: 'var(--text-muted)' }}>Baseline Deviation</div>
              <div style={{ fontSize: '16px', fontWeight: 700, color: currentStep.stepNumber > 2 ? '#ef4444' : '#fff' }}>
                {currentStep.baselineDeviation}
              </div>
            </div>
            <div>
              <div style={{ fontSize: '10px', color: 'var(--text-muted)' }}>Avg Thermal Radiance</div>
              <div style={{ fontSize: '14px', fontWeight: 600, color: 'var(--brand-orange)' }}>
                {currentStep.avgFRP}
              </div>
            </div>
            <div>
              <div style={{ fontSize: '10px', color: 'var(--text-muted)' }}>Status</div>
              <div style={{ fontSize: '11px', fontWeight: 700, color: currentStep.stepNumber === 4 ? '#ef4444' : '#38bdf8' }}>
                {currentStep.status}
              </div>
            </div>
          </div>

          <button
            onClick={handleInspectCurrentEvent}
            className="btn btn-primary btn-sm"
            style={{ width: '100%', padding: '7px 10px', fontSize: '12px', fontWeight: 600 }}
          >
            <span>Inspect Satellite & SHAP Evidence</span>
            <ArrowRight size={14} />
          </button>
        </div>
      </div>

      {/* Step Navigation Dots & Arrows */}
      <div
        style={{
          marginTop: '16px',
          paddingTop: '12px',
          borderTop: '1px solid var(--border-subtle)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between'
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          {[1, 2, 3, 4].map((step) => (
            <button
              key={step}
              onClick={() => setHeroDemoStep(step)}
              style={{
                width: step === heroDemoStep ? '28px' : '10px',
                height: '10px',
                borderRadius: '5px',
                backgroundColor: step === heroDemoStep ? 'var(--brand-primary)' : 'rgba(255, 255, 255, 0.2)',
                border: 'none',
                cursor: 'pointer',
                transition: 'all var(--trans-fast)'
              }}
              title={`Jump to Phase ${step}`}
            />
          ))}
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <button
            onClick={handlePrev}
            disabled={heroDemoStep === 1}
            className="btn btn-secondary btn-sm"
          >
            <ChevronLeft size={14} />
            <span>Previous Phase</span>
          </button>
          <button
            onClick={handleNext}
            disabled={heroDemoStep === 4}
            className="btn btn-primary btn-sm"
          >
            <span>Next Phase</span>
            <ChevronRight size={14} />
          </button>
        </div>
      </div>
    </div>
  );
};

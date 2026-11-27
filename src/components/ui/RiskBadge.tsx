import React from 'react';
import { RiskLevel } from '../../types';
import { AlertTriangle, AlertCircle, ShieldAlert, CheckCircle2 } from 'lucide-react';

interface RiskBadgeProps {
  level: RiskLevel;
  score?: number;
  showScore?: boolean;
  className?: string;
  size?: 'sm' | 'md' | 'lg';
}

export const RiskBadge: React.FC<RiskBadgeProps> = ({
  level,
  score,
  showScore = true,
  className = '',
  size = 'md'
}) => {
  const getBadgeConfig = () => {
    switch (level) {
      case 'CRITICAL':
        return {
          bg: 'var(--risk-critical-bg)',
          color: 'var(--risk-critical)',
          border: 'var(--risk-critical-border)',
          icon: <AlertTriangle size={size === 'sm' ? 12 : 14} className="animate-bounce" />,
          label: 'CRITICAL'
        };
      case 'HIGH':
        return {
          bg: 'var(--risk-high-bg)',
          color: 'var(--risk-high)',
          border: 'var(--risk-high-border)',
          icon: <ShieldAlert size={size === 'sm' ? 12 : 14} />,
          label: 'HIGH'
        };
      case 'MODERATE':
        return {
          bg: 'var(--risk-mod-bg)',
          color: 'var(--risk-mod)',
          border: 'var(--risk-mod-border)',
          icon: <AlertCircle size={size === 'sm' ? 12 : 14} />,
          label: 'MODERATE'
        };
      case 'LOW':
      default:
        return {
          bg: 'var(--risk-low-bg)',
          color: 'var(--risk-low)',
          border: 'var(--risk-low-border)',
          icon: <CheckCircle2 size={size === 'sm' ? 12 : 14} />,
          label: 'LOW'
        };
    }
  };

  const config = getBadgeConfig();

  const fontSizes = {
    sm: '10px',
    md: '11px',
    lg: '13px'
  };

  const paddings = {
    sm: '2px 6px',
    md: '3px 8px',
    lg: '5px 12px'
  };

  return (
    <span
      className={`badge ${level === 'CRITICAL' ? 'pulse-critical' : ''} ${className}`}
      style={{
        backgroundColor: config.bg,
        color: config.color,
        border: `1px solid ${config.border}`,
        fontSize: fontSizes[size],
        padding: paddings[size],
        borderRadius: '2px',
        display: 'inline-flex',
        alignItems: 'center',
        gap: '4px',
        fontWeight: 700,
        letterSpacing: '0.06em',
        textTransform: 'uppercase',
        fontFamily: 'var(--font-sans)',
      }}
    >
      {config.icon}
      <span>{config.label}</span>
      {showScore && score !== undefined && (
        <span style={{ opacity: 0.75, fontWeight: 600, marginLeft: '2px', fontFamily: 'var(--font-mono)' }}>
          {score}
        </span>
      )}
    </span>
  );
};

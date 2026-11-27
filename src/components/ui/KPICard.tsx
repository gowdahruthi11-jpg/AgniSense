import React from 'react';
import { LucideIcon } from 'lucide-react';

interface KPICardProps {
  title: string;
  value: string | number | null | undefined;
  subtitle?: string;
  icon: LucideIcon;
  trend?: string;
  trendPositive?: boolean;
  accentColor: string;
  active?: boolean;
  onClick?: () => void;
  badgeText?: string;
}

export const KPICard: React.FC<KPICardProps> = ({
  title,
  value,
  subtitle,
  icon: Icon,
  trend,
  trendPositive,
  accentColor,
  active = false,
  onClick,
  badgeText
}) => {
  const displayValue = (value !== null && value !== undefined && value !== '') 
    ? value 
    : 'No data available';

  const isNoData = displayValue === 'No data available';

  return (
    <div
      onClick={onClick}
      className="gis-card"
      style={{
        padding: '14px 16px',
        cursor: onClick ? 'pointer' : 'default',
        position: 'relative',
        display: 'flex',
        flexDirection: 'column',
        justifyContent: 'space-between',
        minHeight: '105px',
        borderColor: active ? accentColor : 'var(--border-medium)',
        backgroundColor: active ? '#f8fafc' : 'var(--bg-card)'
      }}
    >
      <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
          <span style={{ fontSize: '12px', fontWeight: 600, color: 'var(--text-secondary)' }}>
            {title}
          </span>
          {badgeText && (
            <span
              style={{
                fontSize: '9.5px',
                fontWeight: 700,
                padding: '1px 5px',
                borderRadius: '4px',
                backgroundColor: `${accentColor}15`,
                color: accentColor,
                border: `1px solid ${accentColor}30`,
                letterSpacing: '0.02em'
              }}
            >
              {badgeText}
            </span>
          )}
        </div>
        <div
          style={{
            width: '32px',
            height: '32px',
            borderRadius: '8px',
            backgroundColor: `${accentColor}12`,
            border: `1px solid ${accentColor}25`,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            color: accentColor,
            flexShrink: 0
          }}
        >
          <Icon size={16} />
        </div>
      </div>

      <div style={{ marginTop: '8px', display: 'flex', alignItems: 'baseline', gap: '8px' }}>
        <span
          style={{
            fontSize: isNoData ? '13px' : '24px',
            fontWeight: isNoData ? 600 : 800,
            color: isNoData ? 'var(--text-muted)' : 'var(--text-main)',
            fontFamily: isNoData ? 'var(--font-sans)' : 'var(--font-mono)',
            letterSpacing: '-0.02em',
            lineHeight: 1.1
          }}
        >
          {displayValue}
        </span>
      </div>

      <div
        style={{
          marginTop: '6px',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          fontSize: '11px',
          color: 'var(--text-muted)'
        }}
      >
        <span>{subtitle}</span>
        {trend && (
          <span
            style={{
              fontWeight: 600,
              color: trendPositive ? 'var(--risk-critical)' : 'var(--risk-low)',
              fontSize: '10.5px'
            }}
          >
            {trend}
          </span>
        )}
      </div>
    </div>
  );
};

import React from 'react';
import { RiskLevel } from '../../types';

interface RiskScoreGaugeProps {
  score: number;
  level: RiskLevel;
  size?: number;
}

export const RiskScoreGauge: React.FC<RiskScoreGaugeProps> = ({
  score,
  level,
  size = 130
}) => {
  const strokeWidth = 10;
  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  // Arc of 270 degrees
  const arcLength = circumference * 0.75;
  const offset = arcLength - (score / 100) * arcLength;

  const color = {
    CRITICAL: '#ef4444',
    HIGH: '#f97316',
    MODERATE: '#f59e0b',
    LOW: '#10b981'
  }[level];

  return (
    <div
      style={{
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        position: 'relative',
        width: size,
        height: size
      }}
    >
      <svg
        width={size}
        height={size}
        style={{ transform: 'rotate(135deg)', overflow: 'visible' }}
      >
        {/* Background track */}
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          stroke="#e2e8f0"
          strokeWidth={strokeWidth}
          fill="none"
          strokeDasharray={`${arcLength} ${circumference}`}
          strokeLinecap="round"
        />

        {/* Dynamic risk score arc */}
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          stroke={color}
          strokeWidth={strokeWidth}
          fill="none"
          strokeDasharray={`${arcLength} ${circumference}`}
          strokeDashoffset={offset}
          strokeLinecap="round"
          style={{
            transition: 'stroke-dashoffset 0.8s ease, stroke 0.4s ease',
            filter: `drop-shadow(0 0 4px ${color}44)`
          }}
        />
      </svg>

      {/* Center score & level text */}
      <div
        style={{
          position: 'absolute',
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          justifyContent: 'center',
          textAlign: 'center'
        }}
      >
        <span
          style={{
            fontSize: size < 110 ? '24px' : '30px',
            fontWeight: 800,
            color: '#0f172a',
            lineHeight: 1,
            letterSpacing: '-0.03em',
            fontFamily: 'var(--font-mono)'
          }}
        >
          {score}
        </span>
        <span
          style={{
            fontSize: size < 110 ? '9px' : '10px',
            fontWeight: 700,
            textTransform: 'uppercase',
            letterSpacing: '0.08em',
            color,
            marginTop: '3px'
          }}
        >
          {level} RISK
        </span>
        <span style={{ fontSize: size < 110 ? '8.5px' : '9px', color: '#64748b', fontWeight: 500 }}>0–100 Scale</span>
      </div>
    </div>
  );
};

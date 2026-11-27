import React from 'react';
import { Classification } from '../../types';
import { Flame, Factory, Pickaxe, Wheat, Trees } from 'lucide-react';

interface ClassificationBadgeProps {
  classification: Classification;
  confidence?: number;
  showConfidence?: boolean;
  className?: string;
}

export const ClassificationBadge: React.FC<ClassificationBadgeProps> = ({
  classification,
  confidence,
  showConfidence = false,
  className = ''
}) => {
  const getConfig = () => {
    switch (classification) {
      case 'GAS_FLARE':
        return {
          bg: 'rgba(59, 130, 246, 0.14)',
          color: '#60a5fa',
          border: 'rgba(59, 130, 246, 0.35)',
          icon: <Flame size={13} />,
          label: 'Gas Flare'
        };
      case 'INDUSTRIAL_FIRE':
        return {
          bg: 'rgba(239, 68, 68, 0.16)',
          color: '#f87171',
          border: 'rgba(239, 68, 68, 0.35)',
          icon: <Factory size={13} />,
          label: 'Industrial Fire'
        };
      case 'MINING':
        return {
          bg: 'rgba(234, 179, 8, 0.14)',
          color: '#facc15',
          border: 'rgba(234, 179, 8, 0.35)',
          icon: <Pickaxe size={13} />,
          label: 'Mining / Kiln'
        };
      case 'AGRICULTURAL_BURNING':
        return {
          bg: 'rgba(34, 197, 94, 0.14)',
          color: '#4ade80',
          border: 'rgba(34, 197, 94, 0.35)',
          icon: <Wheat size={13} />,
          label: 'Agricultural Burn'
        };
      case 'WILDFIRE':
        return {
          bg: 'rgba(236, 72, 153, 0.16)',
          color: '#f472b6',
          border: 'rgba(236, 72, 153, 0.35)',
          icon: <Trees size={13} />,
          label: 'Wildfire'
        };
      default:
        return {
          bg: 'rgba(148, 163, 184, 0.14)',
          color: '#94a3b8',
          border: 'rgba(148, 163, 184, 0.35)',
          icon: <Flame size={13} />,
          label: classification
        };
    }
  };

  const config = getConfig();

  return (
    <span
      className={`badge ${className}`}
      style={{
        backgroundColor: config.bg,
        color: config.color,
        border: `1px solid ${config.border}`,
        padding: '3px 8px',
        borderRadius: '6px',
        display: 'inline-flex',
        alignItems: 'center',
        gap: '6px',
        fontSize: '11px',
        fontWeight: 600,
        letterSpacing: '0.02em'
      }}
    >
      {config.icon}
      <span>{config.label}</span>
      {showConfidence && confidence !== undefined && (
        <span style={{ opacity: 0.85, fontSize: '10px', marginLeft: '2px' }}>
          ({Math.round(confidence * 100)}%)
        </span>
      )}
    </span>
  );
};

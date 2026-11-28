import React from 'react';
import type { Severity } from '../../types';

const severityConfig: Record<Severity, { label: string; className: string }> = {
  critical: { label: 'Critical', className: 'bg-[#EF4444]/10 text-[#EF4444] border-[#EF4444]/25' },
  high: { label: 'High', className: 'bg-[#F97316]/10 text-[#F97316] border-[#F97316]/25' },
  medium: { label: 'Medium', className: 'bg-[#EAB308]/10 text-[#EAB308] border-[#EAB308]/25' },
  low: { label: 'Low', className: 'bg-[#22C55E]/10 text-[#22C55E] border-[#22C55E]/25' },
  informational: { label: 'Info', className: 'bg-[#71717A]/10 text-[#A1A1AA] border-[#71717A]/25' },
};

interface SeverityBadgeProps {
  severity: Severity;
  className?: string;
}

const SeverityBadge: React.FC<SeverityBadgeProps> = ({ severity, className = '' }) => {
  const normSev = (severity ? severity.toLowerCase() : 'informational') as Severity;
  const config = severityConfig[normSev] || severityConfig.informational;
  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded text-[11px] font-medium tracking-wide uppercase border ${config.className} ${className}`}>
      {config.label}
    </span>
  );
};

export default SeverityBadge;

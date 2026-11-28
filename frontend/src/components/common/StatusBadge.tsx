import React from 'react';
import type { ScanStatus } from '../../types';

const statusConfig: Record<ScanStatus, { label: string; className: string }> = {
  pending: { label: 'Pending', className: 'bg-[#71717A]/10 text-[#A1A1AA] border-[#71717A]/25' },
  initializing: { label: 'Initializing', className: 'bg-[#3B82F6]/10 text-[#3B82F6] border-[#3B82F6]/25 animate-pulse' },
  discovering: { label: 'Discovering', className: 'bg-[#3B82F6]/10 text-[#3B82F6] border-[#3B82F6]/25 animate-pulse' },
  generating_tests: { label: 'Generating Tests', className: 'bg-[#6366F1]/10 text-[#818CF8] border-[#6366F1]/25 animate-pulse' },
  testing: { label: 'Testing', className: 'bg-[#3B82F6]/10 text-[#3B82F6] border-[#3B82F6]/25 animate-pulse' },
  analyzing: { label: 'Analyzing', className: 'bg-[#A855F7]/10 text-[#C084FC] border-[#A855F7]/25 animate-pulse' },
  generating_report: { label: 'Generating Report', className: 'bg-[#6366F1]/10 text-[#818CF8] border-[#6366F1]/25 animate-pulse' },
  completed: { label: 'Completed', className: 'bg-[#22C55E]/10 text-[#22C55E] border-[#22C55E]/25' },
  failed: { label: 'Failed', className: 'bg-[#EF4444]/10 text-[#EF4444] border-[#EF4444]/25' },
  cancelled: { label: 'Cancelled', className: 'bg-[#EAB308]/10 text-[#EAB308] border-[#EAB308]/25' },
};

interface StatusBadgeProps {
  status: ScanStatus | string;
  className?: string;
}

const StatusBadge: React.FC<StatusBadgeProps> = ({ status, className = '' }) => {
  const normStatus = (status ? status.toLowerCase() : 'pending') as ScanStatus;
  const config = statusConfig[normStatus] || statusConfig.pending;
  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded text-[11px] font-medium tracking-wide border ${config.className} ${className}`}>
      {config.label}
    </span>
  );
};

export default StatusBadge;

import React from 'react';

const methodColors: Record<string, string> = {
  GET: 'bg-[#22C55E]/10 text-[#22C55E] border-[#22C55E]/25',
  POST: 'bg-[#3B82F6]/10 text-[#3B82F6] border-[#3B82F6]/25',
  PUT: 'bg-[#EAB308]/10 text-[#EAB308] border-[#EAB308]/25',
  PATCH: 'bg-[#A855F7]/10 text-[#C084FC] border-[#A855F7]/25',
  DELETE: 'bg-[#EF4444]/10 text-[#EF4444] border-[#EF4444]/25',
  OPTIONS: 'bg-[#222225] text-[#A1A1AA] border-[#303033]',
  HEAD: 'bg-[#222225] text-[#A1A1AA] border-[#303033]',
};

interface MethodBadgeProps {
  method: string;
  className?: string;
}

const MethodBadge: React.FC<MethodBadgeProps> = ({ method, className = '' }) => {
  const upper = method.toUpperCase();
  const colorCls = methodColors[upper] || methodColors.GET;
  return (
    <span className={`inline-flex items-center px-1.5 py-0.5 rounded text-[11px] font-mono font-semibold tracking-wider border ${colorCls} ${className}`}>
      {upper}
    </span>
  );
};

export default MethodBadge;

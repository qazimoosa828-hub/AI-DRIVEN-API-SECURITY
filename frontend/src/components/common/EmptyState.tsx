import React from 'react';
import type { LucideIcon } from 'lucide-react';
import { Inbox } from 'lucide-react';

interface EmptyStateProps {
  icon?: LucideIcon;
  title: string;
  description?: string;
  action?: React.ReactNode;
}

const EmptyState: React.FC<EmptyStateProps> = ({ icon: Icon = Inbox, title, description, action }) => {
  return (
    <div className="flex flex-col items-center justify-center py-16 px-4 text-center bg-[#1C1C1E] border border-[#303033] rounded-xl">
      <div className="p-3 bg-[#222225] border border-[#303033] rounded-xl mb-4 text-[#A1A1AA]">
        <Icon className="h-8 w-8" />
      </div>
      <h3 className="text-base font-semibold text-[#F5F5F5] mb-1.5">{title}</h3>
      {description && <p className="text-xs sm:text-sm text-[#A1A1AA] max-w-md mb-6">{description}</p>}
      {action && <div>{action}</div>}
    </div>
  );
};

export default EmptyState;

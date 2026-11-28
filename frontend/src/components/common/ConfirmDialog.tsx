import React from 'react';
import { X, AlertTriangle } from 'lucide-react';

interface ConfirmDialogProps {
  open: boolean;
  title: string;
  message: string;
  confirmLabel?: string;
  cancelLabel?: string;
  variant?: 'danger' | 'warning' | 'info';
  loading?: boolean;
  onConfirm: () => void;
  onCancel: () => void;
}

const ConfirmDialog: React.FC<ConfirmDialogProps> = ({
  open,
  title,
  message,
  confirmLabel = 'Confirm',
  cancelLabel = 'Cancel',
  variant = 'danger',
  loading = false,
  onConfirm,
  onCancel,
}) => {
  if (!open) return null;

  const btnClass = variant === 'danger'
    ? 'bg-[#EF4444] hover:bg-red-600 text-white'
    : variant === 'warning'
      ? 'bg-[#EAB308] hover:bg-yellow-600 text-black font-semibold'
      : 'bg-[#3B82F6] hover:bg-blue-600 text-white';

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 backdrop-blur-sm p-4">
      <div className="bg-[#1C1C1E] border border-[#303033] rounded-xl shadow-2xl max-w-md w-full p-6 animate-in fade-in zoom-in-95 duration-150">
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center gap-3">
            <div className={`p-2 rounded-lg border ${
              variant === 'danger' ? 'bg-red-500/10 border-red-500/20 text-[#EF4444]' :
              variant === 'warning' ? 'bg-yellow-500/10 border-yellow-500/20 text-[#EAB308]' :
              'bg-blue-500/10 border-blue-500/20 text-[#3B82F6]'
            }`}>
              <AlertTriangle className="h-5 w-5" />
            </div>
            <h3 className="text-base font-semibold text-[#F5F5F5]">{title}</h3>
          </div>
          <button onClick={onCancel} className="text-[#A1A1AA] hover:text-[#F5F5F5] transition-colors p-1">
            <X className="h-4 w-4" />
          </button>
        </div>
        <p className="text-xs sm:text-sm text-[#A1A1AA] mb-6 leading-relaxed">{message}</p>
        <div className="flex justify-end gap-3">
          <button
            onClick={onCancel}
            disabled={loading}
            className="px-4 py-2 rounded-lg bg-[#222225] border border-[#303033] text-xs font-medium text-[#F5F5F5] hover:bg-[#28282c] transition-colors disabled:opacity-50"
          >
            {cancelLabel}
          </button>
          <button
            onClick={onConfirm}
            disabled={loading}
            className={`px-4 py-2 rounded-lg text-xs font-medium transition-colors disabled:opacity-50 flex items-center gap-2 ${btnClass}`}
          >
            {loading && <div className="animate-spin rounded-full h-3.5 w-3.5 border-2 border-current border-t-transparent" />}
            {confirmLabel}
          </button>
        </div>
      </div>
    </div>
  );
};

export default ConfirmDialog;

import { useState, useEffect } from 'react';
import { reportsAPI } from '../services/api';
import type { Report } from '../types';
import { FileText, Download, Trash2, Calendar, Loader2 } from 'lucide-react';
import toast from 'react-hot-toast';

export default function ReportsPage() {
  const [reports, setReports] = useState<Report[]>([]);
  const [loading, setLoading] = useState(true);
  const [downloadingId, setDownloadingId] = useState<string | null>(null);

  const loadReports = async () => {
    try {
      const data = await reportsAPI.list();
      setReports(data);
    } catch {
      toast.error('Failed to load reports');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadReports();
  }, []);

  const handleDownload = async (report: Report) => {
    setDownloadingId(report.id);
    try {
      const blob = await reportsAPI.download(report.id);
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `API_Security_Report_${report.id.slice(0, 8)}.pdf`;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);
      toast.success('Download started');
    } catch {
      toast.error('Failed to download PDF report');
    } finally {
      setDownloadingId(null);
    }
  };

  const handleDelete = async (id: string) => {
    if (!window.confirm('Delete this report?')) return;
    try {
      await import('../services/api').then(m => m.default.delete(`/api/reports/${id}`));
      setReports(reports.filter(r => r.id !== id));
      toast.success('Report deleted');
    } catch {
      toast.error('Failed to delete report');
    }
  };

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center py-24 space-y-3">
        <Loader2 className="h-7 w-7 animate-spin text-[#3B82F6]" />
        <span className="text-xs text-[#A1A1AA] font-mono tracking-wider uppercase">Loading Executive Reports...</span>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Top Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-[#303033] pb-5">
        <div>
          <div className="flex items-center gap-2.5">
            <h1 className="text-xl font-semibold text-[#F5F5F5] tracking-tight">Security Assessment Reports</h1>
            <span className="px-2 py-0.5 text-[10px] font-mono font-medium rounded bg-[#222225] text-[#A1A1AA] border border-[#303033]">
              {reports.length} ARCHIVED
            </span>
          </div>
          <p className="text-xs text-[#A1A1AA] mt-1">Downloadable executive PDF reports generated from assessment findings</p>
        </div>
      </div>

      {reports.length === 0 ? (
        <div className="flex flex-col items-center justify-center py-20 bg-[#1C1C1E] border border-[#303033] rounded-lg text-center p-8">
          <div className="p-3 bg-[#222225] rounded-lg border border-[#303033] mb-4">
            <FileText className="h-10 w-10 text-[#A1A1AA]" />
          </div>
          <h3 className="text-base font-semibold text-[#F5F5F5] mb-1.5">No Reports Generated Yet</h3>
          <p className="text-xs text-[#A1A1AA] max-w-sm">
            Navigate to any completed security scan and select "Generate PDF Report" to compile an executive briefing document.
          </p>
        </div>
      ) : (
        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
          {reports.map((r) => (
            <div key={r.id} className="bg-[#1C1C1E] border border-[#303033] hover:border-[#3B82F6]/60 rounded-lg p-4 flex flex-col justify-between transition-colors">
              <div>
                <div className="flex items-center gap-2 text-[#3B82F6] mb-2.5">
                  <FileText className="h-4 w-4" />
                  <span className="text-[10px] font-mono uppercase tracking-wider text-[#A1A1AA]">Executive PDF Report</span>
                </div>
                <h3 className="text-sm font-semibold text-[#F5F5F5] mb-1 truncate">
                  API Security Assessment Audit
                </h3>
                <p className="text-[11px] text-[#A1A1AA] mb-3 font-mono">ID: {r.id.slice(0, 16)}...</p>
                <div className="flex items-center gap-1.5 text-[11px] text-[#A1A1AA] mb-3 font-mono">
                  <Calendar className="h-3 w-3 text-[#71717A]" />
                  <span>{new Date(r.generated_at).toLocaleString()}</span>
                </div>
              </div>

              <div className="border-t border-[#303033] pt-3 flex items-center justify-between">
                <button
                  onClick={() => handleDownload(r)}
                  disabled={downloadingId === r.id}
                  className="flex items-center gap-1.5 px-3 py-1.5 bg-[#3B82F6] hover:bg-blue-600 disabled:opacity-50 text-white rounded-md text-xs font-medium transition-colors"
                >
                  {downloadingId === r.id ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Download className="h-3.5 w-3.5" />}
                  <span>Download PDF</span>
                </button>
                <button
                  onClick={() => handleDelete(r.id)}
                  className="text-[#71717A] hover:text-[#EF4444] p-1.5 transition-colors"
                  title="Delete report"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

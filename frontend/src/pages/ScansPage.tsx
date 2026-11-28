import { useState, useEffect } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { scansAPI } from '../services/api';
import type { Scan } from '../types';
import StatusBadge from '../components/common/StatusBadge';
import { Activity, ScanLine, Trash2, Bug, ArrowRight, Loader2, RefreshCw } from 'lucide-react';
import toast from 'react-hot-toast';

export default function ScansPage() {
  const navigate = useNavigate();
  const [scans, setScans] = useState<Scan[]>([]);
  const [loading, setLoading] = useState(true);

  const loadScans = async () => {
    try {
      const data = await scansAPI.list();
      setScans(data);
    } catch {
      toast.error('Failed to load scans');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadScans();
  }, []);

  const handleDelete = async (e: React.MouseEvent, id: string) => {
    e.stopPropagation();
    if (!window.confirm('Delete this scan record?')) return;
    try {
      await scansAPI.delete(id);
      toast.success('Scan deleted');
      setScans(scans.filter(s => s.id !== id));
    } catch {
      toast.error('Failed to delete scan');
    }
  };

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center py-24 space-y-3">
        <Loader2 className="h-7 w-7 animate-spin text-[#3B82F6]" />
        <span className="text-xs text-[#A1A1AA] font-mono tracking-wider uppercase">Loading Assessment Ledger...</span>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Top Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-[#303033] pb-5">
        <div>
          <div className="flex items-center gap-2.5">
            <h1 className="text-xl font-semibold text-[#F5F5F5] tracking-tight">Security Assessments</h1>
            <span className="px-2 py-0.5 text-[10px] font-mono font-medium rounded bg-[#222225] text-[#A1A1AA] border border-[#303033]">
              {scans.length} RUNS
            </span>
          </div>
          <p className="text-xs text-[#A1A1AA] mt-1">Review active and completed API vulnerability scans</p>
        </div>
        <div className="flex items-center gap-2.5 self-start sm:self-auto">
          <button
            onClick={loadScans}
            title="Refresh Scan Ledger"
            className="p-1.5 text-[#A1A1AA] hover:text-[#F5F5F5] bg-[#1C1C1E] hover:bg-[#222225] border border-[#303033] rounded-md transition-colors"
          >
            <RefreshCw className="h-4 w-4" />
          </button>
          <Link
            to="/scans/new"
            className="flex items-center gap-2 px-3.5 py-1.5 bg-[#3B82F6] hover:bg-blue-600 text-white rounded-md text-xs font-medium transition-colors shadow-sm"
          >
            <ScanLine className="h-3.5 w-3.5" />
            <span>New Assessment</span>
          </Link>
        </div>
      </div>

      {scans.length === 0 ? (
        <div className="flex flex-col items-center justify-center py-20 bg-[#1C1C1E] border border-[#303033] rounded-lg text-center p-8">
          <div className="p-3 bg-[#222225] rounded-lg border border-[#303033] mb-4">
            <Activity className="h-10 w-10 text-[#A1A1AA]" />
          </div>
          <h3 className="text-base font-semibold text-[#F5F5F5] mb-1.5">No Security Scans Run Yet</h3>
          <p className="text-xs text-[#A1A1AA] max-w-sm mb-5">
            Launch your first automated assessment against an API project target.
          </p>
          <Link
            to="/scans/new"
            className="px-4 py-2 bg-[#3B82F6] hover:bg-blue-600 text-white rounded-md text-xs font-medium transition-colors"
          >
            Start First Scan
          </Link>
        </div>
      ) : (
        <div className="bg-[#1C1C1E] border border-[#303033] rounded-lg overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-[#222225] text-[#A1A1AA] uppercase tracking-wider text-[11px] border-b border-[#303033]">
                <tr>
                  <th className="py-2.5 px-3.5">Assessment Identification</th>
                  <th className="py-2.5 px-3.5">Status</th>
                  <th className="py-2.5 px-3.5 text-center">Endpoints</th>
                  <th className="py-2.5 px-3.5 text-center">Tests Executed</th>
                  <th className="py-2.5 px-3.5 text-center">Findings</th>
                  <th className="py-2.5 px-3.5">Execution Timestamp</th>
                  <th className="py-2.5 px-3.5 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#303033]/60">
                {scans.map((s) => (
                  <tr
                    key={s.id}
                    onClick={() => navigate(`/scans/${s.id}`)}
                    className="hover:bg-[#222225]/40 cursor-pointer transition-colors"
                  >
                    <td className="py-2.5 px-3.5 font-medium text-[#F5F5F5] max-w-xs truncate">
                      {s.name}
                    </td>
                    <td className="py-2.5 px-3.5"><StatusBadge status={s.status} /></td>
                    <td className="py-2.5 px-3.5 text-center text-[#A1A1AA] font-mono">{s.total_endpoints}</td>
                    <td className="py-2.5 px-3.5 text-center text-[#A1A1AA] font-mono">{s.completed_tests} / {s.total_tests}</td>
                    <td className="py-2.5 px-3.5 text-center">
                      {s.findings_count > 0 ? (
                        <span className="inline-flex items-center gap-1 text-[#EF4444] font-mono font-semibold">
                          <Bug className="h-3 w-3" /> {s.findings_count}
                        </span>
                      ) : (
                        <span className="text-[#71717A] font-mono">0</span>
                      )}
                    </td>
                    <td className="py-2.5 px-3.5 text-[#A1A1AA] font-mono text-[11px]">
                      {s.started_at ? new Date(s.started_at).toLocaleString() : 'Pending'}
                    </td>
                    <td className="py-2.5 px-3.5 text-right" onClick={(e) => e.stopPropagation()}>
                      <div className="flex items-center justify-end gap-1.5">
                        <Link to={`/scans/${s.id}`} className="text-[#3B82F6] hover:text-blue-400 p-1">
                          <ArrowRight className="h-3.5 w-3.5" />
                        </Link>
                        <button
                          onClick={(e) => handleDelete(e, s.id)}
                          className="text-[#71717A] hover:text-[#EF4444] p-1 transition-colors"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}

import { useState, useEffect, useRef } from 'react';
import { useParams, useNavigate, Link } from 'react-router-dom';
import { scansAPI, vulnerabilitiesAPI, reportsAPI } from '../services/api';
import type { Scan, Vulnerability } from '../types';
import StatusBadge from '../components/common/StatusBadge';
import SeverityBadge from '../components/common/SeverityBadge';
import {
  ArrowLeft, Bug, CheckCircle, AlertTriangle, FileText, XCircle, Loader2, ExternalLink
} from 'lucide-react';
import toast from 'react-hot-toast';

export default function ScanDetailPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();

  const [scan, setScan] = useState<Scan | null>(null);
  const [vulnerabilities, setVulnerabilities] = useState<Vulnerability[]>([]);
  const [loading, setLoading] = useState(true);
  const [cancelling, setCancelling] = useState(false);
  const [generatingReport, setGeneratingReport] = useState(false);
  const [currentActivity, setCurrentActivity] = useState('Initializing scan...');

  const pollIntervalRef = useRef<any>(null);

  const loadData = async () => {
    if (!id) return;
    try {
      const [scanData, vulnsData] = await Promise.all([
        scansAPI.get(id),
        vulnerabilitiesAPI.list({ scan_id: id }),
      ]);
      setScan(scanData);
      setVulnerabilities(vulnsData);
    } catch {
      toast.error('Failed to load scan');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();

    // Start polling progress if scan is running
    pollIntervalRef.current = setInterval(async () => {
      if (!id) return;
      try {
        const prog = await scansAPI.progress(id);
        setCurrentActivity(prog.current_activity || 'Executing security tests...');

        if (prog.status === 'completed' || prog.status === 'failed' || prog.status === 'cancelled') {
          clearInterval(pollIntervalRef.current);
          loadData();
        } else {
          setScan(prev => prev ? {
            ...prev,
            status: prog.status,
            completed_tests: prog.completed_tests,
            total_tests: prog.total_tests,
            findings_count: prog.findings_count,
          } : null);

          // Real-time findings update
          vulnerabilitiesAPI.list({ scan_id: id }).then(setVulnerabilities).catch(() => {});
        }
      } catch {
        // Ignore polling errors
      }
    }, 2000);

    return () => {
      if (pollIntervalRef.current) clearInterval(pollIntervalRef.current);
    };
  }, [id]);

  const handleCancel = async () => {
    if (!id || !window.confirm('Cancel this active scan?')) return;
    setCancelling(true);
    try {
      const updated = await scansAPI.cancel(id);
      setScan(updated);
      toast.success('Scan cancelled');
    } catch {
      toast.error('Failed to cancel scan');
    } finally {
      setCancelling(false);
    }
  };

  const handleGenerateReport = async () => {
    if (!id) return;
    setGeneratingReport(true);
    try {
      await reportsAPI.generate(id);
      toast.success('PDF report generated successfully!');
      navigate('/reports');
    } catch {
      toast.error('Failed to generate report');
    } finally {
      setGeneratingReport(false);
    }
  };

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center py-24 space-y-3">
        <Loader2 className="h-7 w-7 animate-spin text-[#3B82F6]" />
        <span className="text-xs text-[#A1A1AA] font-mono tracking-wider uppercase">Loading Assessment Telemetry...</span>
      </div>
    );
  }

  if (!scan) {
    return <div className="text-[#A1A1AA] text-center py-10 text-xs">Scan not found.</div>;
  }

  const isRunning = !['completed', 'failed', 'cancelled'].includes(scan.status);
  const progressPercent = scan.total_tests > 0 ? Math.round((scan.completed_tests / scan.total_tests) * 100) : 0;

  return (
    <div className="space-y-5">
      {/* Top Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-[#303033] pb-5">
        <div className="flex items-center gap-3">
          <button
            onClick={() => navigate('/scans')}
            className="p-1.5 text-[#A1A1AA] hover:text-[#F5F5F5] bg-[#1C1C1E] hover:bg-[#222225] border border-[#303033] rounded-md transition-colors"
            title="Back to Scans"
          >
            <ArrowLeft className="h-4 w-4" />
          </button>
          <div>
            <div className="flex items-center gap-2.5">
              <h1 className="text-xl font-semibold text-[#F5F5F5] tracking-tight">{scan.name}</h1>
              <StatusBadge status={scan.status} />
            </div>
            <p className="text-[11px] text-[#A1A1AA] mt-1 font-mono">
              Assessment ID: <span className="text-[#F5F5F5]">{scan.id}</span>
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2 self-start sm:self-auto">
          {isRunning && (
            <button
              onClick={handleCancel}
              disabled={cancelling}
              className="flex items-center gap-1.5 px-3 py-1.5 bg-[#EF4444]/15 hover:bg-[#EF4444]/25 text-[#EF4444] border border-[#EF4444]/30 rounded-md text-xs font-medium transition-colors"
            >
              {cancelling ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <XCircle className="h-3.5 w-3.5" />}
              <span>Abort Assessment</span>
            </button>
          )}
          {scan.status === 'completed' && (
            <button
              onClick={handleGenerateReport}
              disabled={generatingReport}
              className="flex items-center gap-2 px-3.5 py-1.5 bg-[#3B82F6] hover:bg-blue-600 disabled:opacity-50 text-white rounded-md text-xs font-medium transition-colors shadow-sm"
            >
              {generatingReport ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <FileText className="h-3.5 w-3.5" />}
              <span>Generate Executive Report</span>
            </button>
          )}
        </div>
      </div>

      {/* Progress & Live Activity Box */}
      <div className="bg-[#1C1C1E] border border-[#303033] rounded-lg p-5 space-y-4">
        <div className="flex items-center justify-between text-xs">
          <span className="text-[#A1A1AA] font-medium uppercase tracking-wider text-[11px]">
            Execution Telemetry & Progression
          </span>
          <span className="text-[#3B82F6] font-mono font-bold">
            {scan.completed_tests} / {scan.total_tests} ({progressPercent}%)
          </span>
        </div>

        {/* Progress Bar */}
        <div className="w-full bg-[#222225] rounded-full h-2 overflow-hidden border border-[#303033]">
          <div
            className={`h-2 rounded-full transition-all duration-300 ${
              scan.status === 'completed'
                ? 'bg-[#22C55E]'
                : scan.status === 'failed'
                ? 'bg-[#EF4444]'
                : 'bg-[#3B82F6]'
            }`}
            style={{ width: `${progressPercent}%` }}
          />
        </div>

        {/* Activity ticker */}
        <div className="bg-[#222225] border border-[#303033] rounded-md px-3.5 py-2 flex items-center gap-2.5 text-xs">
          {isRunning ? (
            <Loader2 className="h-3.5 w-3.5 animate-spin text-[#3B82F6] shrink-0" />
          ) : scan.status === 'completed' ? (
            <CheckCircle className="h-3.5 w-3.5 text-[#22C55E] shrink-0" />
          ) : (
            <AlertTriangle className="h-3.5 w-3.5 text-[#EAB308] shrink-0" />
          )}
          <span className="font-mono text-[#F5F5F5] text-[11px] truncate">{currentActivity}</span>
        </div>
      </div>

      {/* Summary Metrics */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        <div className="bg-[#1C1C1E] border border-[#303033] rounded-lg p-3.5">
          <p className="text-[11px] font-medium text-[#A1A1AA] uppercase tracking-wider">Total Endpoints</p>
          <p className="text-xl font-bold text-[#F5F5F5] font-mono mt-1">{scan.total_endpoints}</p>
        </div>
        <div className="bg-[#1C1C1E] border border-[#303033] rounded-lg p-3.5">
          <p className="text-[11px] font-medium text-[#A1A1AA] uppercase tracking-wider">Tests Executed</p>
          <p className="text-xl font-bold text-[#F5F5F5] font-mono mt-1">{scan.completed_tests}</p>
        </div>
        <div className="bg-[#1C1C1E] border border-[#303033] rounded-lg p-3.5">
          <p className="text-[11px] font-medium text-[#A1A1AA] uppercase tracking-wider">Findings Detected</p>
          <p className="text-xl font-bold text-[#EF4444] font-mono mt-1">{scan.findings_count}</p>
        </div>
        <div className="bg-[#1C1C1E] border border-[#303033] rounded-lg p-3.5">
          <p className="text-[11px] font-medium text-[#A1A1AA] uppercase tracking-wider">Execution Posture</p>
          <p className="text-xl font-bold text-[#3B82F6] font-mono mt-1 capitalize">{scan.status}</p>
        </div>
      </div>

      {/* Findings Table */}
      <div className="bg-[#1C1C1E] border border-[#303033] rounded-lg overflow-hidden">
        <div className="p-3.5 border-b border-[#303033] flex items-center justify-between">
          <h2 className="text-xs font-semibold text-[#F5F5F5] uppercase tracking-wider flex items-center gap-2">
            <Bug className="h-3.5 w-3.5 text-[#EF4444]" />
            Discovered Vulnerabilities ({vulnerabilities.length})
          </h2>
          <span className="text-[10px] text-[#A1A1AA] font-mono">LIVE ASSIGNMENT</span>
        </div>
        {vulnerabilities.length === 0 ? (
          <div className="p-8 text-center text-[#A1A1AA] text-xs">
            {isRunning
              ? 'Security testing modules actively executing. Findings will stream here in real-time...'
              : 'Zero vulnerabilities identified for this assessment.'}
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-[#222225] text-[#A1A1AA] uppercase tracking-wider text-[11px] border-b border-[#303033]">
                <tr>
                  <th className="py-2.5 px-3.5">Severity</th>
                  <th className="py-2.5 px-3.5">Vulnerability Title</th>
                  <th className="py-2.5 px-3.5">OWASP Category</th>
                  <th className="py-2.5 px-3.5 text-center">Risk Score</th>
                  <th className="py-2.5 px-3.5">Status</th>
                  <th className="py-2.5 px-3.5 text-right">Details</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#303033]/60">
                {vulnerabilities.map((v) => (
                  <tr
                    key={v.id}
                    onClick={() => navigate(`/vulnerabilities/${v.id}`)}
                    className="hover:bg-[#222225]/40 cursor-pointer transition-colors"
                  >
                    <td className="py-2.5 px-3.5"><SeverityBadge severity={v.severity} /></td>
                    <td className="py-2.5 px-3.5 font-medium text-[#F5F5F5] max-w-xs truncate">{v.name}</td>
                    <td className="py-2.5 px-3.5 text-[#3B82F6] font-mono text-[11px]">{v.category}</td>
                    <td className="py-2.5 px-3.5 font-mono text-center font-bold text-[#F5F5F5]">{v.risk_score} / 10</td>
                    <td className="py-2.5 px-3.5">
                      <span className="capitalize px-2 py-0.5 rounded text-[10px] font-mono bg-[#222225] border border-[#303033] text-[#A1A1AA]">
                        {v.verification_status}
                      </span>
                    </td>
                    <td className="py-2.5 px-3.5 text-right">
                      <Link to={`/vulnerabilities/${v.id}`} className="text-[#3B82F6] hover:text-blue-400 p-1 inline-flex">
                        <ExternalLink className="h-3.5 w-3.5" />
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}

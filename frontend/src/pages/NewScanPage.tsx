import { useState, useEffect } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { projectsAPI, scansAPI } from '../services/api';
import type { Project } from '../types';
import { ScanLine, ShieldCheck, AlertCircle, Loader2 } from 'lucide-react';
import toast from 'react-hot-toast';
import { getErrorMessage } from '../utils/error';

const OWASP_CATEGORIES = [
  { id: 'API1:2023', name: 'Broken Object Level Authorization (BOLA)' },
  { id: 'API2:2023', name: 'Broken Authentication' },
  { id: 'API3:2023', name: 'Broken Object Property Level Authorization' },
  { id: 'API4:2023', name: 'Unrestricted Resource Consumption' },
  { id: 'API5:2023', name: 'Broken Function Level Authorization (BFLA)' },
  { id: 'API6:2023', name: 'Unrestricted Access to Sensitive Business Flows' },
  { id: 'API7:2023', name: 'Server-Side Request Forgery (SSRF)' },
  { id: 'API8:2023', name: 'Security Misconfiguration' },
  { id: 'API9:2023', name: 'Improper Inventory Management' },
  { id: 'API10:2023', name: 'Unsafe Consumption of APIs' },
];

export default function NewScanPage() {
  const navigate = useNavigate();
  const location = useLocation();
  const preselectedId = (location.state as any)?.projectId || '';

  const [projects, setProjects] = useState<Project[]>([]);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);

  const [projectId, setProjectId] = useState(preselectedId);
  const [scanName, setScanName] = useState(`Security Assessment - ${new Date().toLocaleDateString()}`);
  const [selectedCats, setSelectedCats] = useState<string[]>(OWASP_CATEGORIES.map(c => c.id));
  const [authConfirmed, setAuthConfirmed] = useState(false);

  useEffect(() => {
    projectsAPI.list().then(data => {
      setProjects(data);
      if (!projectId && data.length > 0) {
        setProjectId(data[0].id);
      }
    }).catch(() => toast.error('Failed to load projects')).finally(() => setLoading(false));
  }, []);

  const toggleCategory = (catId: string) => {
    setSelectedCats(prev =>
      prev.includes(catId) ? prev.filter(c => c !== catId) : [...prev, catId]
    );
  };

  const handleStartScan = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!projectId) {
      toast.error('Please select an API project');
      return;
    }
    if (!authConfirmed) {
      toast.error('You must confirm target testing authorization');
      return;
    }
    if (selectedCats.length === 0) {
      toast.error('Please select at least one security test category');
      return;
    }

    setSubmitting(true);
    try {
      const scan = await scansAPI.create({
        project_id: projectId,
        name: scanName,
        authorization_confirmed: authConfirmed,
        selected_categories: selectedCats,
        request_limit: 1000,
        rate_limit: 10,
        timeout: 10,
      });
      toast.success('Security assessment initiated');
      navigate(`/scans/${scan.id}`);
    } catch (err: unknown) {
      toast.error(getErrorMessage(err, 'Failed to start scan'));
      setSubmitting(false);
    }
  };

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center py-24 space-y-3">
        <Loader2 className="h-7 w-7 animate-spin text-[#3B82F6]" />
        <span className="text-xs text-[#A1A1AA] font-mono tracking-wider uppercase">Loading Assessment Engine...</span>
      </div>
    );
  }

  return (
    <div className="max-w-3xl mx-auto space-y-5">
      <div className="border-b border-[#303033] pb-4">
        <div className="flex items-center gap-2.5">
          <h1 className="text-xl font-semibold text-[#F5F5F5] tracking-tight">Configure Assessment Task</h1>
          <span className="px-2 py-0.5 text-[10px] font-mono font-medium rounded bg-[#222225] text-[#A1A1AA] border border-[#303033]">
            AUDIT TASK
          </span>
        </div>
        <p className="text-xs text-[#A1A1AA] mt-1">
          Select your target API project, choose OWASP Top 10 evaluation modules, and confirm authorization.
        </p>
      </div>

      <form onSubmit={handleStartScan} className="bg-[#1C1C1E] border border-[#303033] rounded-lg p-5 space-y-5 shadow-lg">
        {/* Project Selection */}
        <div>
          <label className="block text-[11px] font-medium text-[#A1A1AA] uppercase tracking-wider mb-1.5">
            Target API Asset
          </label>
          {projects.length === 0 ? (
            <div className="p-3 bg-[#EF4444]/10 border border-[#EF4444]/30 rounded-md text-[#EF4444] text-xs flex items-center gap-2">
              <AlertCircle className="h-4 w-4" /> Please create an API project first before starting a scan.
            </div>
          ) : (
            <select
              value={projectId}
              onChange={(e) => setProjectId(e.target.value)}
              className="w-full px-3 py-2 bg-[#222225] border border-[#303033] rounded-md text-xs text-[#F5F5F5] focus:outline-none focus:border-[#3B82F6] transition-colors"
            >
              {projects.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name} — {p.base_url}
                </option>
              ))}
            </select>
          )}
        </div>

        {/* Scan Name */}
        <div>
          <label className="block text-[11px] font-medium text-[#A1A1AA] uppercase tracking-wider mb-1.5">
            Assessment Identification
          </label>
          <input
            type="text"
            required
            value={scanName}
            onChange={(e) => setScanName(e.target.value)}
            className="w-full px-3 py-2 bg-[#222225] border border-[#303033] rounded-md text-xs text-[#F5F5F5] font-mono focus:outline-none focus:border-[#3B82F6] transition-colors"
          />
        </div>

        {/* OWASP Category Selection */}
        <div>
          <div className="flex items-center justify-between mb-2">
            <label className="text-[11px] font-medium text-[#A1A1AA] uppercase tracking-wider">
              OWASP API Security Top 10:2023 Modules
            </label>
            <div className="space-x-3 text-[11px]">
              <button
                type="button"
                onClick={() => setSelectedCats(OWASP_CATEGORIES.map(c => c.id))}
                className="text-[#3B82F6] hover:underline font-mono"
              >
                [Select All]
              </button>
              <button
                type="button"
                onClick={() => setSelectedCats([])}
                className="text-[#A1A1AA] hover:underline font-mono"
              >
                [Clear]
              </button>
            </div>
          </div>
          <div className="grid sm:grid-cols-2 gap-2 bg-[#222225] border border-[#303033] rounded-md p-3">
            {OWASP_CATEGORIES.map((cat) => {
              const checked = selectedCats.includes(cat.id);
              return (
                <label
                  key={cat.id}
                  className={`flex items-center gap-2 text-xs cursor-pointer p-1.5 rounded transition-colors ${
                    checked ? 'text-[#F5F5F5] bg-[#1C1C1E]' : 'text-[#A1A1AA] hover:text-[#F5F5F5]'
                  }`}
                >
                  <input
                    type="checkbox"
                    checked={checked}
                    onChange={() => toggleCategory(cat.id)}
                    className="rounded border-[#303033] bg-[#222225] text-[#3B82F6] focus:ring-[#3B82F6]"
                  />
                  <span className="font-mono text-[#3B82F6] text-[10px] shrink-0">{cat.id.split(':')[0]}</span>
                  <span className="truncate text-[11px]">{cat.name}</span>
                </label>
              );
            })}
          </div>
        </div>

        {/* Mandatory Authorization Confirmation */}
        <div className="bg-[#222225] border border-[#303033] rounded-md p-4 space-y-2.5">
          <div className="flex items-start gap-2.5">
            <ShieldCheck className="h-4 w-4 text-[#3B82F6] shrink-0 mt-0.5" />
            <div>
              <h4 className="text-xs font-semibold text-[#F5F5F5] uppercase tracking-wide">
                Target Scope & Authorization Verification
              </h4>
              <p className="text-[11px] text-[#A1A1AA] mt-0.5 leading-relaxed">
                Security testing will execute automated HTTP attack vectors against the target endpoints. Tests must only be executed against systems you own or have explicit authorization to assess.
              </p>
            </div>
          </div>
          <div className="pt-2 border-t border-[#303033]">
            <label className="flex items-center gap-2 text-xs text-[#F5F5F5] cursor-pointer">
              <input
                type="checkbox"
                required
                checked={authConfirmed}
                onChange={(e) => setAuthConfirmed(e.target.checked)}
                className="h-3.5 w-3.5 rounded border-[#303033] bg-[#1C1C1E] text-[#3B82F6] focus:ring-[#3B82F6]"
              />
              <span className="text-[11px]">I confirm that I am authorized to test this target API and approve controlled assessment requests.</span>
            </label>
          </div>
        </div>

        {/* Action Button */}
        <div className="flex justify-end pt-2">
          <button
            type="submit"
            disabled={submitting || projects.length === 0 || !authConfirmed}
            className="flex items-center gap-2 px-4 py-2 bg-[#3B82F6] hover:bg-blue-600 disabled:opacity-50 text-white rounded-md text-xs font-medium transition-colors shadow-sm"
          >
            {submitting ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <ScanLine className="h-3.5 w-3.5" />}
            <span>{submitting ? 'Initiating Scan...' : 'Launch Security Assessment'}</span>
          </button>
        </div>
      </form>
    </div>
  );
}

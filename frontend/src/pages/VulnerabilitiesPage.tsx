import { useState, useEffect } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { vulnerabilitiesAPI, projectsAPI } from '../services/api';
import type { Vulnerability, Project } from '../types';
import SeverityBadge from '../components/common/SeverityBadge';
import {
  Bug, Search, ExternalLink, Loader2
} from 'lucide-react';
import toast from 'react-hot-toast';

export default function VulnerabilitiesPage() {
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();

  const [vulns, setVulns] = useState<Vulnerability[]>([]);
  const [projects, setProjects] = useState<Project[]>([]);
  const [loading, setLoading] = useState(true);

  // Filters from query params or state
  const initialProjectId = searchParams.get('project_id') || 'all';
  const initialStatus = searchParams.get('status') || 'all';

  const [selectedProject, setSelectedProject] = useState<string>(initialProjectId);
  const [selectedStatus, setSelectedStatus] = useState<string>(initialStatus);
  const [selectedSev, setSelectedSev] = useState<string>('all');
  const [selectedCat, setSelectedCat] = useState<string>('all');
  const [searchTerm, setSearchTerm] = useState('');

  useEffect(() => {
    Promise.all([
      vulnerabilitiesAPI.list({
        project_id: selectedProject !== 'all' ? selectedProject : undefined,
        status: selectedStatus !== 'all' ? selectedStatus : undefined,
      }),
      projectsAPI.list(),
    ])
      .then(([vData, pData]) => {
        setVulns(vData);
        setProjects(pData);
      })
      .catch(() => toast.error('Failed to load vulnerabilities inventory'))
      .finally(() => setLoading(false));
  }, [selectedProject, selectedStatus]);

  const filtered = vulns.filter((v) => {
    const matchesSearch =
      v.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
      v.category.toLowerCase().includes(searchTerm.toLowerCase()) ||
      (v.endpoint_path && v.endpoint_path.toLowerCase().includes(searchTerm.toLowerCase())) ||
      v.description.toLowerCase().includes(searchTerm.toLowerCase());
    const matchesSev = selectedSev === 'all' || v.severity.toLowerCase() === selectedSev.toLowerCase();
    const matchesCat = selectedCat === 'all' || v.category.toLowerCase() === selectedCat.toLowerCase();
    return matchesSearch && matchesSev && matchesCat;
  });

  const categories = Array.from(new Set(vulns.map((v) => v.category)));

  const handleProjectChange = (pid: string) => {
    setSelectedProject(pid);
    if (pid !== 'all') {
      searchParams.set('project_id', pid);
    } else {
      searchParams.delete('project_id');
    }
    setSearchParams(searchParams);
  };

  const handleStatusChange = (status: string) => {
    setSelectedStatus(status);
    if (status !== 'all') {
      searchParams.set('status', status);
    } else {
      searchParams.delete('status');
    }
    setSearchParams(searchParams);
  };

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center py-24 space-y-3">
        <Loader2 className="h-7 w-7 animate-spin text-[#3B82F6]" />
        <span className="text-xs text-[#A1A1AA] font-mono tracking-wider uppercase">Loading Vulnerability Ledger...</span>
      </div>
    );
  }

  return (
    <div className="space-y-5">
      {/* Top Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-[#303033] pb-5">
        <div>
          <div className="flex items-center gap-2.5">
            <h1 className="text-xl font-semibold text-[#F5F5F5] tracking-tight">Canonical Vulnerability Ledger</h1>
            <span className="px-2 py-0.5 text-[10px] font-mono font-medium rounded bg-[#222225] text-[#A1A1AA] border border-[#303033]">
              {vulns.length} CANONICAL ISSUES
            </span>
          </div>
          <p className="text-xs text-[#A1A1AA] mt-1">
            Consolidated project-wise vulnerabilities with lifecycle tracking and deduplicated detection history
          </p>
        </div>
        <div className="flex items-center gap-2 self-start sm:self-auto">
          {projects.length > 0 && (
            <select
              value={selectedProject}
              onChange={(e) => handleProjectChange(e.target.value)}
              className="px-3 py-1.5 bg-[#1C1C1E] border border-[#303033] rounded-md text-[#F5F5F5] text-xs focus:outline-none focus:border-[#3B82F6] transition-colors"
            >
              <option value="all">All Monitored Projects ({projects.length})</option>
              {projects.map((p) => (
                <option key={p.id} value={p.id}>{p.name}</option>
              ))}
            </select>
          )}
        </div>
      </div>

      {/* Lifecycle Status Tabs */}
      <div className="flex flex-wrap items-center gap-1.5 border-b border-[#303033] pb-3">
        {[
          { id: 'all', label: 'All Postures' },
          { id: 'open', label: 'Open' },
          { id: 'confirmed', label: 'Confirmed' },
          { id: 'reopened', label: 'Reopened' },
          { id: 'fixed', label: 'Remediated' },
          { id: 'accepted_risk', label: 'Accepted Risk' },
          { id: 'false_positive', label: 'False Positive' },
        ].map((tab) => (
          <button
            key={tab.id}
            onClick={() => handleStatusChange(tab.id)}
            className={`px-3 py-1.5 rounded-md text-xs font-medium transition-colors ${
              selectedStatus === tab.id
                ? 'bg-[#222225] text-[#F5F5F5] border border-[#303033]'
                : 'text-[#A1A1AA] hover:text-[#F5F5F5] hover:bg-[#1C1C1E]'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Filter and Search Bar */}
      <div className="bg-[#1C1C1E] border border-[#303033] rounded-lg p-3.5 flex flex-wrap items-center justify-between gap-3">
        {/* Search Input */}
        <div className="relative flex-1 min-w-[240px]">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-3.5 w-3.5 text-[#71717A]" />
          <input
            type="text"
            placeholder="Search by title, OWASP category, endpoint path..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="w-full pl-8 pr-3 py-1.5 bg-[#222225] border border-[#303033] rounded-md text-xs text-[#F5F5F5] placeholder-[#71717A] focus:outline-none focus:border-[#3B82F6] transition-colors"
          />
        </div>

        {/* Severity Pills */}
        <div className="flex items-center gap-1 text-xs">
          {['all', 'critical', 'high', 'medium', 'low'].map((sev) => (
            <button
              key={sev}
              onClick={() => setSelectedSev(sev)}
              className={`px-2.5 py-1 rounded-md capitalize text-[11px] font-mono transition-colors ${
                selectedSev === sev
                  ? 'bg-[#3B82F6] text-white'
                  : 'bg-[#222225] text-[#A1A1AA] hover:text-[#F5F5F5] border border-[#303033]'
              }`}
            >
              {sev}
            </button>
          ))}
        </div>

        {/* Category Dropdown */}
        {categories.length > 0 && (
          <select
            value={selectedCat}
            onChange={(e) => setSelectedCat(e.target.value)}
            className="px-2.5 py-1.5 bg-[#222225] border border-[#303033] rounded-md text-xs text-[#F5F5F5] focus:outline-none focus:border-[#3B82F6] transition-colors"
          >
            <option value="all">All OWASP Categories</option>
            {categories.map((cat) => (
              <option key={cat} value={cat}>{cat}</option>
            ))}
          </select>
        )}
      </div>

      {/* Table */}
      <div className="bg-[#1C1C1E] border border-[#303033] rounded-lg overflow-hidden">
        {filtered.length === 0 ? (
          <div className="p-12 text-center text-[#A1A1AA] text-xs">
            <Bug className="h-8 w-8 mx-auto text-[#71717A] mb-2" />
            <p>No distinct vulnerabilities match your search and filter criteria.</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-[#222225] text-[#A1A1AA] uppercase tracking-wider text-[11px] border-b border-[#303033]">
                <tr>
                  <th className="py-2.5 px-3.5">Severity</th>
                  <th className="py-2.5 px-3.5">Vulnerability Finding</th>
                  <th className="py-2.5 px-3.5">Project Target</th>
                  <th className="py-2.5 px-3.5">OWASP Category</th>
                  <th className="py-2.5 px-3.5 text-center">Lifecycle Status</th>
                  <th className="py-2.5 px-3.5 text-center">Hits</th>
                  <th className="py-2.5 px-3.5">Last Seen</th>
                  <th className="py-2.5 px-3.5 text-right">Details</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#303033]/60">
                {filtered.map((v) => (
                  <tr
                    key={v.id}
                    onClick={() => navigate(`/vulnerabilities/${v.id}`)}
                    className="hover:bg-[#222225]/40 cursor-pointer transition-colors"
                  >
                    <td className="py-2.5 px-3.5"><SeverityBadge severity={v.severity} /></td>
                    <td className="py-2.5 px-3.5 max-w-sm">
                      <p className="font-medium text-[#F5F5F5] truncate">{v.name}</p>
                      {v.endpoint_path && (
                        <p className="text-[11px] font-mono text-[#A1A1AA] truncate mt-0.5">
                          <span className="text-[#3B82F6] font-semibold">{v.endpoint_method || 'GET'}</span> {v.endpoint_path}
                        </p>
                      )}
                    </td>
                    <td className="py-2.5 px-3.5 text-[#A1A1AA] truncate max-w-[140px]">
                      {v.project_name || 'Project'}
                    </td>
                    <td className="py-2.5 px-3.5 text-[#3B82F6] font-mono text-[11px]">{v.category}</td>
                    <td className="py-2.5 px-3.5 text-center">
                      <LifecycleBadge status={v.status} />
                    </td>
                    <td className="py-2.5 px-3.5 text-center font-mono">
                      <span className="px-1.5 py-0.5 rounded text-[10px] bg-[#3B82F6]/10 text-[#3B82F6] border border-[#3B82F6]/20 font-bold">
                        {v.detection_count}x
                      </span>
                    </td>
                    <td className="py-2.5 px-3.5 text-[#A1A1AA] font-mono text-[11px]">
                      {v.last_seen ? new Date(v.last_seen).toLocaleDateString() : '—'}
                    </td>
                    <td className="py-2.5 px-3.5 text-right">
                      <button className="text-[#3B82F6] hover:text-blue-400 p-1">
                        <ExternalLink className="h-3.5 w-3.5" />
                      </button>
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

function LifecycleBadge({ status }: { status: string }) {
  const map: Record<string, string> = {
    open: 'bg-[#EAB308]/15 text-[#EAB308] border-[#EAB308]/30',
    confirmed: 'bg-[#EF4444]/15 text-[#EF4444] border-[#EF4444]/30',
    reopened: 'bg-purple-500/15 text-purple-400 border-purple-500/30',
    fixed: 'bg-[#22C55E]/15 text-[#22C55E] border-[#22C55E]/30',
    accepted_risk: 'bg-[#A1A1AA]/15 text-[#A1A1AA] border-[#A1A1AA]/30',
    false_positive: 'bg-[#3B82F6]/15 text-[#3B82F6] border-[#3B82F6]/30',
  };
  const cls = map[status] || 'bg-[#222225] text-[#A1A1AA] border-[#303033]';
  return (
    <span className={`px-2 py-0.5 rounded text-[10px] font-mono font-medium uppercase tracking-wider border ${cls}`}>
      {status ? status.replace('_', ' ') : 'Open'}
    </span>
  );
}

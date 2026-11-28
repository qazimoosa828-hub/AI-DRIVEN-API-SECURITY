import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { projectsAPI, endpointsAPI, discoveryAPI, vulnerabilitiesAPI } from '../services/api';
import type { Project, APIEndpoint, Vulnerability } from '../types';
import MethodBadge from '../components/common/MethodBadge';
import SeverityBadge from '../components/common/SeverityBadge';
import {
  Globe, ScanLine, Upload, Search, Plus, ArrowLeft, Loader2, FileCode, ShieldAlert,
  Bug, ExternalLink, ShieldCheck
} from 'lucide-react';
import toast from 'react-hot-toast';
import { getErrorMessage } from '../utils/error';

export default function ProjectDetailPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [project, setProject] = useState<Project | null>(null);
  const [endpoints, setEndpoints] = useState<APIEndpoint[]>([]);
  const [vulnerabilities, setVulnerabilities] = useState<Vulnerability[]>([]);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState<'endpoints' | 'vulnerabilities'>('endpoints');
  const [discovering, setDiscovering] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [showManualModal, setShowManualModal] = useState(false);
  const [manualForm, setManualForm] = useState({ path: '', method: 'GET', description: '', authentication_required: false });

  const loadData = async () => {
    if (!id) return;
    try {
      const [projData, epsData, vulnsData] = await Promise.all([
        projectsAPI.get(id),
        endpointsAPI.list(id),
        vulnerabilitiesAPI.list({ project_id: id }),
      ]);
      setProject(projData);
      setEndpoints(epsData);
      setVulnerabilities(vulnsData);
    } catch {
      toast.error('Failed to load project details');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [id]);

  const handleDiscoverUrl = async () => {
    if (!id || !project) return;
    setDiscovering(true);
    try {
      const eps = await discoveryAPI.discoverFromUrl(id, project.base_url);
      setEndpoints(eps);
      toast.success(`Discovered ${eps.length} endpoints from ${project.base_url}`);
    } catch (err: unknown) {
      toast.error(getErrorMessage(err, 'Discovery failed'));
    } finally {
      setDiscovering(false);
    }
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file || !id) return;
    setUploading(true);
    try {
      const eps = await discoveryAPI.uploadSpec(id, file);
      setEndpoints(eps);
      toast.success(`Parsed ${eps.length} endpoints from specification!`);
    } catch (err: unknown) {
      toast.error(getErrorMessage(err, 'Failed to parse OpenAPI file'));
    } finally {
      setUploading(false);
    }
  };

  const handleAddManual = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!id || !manualForm.path) return;
    try {
      const { data } = await import('../services/api').then(m => m.default.post(`/api/discovery/projects/${id}/endpoints`, manualForm));
      setEndpoints([...endpoints, data]);
      toast.success('Endpoint added');
      setShowManualModal(false);
      setManualForm({ path: '', method: 'GET', description: '', authentication_required: false });
    } catch (err: unknown) {
      toast.error(getErrorMessage(err, 'Failed to add endpoint'));
    }
  };

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center py-24 space-y-3">
        <Loader2 className="h-7 w-7 animate-spin text-[#3B82F6]" />
        <span className="text-xs text-[#A1A1AA] font-mono tracking-wider uppercase">Loading Asset Details...</span>
      </div>
    );
  }

  if (!project) {
    return <div className="text-[#A1A1AA] text-center py-10 text-xs">Project not found.</div>;
  }

  const openVulnsCount = vulnerabilities.filter(v => ['open', 'confirmed', 'reopened'].includes(v.status)).length;
  const fixedVulnsCount = vulnerabilities.filter(v => v.status === 'fixed').length;

  return (
    <div className="space-y-5">
      {/* Top Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-[#303033] pb-5">
        <div className="flex items-center gap-3">
          <button
            onClick={() => navigate('/projects')}
            className="p-1.5 text-[#A1A1AA] hover:text-[#F5F5F5] bg-[#1C1C1E] hover:bg-[#222225] border border-[#303033] rounded-md transition-colors"
            title="Back to Projects"
          >
            <ArrowLeft className="h-4 w-4" />
          </button>
          <div>
            <div className="flex items-center gap-2.5">
              <h1 className="text-xl font-semibold text-[#F5F5F5] tracking-tight">{project.name}</h1>
              <span className="px-2 py-0.5 text-[10px] font-mono font-medium rounded bg-[#222225] text-[#A1A1AA] border border-[#303033]">
                PROJECT ASSET
              </span>
            </div>
            <div className="flex items-center gap-2 text-xs text-[#A1A1AA] mt-1 font-mono">
              <Globe className="h-3.5 w-3.5 text-[#3B82F6]" />
              <a href={project.base_url} target="_blank" rel="noreferrer" className="text-[#3B82F6] hover:underline">
                {project.base_url}
              </a>
            </div>
          </div>
        </div>

        <div className="flex items-center gap-2.5 self-start sm:self-auto">
          <button
            onClick={() => navigate('/scans/new', { state: { projectId: project.id } })}
            className="flex items-center gap-2 px-3.5 py-1.5 bg-[#3B82F6] hover:bg-blue-600 text-white rounded-md text-xs font-medium transition-colors shadow-sm"
          >
            <ScanLine className="h-3.5 w-3.5" />
            <span>Launch Security Scan</span>
          </button>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex items-center gap-2 border-b border-[#303033] pb-2">
        <button
          onClick={() => setActiveTab('endpoints')}
          className={`flex items-center gap-2 px-3 py-1.5 rounded-md text-xs font-medium transition-colors ${
            activeTab === 'endpoints'
              ? 'bg-[#222225] text-[#F5F5F5] border border-[#303033]'
              : 'text-[#A1A1AA] hover:text-[#F5F5F5] hover:bg-[#1C1C1E]'
          }`}
        >
          <FileCode className="h-3.5 w-3.5" />
          <span>Discovered Endpoints</span>
          <span className="font-mono text-[10px] px-1.5 py-0.2 rounded bg-[#1C1C1E] border border-[#303033] text-[#A1A1AA]">
            {endpoints.length}
          </span>
        </button>

        <button
          onClick={() => setActiveTab('vulnerabilities')}
          className={`flex items-center gap-2 px-3 py-1.5 rounded-md text-xs font-medium transition-colors ${
            activeTab === 'vulnerabilities'
              ? 'bg-[#222225] text-[#F5F5F5] border border-[#303033]'
              : 'text-[#A1A1AA] hover:text-[#F5F5F5] hover:bg-[#1C1C1E]'
          }`}
        >
          <Bug className="h-3.5 w-3.5" />
          <span>Unique Vulnerabilities</span>
          <span className="font-mono text-[10px] px-1.5 py-0.2 rounded bg-[#1C1C1E] border border-[#303033] text-[#A1A1AA]">
            {vulnerabilities.length}
          </span>
          {openVulnsCount > 0 && (
            <span className="px-1.5 py-0.2 rounded text-[10px] bg-[#EF4444]/15 text-[#EF4444] border border-[#EF4444]/30 font-mono font-medium">
              {openVulnsCount} active
            </span>
          )}
        </button>
      </div>

      {activeTab === 'endpoints' ? (
        <div className="space-y-4">
          {/* Action Discovery Controls */}
          <div className="flex flex-wrap items-center justify-between gap-3 bg-[#1C1C1E] border border-[#303033] rounded-lg p-3.5">
            <span className="text-xs text-[#A1A1AA]">Target API route surface catalog:</span>
            <div className="flex items-center gap-2">
              <button
                onClick={handleDiscoverUrl}
                disabled={discovering}
                className="flex items-center gap-1.5 px-3 py-1.5 bg-[#3B82F6] hover:bg-blue-600 disabled:opacity-50 text-white rounded-md text-xs font-medium transition-colors"
              >
                {discovering ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Search className="h-3.5 w-3.5" />}
                <span>Auto-Discover from URL</span>
              </button>
              <label className="flex items-center gap-1.5 px-3 py-1.5 bg-[#222225] hover:bg-[#28282c] border border-[#303033] text-[#F5F5F5] rounded-md text-xs font-medium cursor-pointer transition-colors">
                {uploading ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Upload className="h-3.5 w-3.5" />}
                <span>Upload OpenAPI (JSON/YAML)</span>
                <input type="file" accept=".json,.yaml,.yml" onChange={handleFileUpload} className="hidden" />
              </label>
              <button
                onClick={() => setShowManualModal(true)}
                className="flex items-center gap-1.5 px-3 py-1.5 bg-[#222225] hover:bg-[#28282c] border border-[#303033] text-[#A1A1AA] hover:text-[#F5F5F5] rounded-md text-xs transition-colors"
              >
                <Plus className="h-3.5 w-3.5" />
                <span>Add Endpoint</span>
              </button>
            </div>
          </div>

          {/* Endpoints Table */}
          <div className="bg-[#1C1C1E] border border-[#303033] rounded-lg overflow-hidden">
            {endpoints.length === 0 ? (
              <div className="p-10 text-center text-[#A1A1AA] text-xs">
                <FileCode className="h-8 w-8 mx-auto text-[#71717A] mb-2" />
                <p>No endpoints discovered yet. Use "Auto-Discover from URL" or "Upload OpenAPI" above.</p>
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="bg-[#222225] text-[#A1A1AA] uppercase tracking-wider text-[11px] border-b border-[#303033]">
                    <tr>
                      <th className="py-2.5 px-3.5">Method</th>
                      <th className="py-2.5 px-3.5">Path</th>
                      <th className="py-2.5 px-3.5">Description</th>
                      <th className="py-2.5 px-3.5">Auth Enforcement</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#303033]/60">
                    {endpoints.map((ep) => (
                      <tr key={ep.id} className="hover:bg-[#222225]/40 transition-colors">
                        <td className="py-2.5 px-3.5"><MethodBadge method={ep.method} /></td>
                        <td className="py-2.5 px-3.5 font-mono text-[#F5F5F5]">{ep.path}</td>
                        <td className="py-2.5 px-3.5 text-[#A1A1AA] max-w-xs truncate">{ep.description || '—'}</td>
                        <td className="py-2.5 px-3.5">
                          {ep.authentication_required ? (
                            <span className="inline-flex items-center gap-1 text-[#EAB308] font-mono text-[11px]">
                              <ShieldAlert className="h-3 w-3" /> Required
                            </span>
                          ) : (
                            <span className="text-[#A1A1AA] font-mono text-[11px] flex items-center gap-1">
                              <ShieldCheck className="h-3 w-3 text-[#22C55E]" /> Public
                            </span>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      ) : (
        /* Unique Vulnerabilities Tab */
        <div className="space-y-4">
          <div className="bg-[#1C1C1E] border border-[#303033] rounded-lg p-3.5 flex flex-wrap items-center justify-between gap-4 text-xs">
            <span className="text-[#A1A1AA]">
              Consolidated unique vulnerabilities for <span className="font-semibold text-[#F5F5F5]">{project.name}</span> across historical evaluations.
            </span>
            <div className="flex items-center gap-3 font-mono text-xs">
              <span className="text-[#EF4444] font-semibold">{openVulnsCount} Active</span>
              <span className="text-[#303033]">|</span>
              <span className="text-[#22C55E] font-semibold">{fixedVulnsCount} Remediated</span>
            </div>
          </div>

          <div className="bg-[#1C1C1E] border border-[#303033] rounded-lg overflow-hidden">
            {vulnerabilities.length === 0 ? (
              <div className="p-10 text-center text-[#A1A1AA] text-xs">
                <Bug className="h-8 w-8 mx-auto text-[#71717A] mb-2" />
                <p>No vulnerabilities detected for this project yet. Run a security scan to evaluate posture.</p>
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="bg-[#222225] text-[#A1A1AA] uppercase tracking-wider text-[11px] border-b border-[#303033]">
                    <tr>
                      <th className="py-2.5 px-3.5">Severity</th>
                      <th className="py-2.5 px-3.5">Finding Name</th>
                      <th className="py-2.5 px-3.5">OWASP Category</th>
                      <th className="py-2.5 px-3.5 text-center">Lifecycle</th>
                      <th className="py-2.5 px-3.5 text-center">Detections</th>
                      <th className="py-2.5 px-3.5">Last Seen</th>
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
                        <td className="py-2.5 px-3.5 max-w-sm">
                          <p className="font-medium text-[#F5F5F5] truncate">{v.name}</p>
                          {v.endpoint_path && (
                            <p className="text-[11px] font-mono text-[#A1A1AA] truncate mt-0.5">
                              <span className="text-[#3B82F6] font-semibold">{v.endpoint_method || 'GET'}</span> {v.endpoint_path}
                            </p>
                          )}
                        </td>
                        <td className="py-2.5 px-3.5 text-[#3B82F6] font-mono text-[11px]">{v.category}</td>
                        <td className="py-2.5 px-3.5 text-center">
                          <span className={`px-2 py-0.5 rounded text-[10px] font-mono uppercase tracking-wider border ${
                            v.status === 'fixed'
                              ? 'bg-[#22C55E]/15 text-[#22C55E] border-[#22C55E]/30'
                              : v.status === 'reopened'
                              ? 'bg-purple-500/15 text-purple-400 border-purple-500/30'
                              : 'bg-[#EAB308]/15 text-[#EAB308] border-[#EAB308]/30'
                          }`}>
                            {v.status || 'open'}
                          </span>
                        </td>
                        <td className="py-2.5 px-3.5 text-center">
                          <span className="px-1.5 py-0.5 rounded text-[10px] font-mono bg-[#3B82F6]/10 text-[#3B82F6] border border-[#3B82F6]/20 font-bold">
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
      )}

      {/* Manual Add Endpoint Modal */}
      {showManualModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 backdrop-blur-sm p-4">
          <div className="bg-[#1C1C1E] border border-[#303033] rounded-lg p-5 w-full max-w-md shadow-2xl">
            <div className="flex items-center justify-between pb-3 border-b border-[#303033] mb-4">
              <h2 className="text-sm font-semibold text-[#F5F5F5] uppercase tracking-wider">
                Add Endpoint Manually
              </h2>
              <span className="text-[10px] font-mono text-[#A1A1AA] bg-[#222225] px-1.5 py-0.5 rounded border border-[#303033]">
                ENDPOINT
              </span>
            </div>

            <form onSubmit={handleAddManual} className="space-y-4">
              <div>
                <label className="block text-[11px] font-medium text-[#A1A1AA] uppercase tracking-wider mb-1.5">
                  HTTP Method
                </label>
                <select
                  value={manualForm.method}
                  onChange={(e) => setManualForm({ ...manualForm, method: e.target.value })}
                  className="w-full px-3 py-2 bg-[#222225] border border-[#303033] rounded-md text-xs text-[#F5F5F5] focus:outline-none focus:border-[#3B82F6] transition-colors"
                >
                  <option value="GET">GET</option>
                  <option value="POST">POST</option>
                  <option value="PUT">PUT</option>
                  <option value="DELETE">DELETE</option>
                  <option value="PATCH">PATCH</option>
                </select>
              </div>

              <div>
                <label className="block text-[11px] font-medium text-[#A1A1AA] uppercase tracking-wider mb-1.5">
                  Path
                </label>
                <input
                  type="text"
                  required
                  placeholder="/api/items/{id}"
                  value={manualForm.path}
                  onChange={(e) => setManualForm({ ...manualForm, path: e.target.value })}
                  className="w-full px-3 py-2 bg-[#222225] border border-[#303033] rounded-md text-xs text-[#F5F5F5] font-mono placeholder-[#71717A] focus:outline-none focus:border-[#3B82F6] transition-colors"
                />
              </div>

              <div>
                <label className="block text-[11px] font-medium text-[#A1A1AA] uppercase tracking-wider mb-1.5">
                  Description
                </label>
                <input
                  type="text"
                  placeholder="Endpoint scope or functionality..."
                  value={manualForm.description}
                  onChange={(e) => setManualForm({ ...manualForm, description: e.target.value })}
                  className="w-full px-3 py-2 bg-[#222225] border border-[#303033] rounded-md text-xs text-[#F5F5F5] placeholder-[#71717A] focus:outline-none focus:border-[#3B82F6] transition-colors"
                />
              </div>

              <div className="flex items-center gap-2 pt-1">
                <input
                  type="checkbox"
                  id="auth_req"
                  checked={manualForm.authentication_required}
                  onChange={(e) => setManualForm({ ...manualForm, authentication_required: e.target.checked })}
                  className="rounded border-[#303033] text-[#3B82F6] focus:ring-[#3B82F6] bg-[#222225]"
                />
                <label htmlFor="auth_req" className="text-xs text-[#F5F5F5]">Requires Authentication Token</label>
              </div>

              <div className="flex items-center justify-end gap-2 pt-3 border-t border-[#303033]">
                <button
                  type="button"
                  onClick={() => setShowManualModal(false)}
                  className="px-3 py-1.5 bg-[#222225] hover:bg-[#28282c] border border-[#303033] text-[#A1A1AA] hover:text-[#F5F5F5] rounded-md text-xs transition-colors"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-3.5 py-1.5 bg-[#3B82F6] hover:bg-blue-600 text-white rounded-md text-xs font-medium transition-colors"
                >
                  Save Endpoint
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}

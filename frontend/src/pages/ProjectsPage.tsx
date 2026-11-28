import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { projectsAPI } from '../services/api';
import type { Project } from '../types';
import { FolderOpen, Plus, ExternalLink, Trash2, Calendar, Globe, Loader2, Server } from 'lucide-react';
import toast from 'react-hot-toast';
import { getErrorMessage } from '../utils/error';

export default function ProjectsPage() {
  const navigate = useNavigate();
  const [projects, setProjects] = useState<Project[]>([]);
  const [loading, setLoading] = useState(true);
  const [showModal, setShowModal] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [form, setForm] = useState({ name: '', base_url: 'http://localhost:8001', description: '' });

  const loadProjects = async () => {
    try {
      const data = await projectsAPI.list();
      setProjects(data);
    } catch {
      toast.error('Failed to load projects');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadProjects();
  }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!form.name || !form.base_url) {
      toast.error('Name and Base URL are required');
      return;
    }
    setSubmitting(true);
    try {
      const created = await projectsAPI.create(form);
      toast.success('Project created successfully');
      setShowModal(false);
      setForm({ name: '', base_url: 'http://localhost:8001', description: '' });
      setProjects([created, ...projects]);
      navigate(`/projects/${created.id}`);
    } catch (err: unknown) {
      toast.error(getErrorMessage(err, 'Failed to create project'));
    } finally {
      setSubmitting(false);
    }
  };

  const handleDelete = async (e: React.MouseEvent, id: string) => {
    e.stopPropagation();
    if (!window.confirm('Are you sure you want to delete this project and all associated scans?')) return;
    try {
      await projectsAPI.delete(id);
      toast.success('Project deleted');
      setProjects(projects.filter(p => p.id !== id));
    } catch {
      toast.error('Failed to delete project');
    }
  };

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center py-24 space-y-3">
        <Loader2 className="h-7 w-7 animate-spin text-[#3B82F6]" />
        <span className="text-xs text-[#A1A1AA] font-mono tracking-wider uppercase">Loading Projects...</span>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Top Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-[#303033] pb-5">
        <div>
          <div className="flex items-center gap-2.5">
            <h1 className="text-xl font-semibold text-[#F5F5F5] tracking-tight">API Target Assets</h1>
            <span className="px-2 py-0.5 text-[10px] font-mono font-medium rounded bg-[#222225] text-[#A1A1AA] border border-[#303033]">
              {projects.length} ASSETS
            </span>
          </div>
          <p className="text-xs text-[#A1A1AA] mt-1">Manage target APIs, endpoint inventories, and authentication contexts</p>
        </div>
        <button
          onClick={() => setShowModal(true)}
          className="flex items-center gap-2 px-3.5 py-1.5 bg-[#3B82F6] hover:bg-blue-600 text-white rounded-md text-xs font-medium transition-colors shadow-sm self-start sm:self-auto"
        >
          <Plus className="h-3.5 w-3.5" />
          <span>New Target Project</span>
        </button>
      </div>

      {projects.length === 0 ? (
        <div className="flex flex-col items-center justify-center py-20 bg-[#1C1C1E] border border-[#303033] rounded-lg text-center p-8">
          <div className="p-3 bg-[#222225] rounded-lg border border-[#303033] mb-4">
            <FolderOpen className="h-10 w-10 text-[#A1A1AA]" />
          </div>
          <h3 className="text-base font-semibold text-[#F5F5F5] mb-1.5">No Monitored APIs Yet</h3>
          <p className="text-xs text-[#A1A1AA] max-w-sm mb-5">
            Create an API project to discover routes, upload OpenAPI specifications, and run security audits.
          </p>
          <button
            onClick={() => setShowModal(true)}
            className="px-4 py-2 bg-[#3B82F6] hover:bg-blue-600 text-white rounded-md text-xs font-medium transition-colors"
          >
            Create First Project
          </button>
        </div>
      ) : (
        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
          {projects.map((p) => (
            <div
              key={p.id}
              onClick={() => navigate(`/projects/${p.id}`)}
              className="bg-[#1C1C1E] border border-[#303033] hover:border-[#3B82F6]/60 rounded-lg p-4 cursor-pointer transition-all flex flex-col justify-between group"
            >
              <div>
                <div className="flex items-start justify-between mb-2">
                  <div className="flex items-center gap-2 min-w-0">
                    <div className="p-1.5 rounded bg-[#222225] border border-[#303033] text-[#3B82F6]">
                      <Server className="h-3.5 w-3.5" />
                    </div>
                    <h3 className="text-sm font-semibold text-[#F5F5F5] truncate group-hover:text-[#3B82F6] transition-colors">
                      {p.name}
                    </h3>
                  </div>
                  <button
                    onClick={(e) => handleDelete(e, p.id)}
                    className="text-[#71717A] hover:text-[#EF4444] p-1 transition-colors"
                    title="Delete project"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>

                <p className="text-[#A1A1AA] text-xs line-clamp-2 mb-3 h-8">
                  {p.description || 'No description provided.'}
                </p>

                <div className="flex items-center gap-2 text-xs text-[#A1A1AA] bg-[#222225] border border-[#303033] px-2.5 py-1.5 rounded-md font-mono mb-3">
                  <Globe className="h-3 w-3 text-[#3B82F6] shrink-0" />
                  <span className="truncate text-[11px]">{p.base_url}</span>
                </div>
              </div>

              <div className="border-t border-[#303033] pt-3 flex items-center justify-between text-[11px] text-[#A1A1AA]">
                <span className="flex items-center gap-1 font-mono">
                  <Calendar className="h-3 w-3 text-[#71717A]" />
                  {new Date(p.created_at).toLocaleDateString()}
                </span>
                <span className="text-[#3B82F6] group-hover:text-blue-400 flex items-center gap-1 font-medium transition-colors">
                  <span>Endpoints</span>
                  <ExternalLink className="h-3 w-3" />
                </span>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Create Modal */}
      {showModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 backdrop-blur-sm p-4">
          <div className="bg-[#1C1C1E] border border-[#303033] rounded-lg p-5 w-full max-w-md shadow-2xl">
            <div className="flex items-center justify-between pb-3 border-b border-[#303033] mb-4">
              <h2 className="text-sm font-semibold text-[#F5F5F5] uppercase tracking-wider">
                Create Monitored API Asset
              </h2>
              <span className="text-[10px] font-mono text-[#A1A1AA] bg-[#222225] px-1.5 py-0.5 rounded border border-[#303033]">
                ASSET
              </span>
            </div>

            <form onSubmit={handleCreate} className="space-y-4">
              <div>
                <label className="block text-[11px] font-medium text-[#A1A1AA] uppercase tracking-wider mb-1.5">
                  Project Name
                </label>
                <input
                  type="text"
                  required
                  value={form.name}
                  onChange={(e) => setForm({ ...form, name: e.target.value })}
                  placeholder="e.g. Payment Gateway Service"
                  className="w-full px-3 py-2 bg-[#222225] border border-[#303033] rounded-md text-xs text-[#F5F5F5] placeholder-[#71717A] focus:outline-none focus:border-[#3B82F6] transition-colors"
                />
              </div>

              <div>
                <label className="block text-[11px] font-medium text-[#A1A1AA] uppercase tracking-wider mb-1.5">
                  Target Base URL
                </label>
                <input
                  type="url"
                  required
                  value={form.base_url}
                  onChange={(e) => setForm({ ...form, base_url: e.target.value })}
                  placeholder="http://127.0.0.1:8001"
                  className="w-full px-3 py-2 bg-[#222225] border border-[#303033] rounded-md text-xs text-[#F5F5F5] placeholder-[#71717A] font-mono focus:outline-none focus:border-[#3B82F6] transition-colors"
                />
                <p className="text-[10px] text-[#A1A1AA] mt-1">
                  Example: <code className="text-[#3B82F6]">http://127.0.0.1:8001</code> or <code className="text-[#3B82F6]">http://127.0.0.1:8002</code>
                </p>
              </div>

              <div>
                <label className="block text-[11px] font-medium text-[#A1A1AA] uppercase tracking-wider mb-1.5">
                  Description (Optional)
                </label>
                <textarea
                  value={form.description}
                  onChange={(e) => setForm({ ...form, description: e.target.value })}
                  rows={3}
                  placeholder="Brief description of the API scope and security environment..."
                  className="w-full px-3 py-2 bg-[#222225] border border-[#303033] rounded-md text-xs text-[#F5F5F5] placeholder-[#71717A] focus:outline-none focus:border-[#3B82F6] transition-colors resize-none"
                />
              </div>

              <div className="flex justify-end gap-2 pt-3 border-t border-[#303033]">
                <button
                  type="button"
                  onClick={() => setShowModal(false)}
                  className="px-3 py-1.5 bg-[#222225] hover:bg-[#28282c] border border-[#303033] text-[#A1A1AA] hover:text-[#F5F5F5] rounded-md text-xs transition-colors"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className="px-3.5 py-1.5 bg-[#3B82F6] hover:bg-blue-600 disabled:opacity-50 text-white rounded-md text-xs font-medium flex items-center gap-2 transition-colors"
                >
                  {submitting && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
                  Register Asset
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}

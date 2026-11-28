import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { dashboardAPI } from '../services/api';
import type { DashboardStats } from '../types';
import {
  Shield, FolderOpen, Activity, Bug, ScanLine, Loader2, ArrowUpRight, AlertTriangle, RefreshCw
} from 'lucide-react';
import {
  PieChart, Pie, Cell, ResponsiveContainer, Tooltip
} from 'recharts';

const SEVERITY_COLORS: Record<string, string> = {
  Critical: '#EF4444',
  High: '#F97316',
  Medium: '#EAB308',
  Low: '#22C55E',
  Info: '#A1A1AA',
};

const SEVERITY_BADGE_STYLES: Record<string, string> = {
  critical: 'bg-[#EF4444]/15 text-[#EF4444] border-[#EF4444]/30',
  high: 'bg-[#F97316]/15 text-[#F97316] border-[#F97316]/30',
  medium: 'bg-[#EAB308]/15 text-[#EAB308] border-[#EAB308]/30',
  low: 'bg-[#22C55E]/15 text-[#22C55E] border-[#22C55E]/30',
  informational: 'bg-[#A1A1AA]/15 text-[#A1A1AA] border-[#A1A1AA]/30',
};

export default function DashboardPage() {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [loading, setLoading] = useState(true);

  const fetchStats = () => {
    setLoading(true);
    dashboardAPI.stats()
      .then(setStats)
      .catch(() => {})
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    fetchStats();
  }, []);

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center py-24 space-y-3">
        <Loader2 className="h-7 w-7 animate-spin text-[#3B82F6]" />
        <span className="text-xs text-[#A1A1AA] font-mono tracking-wider uppercase">Loading Security Telemetry...</span>
      </div>
    );
  }
  if (!stats) return null;

  const hasData = stats.total_projects > 0 || stats.total_scans > 0;

  return (
    <div className="space-y-6">
      {/* Top SOC Intelligence Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-[#303033] pb-5">
        <div>
          <div className="flex items-center gap-2.5">
            <h1 className="text-xl font-semibold text-[#F5F5F5] tracking-tight">Security Intelligence Center</h1>
            <span className="px-2 py-0.5 text-[10px] font-mono font-medium rounded bg-[#222225] text-[#A1A1AA] border border-[#303033]">
              DEDUPLICATED
            </span>
          </div>
          <p className="text-xs text-[#A1A1AA] mt-1 font-normal">
            Real-time API posture monitoring, deduplicated vulnerability inventory, and compliance tracking
          </p>
        </div>
        <div className="flex items-center gap-2.5">
          <button
            onClick={fetchStats}
            title="Refresh Metrics"
            className="p-2 text-[#A1A1AA] hover:text-[#F5F5F5] bg-[#1C1C1E] hover:bg-[#222225] border border-[#303033] rounded-md transition-colors"
          >
            <RefreshCw className="h-4 w-4" />
          </button>
          <Link
            to="/scans/new"
            className="flex items-center gap-2 px-3.5 py-1.5 bg-[#3B82F6] hover:bg-blue-600 text-white rounded-md text-xs font-medium transition-colors shadow-sm"
          >
            <ScanLine className="h-3.5 w-3.5" />
            <span>Launch Security Scan</span>
          </Link>
        </div>
      </div>

      {!hasData ? (
        <div className="flex flex-col items-center justify-center py-20 bg-[#1C1C1E] border border-[#303033] rounded-lg text-center p-8">
          <div className="p-3 bg-[#222225] rounded-lg border border-[#303033] mb-4">
            <Shield className="h-10 w-10 text-[#A1A1AA]" />
          </div>
          <h2 className="text-base font-semibold text-[#F5F5F5] mb-1.5">No Monitored APIs Yet</h2>
          <p className="text-xs text-[#A1A1AA] mb-5 max-w-sm">
            Create your first API project and trigger an automated security scan to inspect vulnerabilities.
          </p>
          <Link
            to="/projects"
            className="px-4 py-2 bg-[#3B82F6] hover:bg-blue-600 text-white rounded-md text-xs font-medium transition-colors"
          >
            Create Monitored Project
          </Link>
        </div>
      ) : (
        <>
          {/* Top KPI Grid: 4 Summary Cards */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <StatCard
              icon={FolderOpen}
              label="MONITORED PROJECTS"
              value={stats.total_projects}
              sublabel="Active API assets"
              accentColor="#3B82F6"
            />
            <StatCard
              icon={Activity}
              label="TOTAL SCANS"
              value={stats.total_scans}
              sublabel="Cumulative security runs"
              accentColor="#A1A1AA"
            />
            <StatCard
              icon={ScanLine}
              label="RUNNING SCANS"
              value={stats.running_scans}
              sublabel="Active executions"
              accentColor="#22C55E"
            />
            <StatCard
              icon={Bug}
              label="UNIQUE VULNERABILITIES"
              value={stats.total_vulnerabilities}
              sublabel="Deduplicated canonical issues"
              accentColor="#EF4444"
            />
          </div>

          {/* Consolidated Unique Vulnerabilities Panel */}
          <div className="bg-[#1C1C1E] border border-[#303033] rounded-lg p-5 space-y-5">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-[#303033] pb-3.5">
              <div>
                <div className="flex items-center gap-2">
                  <Shield className="h-4 w-4 text-[#EF4444]" />
                  <h2 className="text-sm font-semibold text-[#F5F5F5] uppercase tracking-wide">
                    Consolidated Vulnerability Posture
                  </h2>
                </div>
                <p className="text-[11px] text-[#A1A1AA] mt-0.5">
                  Canonical deduplicated vulnerability findings across all evaluated API endpoints
                </p>
              </div>
              <Link
                to="/vulnerabilities"
                className="text-xs text-[#3B82F6] hover:text-blue-400 flex items-center gap-1 font-medium transition-colors self-start sm:self-auto"
              >
                <span>View Full Inventory</span>
                <ArrowUpRight className="h-3.5 w-3.5" />
              </Link>
            </div>

            {/* Severity Breakdown: 5 clean rectangular cards */}
            <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3">
              <SeverityCard label="Critical" count={stats.critical_count} color="#EF4444" />
              <SeverityCard label="High" count={stats.high_count} color="#F97316" />
              <SeverityCard label="Medium" count={stats.medium_count} color="#EAB308" />
              <SeverityCard label="Low" count={stats.low_count} color="#22C55E" />
              <SeverityCard label="Informational" count={stats.informational_count} color="#A1A1AA" />
            </div>

            {/* Distribution Chart + Unique Findings Table */}
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-5 pt-1">
              {stats.vulnerability_distribution.length > 0 && (
                <div className="bg-[#222225] border border-[#303033] rounded-lg p-4 flex flex-col justify-between">
                  <div className="flex items-center justify-between mb-2">
                    <h3 className="text-[11px] font-semibold text-[#A1A1AA] uppercase tracking-wider">
                      Severity Distribution
                    </h3>
                    <span className="text-[10px] text-[#A1A1AA] font-mono">OWASP API</span>
                  </div>
                  <div className="w-full h-[200px]">
                    <ResponsiveContainer width="100%" height="100%">
                      <PieChart>
                        <Pie
                          data={stats.vulnerability_distribution}
                          dataKey="value"
                          nameKey="name"
                          cx="50%"
                          cy="50%"
                          innerRadius={48}
                          outerRadius={72}
                          paddingAngle={3}
                          stroke="#1C1C1E"
                          strokeWidth={2}
                        >
                          {stats.vulnerability_distribution.map((entry) => (
                            <Cell key={entry.name} fill={SEVERITY_COLORS[entry.name] || '#A1A1AA'} />
                          ))}
                        </Pie>
                        <Tooltip
                          contentStyle={{
                            backgroundColor: '#1C1C1E',
                            borderColor: '#303033',
                            borderRadius: '6px',
                            color: '#F5F5F5',
                            fontSize: '11px',
                            boxShadow: 'none',
                          }}
                          itemStyle={{ color: '#F5F5F5' }}
                        />
                      </PieChart>
                    </ResponsiveContainer>
                  </div>
                  <div className="flex flex-wrap items-center justify-center gap-x-3 gap-y-1.5 pt-2 border-t border-[#303033] text-[10px] text-[#A1A1AA]">
                    {stats.vulnerability_distribution.map((item) => (
                      <div key={item.name} className="flex items-center gap-1.5 font-mono">
                        <span
                          className="h-2 w-2 rounded-full"
                          style={{ backgroundColor: SEVERITY_COLORS[item.name] || '#A1A1AA' }}
                        />
                        <span>{item.name}:</span>
                        <span className="text-[#F5F5F5] font-semibold">{item.value}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Unique Vulnerabilities Preview Table */}
              <div className={`${stats.vulnerability_distribution.length > 0 ? 'lg:col-span-2' : 'lg:col-span-3'} bg-[#222225] border border-[#303033] rounded-lg p-4`}>
                <div className="flex items-center justify-between mb-3 border-b border-[#303033] pb-2.5">
                  <h3 className="text-[11px] font-semibold text-[#A1A1AA] uppercase tracking-wider">
                    Latest Canonical Findings
                  </h3>
                  <span className="text-[10px] text-[#A1A1AA] font-mono">Deduplicated per project</span>
                </div>
                {stats.recent_vulnerabilities && stats.recent_vulnerabilities.length > 0 ? (
                  <div className="overflow-x-auto">
                    <table className="w-full text-xs">
                      <thead>
                        <tr className="text-[#A1A1AA] border-b border-[#303033] text-left text-[11px] uppercase tracking-wider">
                          <th className="py-2 px-2 font-medium">Vulnerability</th>
                          <th className="py-2 px-2 font-medium">Project</th>
                          <th className="py-2 px-2 font-medium text-center">Severity</th>
                          <th className="py-2 px-2 font-medium">Endpoint</th>
                          <th className="py-2 px-2 font-medium text-center">Hits</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-[#303033]/60">
                        {stats.recent_vulnerabilities.map((v) => (
                          <tr key={v.id} className="hover:bg-[#1C1C1E]/60 transition-colors">
                            <td className="py-2.5 px-2 max-w-[220px]">
                              <Link to={`/vulnerabilities/${v.id}`} className="font-medium text-[#F5F5F5] hover:text-[#3B82F6] transition-colors truncate block">
                                {v.name}
                              </Link>
                              <span className="text-[10px] text-[#A1A1AA] font-mono">{v.category}</span>
                            </td>
                            <td className="py-2.5 px-2 text-[#A1A1AA] truncate max-w-[120px]">{v.project_name || '—'}</td>
                            <td className="py-2.5 px-2 text-center">
                              <span className={`px-2 py-0.5 rounded text-[10px] font-mono font-semibold uppercase tracking-wider border ${SEVERITY_BADGE_STYLES[v.severity] || SEVERITY_BADGE_STYLES.informational}`}>
                                {v.severity}
                              </span>
                            </td>
                            <td className="py-2.5 px-2 font-mono text-[11px] text-[#A1A1AA] truncate max-w-[180px]">
                              <span className="text-[#F5F5F5] font-semibold">{v.endpoint_method}</span> {v.endpoint_path}
                            </td>
                            <td className="py-2.5 px-2 text-center font-mono">
                              <span className="px-1.5 py-0.5 rounded text-[10px] bg-[#3B82F6]/10 text-[#3B82F6] border border-[#3B82F6]/20 font-bold">
                                {v.detection_count}x
                              </span>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                ) : (
                  <div className="flex flex-col items-center justify-center py-10 text-[#A1A1AA]">
                    <AlertTriangle className="h-6 w-6 text-[#A1A1AA] mb-2 opacity-60" />
                    <p className="text-xs">No vulnerabilities recorded yet. Launch a scan to evaluate findings.</p>
                  </div>
                )}
              </div>
            </div>
          </div>

          {/* Project-Wise Vulnerability Inventory Table */}
          <div className="bg-[#1C1C1E] border border-[#303033] rounded-lg p-5">
            <div className="flex items-center justify-between mb-4 border-b border-[#303033] pb-3">
              <div>
                <h3 className="text-sm font-semibold text-[#F5F5F5] uppercase tracking-wide">
                  Project Security Inventory
                </h3>
                <p className="text-[11px] text-[#A1A1AA] mt-0.5">Isolated vulnerability counts and risk exposure per project</p>
              </div>
              <Link to="/projects" className="text-xs text-[#3B82F6] hover:text-blue-400 flex items-center gap-1 font-medium transition-colors">
                <span>Manage Projects</span>
                <ArrowUpRight className="h-3.5 w-3.5" />
              </Link>
            </div>
            {stats.project_stats && stats.project_stats.length > 0 ? (
              <div className="overflow-x-auto">
                <table className="w-full text-xs">
                  <thead>
                    <tr className="text-[#A1A1AA] border-b border-[#303033] text-left text-[11px] uppercase tracking-wider bg-[#222225]/40">
                      <th className="py-2.5 px-3 font-medium">Project Target</th>
                      <th className="py-2.5 px-2 font-medium text-center">Scans</th>
                      <th className="py-2.5 px-2 font-medium text-center">Unique Findings</th>
                      <th className="py-2.5 px-2 font-medium text-center text-[#EF4444]">Critical</th>
                      <th className="py-2.5 px-2 font-medium text-center text-[#F97316]">High</th>
                      <th className="py-2.5 px-2 font-medium text-center text-[#EAB308]">Medium</th>
                      <th className="py-2.5 px-2 font-medium text-center text-[#22C55E]">Low</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#303033]/60">
                    {stats.project_stats.map((ps) => (
                      <tr key={ps.project_id} className="hover:bg-[#222225]/50 transition-colors">
                        <td className="py-3 px-3">
                          <Link to={`/projects/${ps.project_id}`} className="font-medium text-[#F5F5F5] hover:text-[#3B82F6] transition-colors">
                            {ps.project_name}
                          </Link>
                          <p className="text-[11px] text-[#A1A1AA] font-mono truncate max-w-[280px] mt-0.5">{ps.base_url}</p>
                        </td>
                        <td className="py-3 px-2 text-center text-[#A1A1AA] font-mono">{ps.scans_count}</td>
                        <td className="py-3 px-2 text-center font-bold text-[#F5F5F5] font-mono">{ps.unique_vulnerabilities}</td>
                        <td className="py-3 px-2 text-center text-[#EF4444] font-mono font-semibold">{ps.critical}</td>
                        <td className="py-3 px-2 text-center text-[#F97316] font-mono font-semibold">{ps.high}</td>
                        <td className="py-3 px-2 text-center text-[#EAB308] font-mono font-semibold">{ps.medium}</td>
                        <td className="py-3 px-2 text-center text-[#22C55E] font-mono font-semibold">{ps.low}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <p className="text-xs text-[#A1A1AA] py-6 text-center">No projects configured yet.</p>
            )}
          </div>

          {/* Recent Security Assessments */}
          {stats.recent_scans.length > 0 && (
            <div className="bg-[#1C1C1E] border border-[#303033] rounded-lg p-5">
              <div className="flex items-center justify-between mb-4 border-b border-[#303033] pb-3">
                <div>
                  <h3 className="text-sm font-semibold text-[#F5F5F5] uppercase tracking-wide">
                    Recent Security Assessments
                  </h3>
                  <p className="text-[11px] text-[#A1A1AA] mt-0.5">Chronological execution history across all assessment runs</p>
                </div>
                <Link to="/scans" className="text-xs text-[#3B82F6] hover:text-blue-400 flex items-center gap-1 font-medium transition-colors">
                  <span>View All Scans</span>
                  <ArrowUpRight className="h-3.5 w-3.5" />
                </Link>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-xs">
                  <thead>
                    <tr className="text-[#A1A1AA] border-b border-[#303033] text-left text-[11px] uppercase tracking-wider bg-[#222225]/40">
                      <th className="py-2.5 px-3 font-medium">Scan Identifier</th>
                      <th className="py-2.5 px-2 font-medium">Project</th>
                      <th className="py-2.5 px-2 font-medium">Status</th>
                      <th className="py-2.5 px-2 font-medium text-center">Findings</th>
                      <th className="py-2.5 px-2 font-medium text-center">Progress</th>
                      <th className="py-2.5 px-2 font-medium">Timestamp</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#303033]/60">
                    {stats.recent_scans.map((s) => (
                      <tr key={s.id} className="hover:bg-[#222225]/50 transition-colors">
                        <td className="py-3 px-3">
                          <Link to={`/scans/${s.id}`} className="text-[#3B82F6] hover:text-blue-400 font-medium font-mono text-[11px]">
                            {s.name || 'Unnamed Scan'}
                          </Link>
                        </td>
                        <td className="py-3 px-2 text-[#A1A1AA] truncate max-w-[140px]">{s.project_name || '—'}</td>
                        <td className="py-3 px-2"><StatusBadge status={s.status} /></td>
                        <td className="py-3 px-2 text-center text-[#F5F5F5] font-mono font-bold">{s.findings_count}</td>
                        <td className="py-3 px-2 text-center text-[#A1A1AA] font-mono text-[11px]">
                          {s.completed_tests} / {s.total_tests}
                        </td>
                        <td className="py-3 px-2 text-[#A1A1AA] font-mono text-[11px]">
                          {s.started_at ? new Date(s.started_at).toLocaleString() : '—'}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}

function StatCard({
  icon: Icon,
  label,
  value,
  sublabel,
  accentColor,
}: {
  icon: any;
  label: string;
  value: number;
  sublabel: string;
  accentColor: string;
}) {
  return (
    <div className="bg-[#1C1C1E] border border-[#303033] rounded-lg p-4 relative overflow-hidden flex flex-col justify-between">
      <div className="flex items-start justify-between">
        <span className="text-[11px] font-semibold text-[#A1A1AA] tracking-wider uppercase">
          {label}
        </span>
        <div
          className="p-1.5 rounded bg-[#222225] border border-[#303033]"
          style={{ color: accentColor }}
        >
          <Icon className="h-4 w-4" />
        </div>
      </div>
      <div className="mt-3">
        <p className="text-2xl font-bold text-[#F5F5F5] font-mono tracking-tight">{value}</p>
        <p className="text-[11px] text-[#A1A1AA] mt-0.5">{sublabel}</p>
      </div>
    </div>
  );
}

function SeverityCard({ label, count, color }: { label: string; count: number; color: string }) {
  return (
    <div className="bg-[#222225] border border-[#303033] rounded-lg p-3 flex items-center gap-3">
      <div className="h-2.5 w-2.5 rounded-full shrink-0" style={{ backgroundColor: color }} />
      <div>
        <p className="text-base font-bold text-[#F5F5F5] font-mono leading-none">{count}</p>
        <p className="text-[11px] text-[#A1A1AA] mt-1">{label}</p>
      </div>
    </div>
  );
}

function StatusBadge({ status }: { status: string }) {
  const map: Record<string, string> = {
    completed: 'bg-[#22C55E]/15 text-[#22C55E] border-[#22C55E]/30',
    failed: 'bg-[#EF4444]/15 text-[#EF4444] border-[#EF4444]/30',
    cancelled: 'bg-[#EAB308]/15 text-[#EAB308] border-[#EAB308]/30',
    testing: 'bg-[#3B82F6]/15 text-[#3B82F6] border-[#3B82F6]/30',
    pending: 'bg-[#A1A1AA]/15 text-[#A1A1AA] border-[#A1A1AA]/30',
  };
  const cls = map[status] || 'bg-[#3B82F6]/15 text-[#3B82F6] border-[#3B82F6]/30';
  return (
    <span className={`px-2 py-0.5 rounded text-[10px] font-mono font-medium uppercase tracking-wider border ${cls}`}>
      {status}
    </span>
  );
}

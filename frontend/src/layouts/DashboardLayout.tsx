import { useState } from 'react';
import { NavLink, Outlet, useNavigate, useLocation } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import {
  LayoutDashboard, FolderOpen, ScanLine, Activity, Bug,
  FileText, Settings, LogOut, Shield, ChevronLeft, Menu,
  Radio, CheckCircle2
} from 'lucide-react';

interface NavItem {
  to: string;
  icon: typeof LayoutDashboard;
  label: string;
  end?: boolean;
}

interface NavGroup {
  groupLabel?: string;
  items: NavItem[];
}

const navGroups: NavGroup[] = [
  {
    groupLabel: 'MONITORING',
    items: [
      { to: '/', icon: LayoutDashboard, label: 'Dashboard', end: true },
      { to: '/projects', icon: FolderOpen, label: 'Projects' },
    ],
  },
  {
    groupLabel: 'SECURITY OPERATIONS',
    items: [
      { to: '/scans/new', icon: ScanLine, label: 'New Scan' },
      { to: '/scans', icon: Activity, label: 'Scans' },
      { to: '/vulnerabilities', icon: Bug, label: 'Vulnerabilities' },
    ],
  },
  {
    groupLabel: 'MANAGEMENT',
    items: [
      { to: '/reports', icon: FileText, label: 'Reports' },
      { to: '/settings', icon: Settings, label: 'Settings' },
    ],
  },
];

export default function DashboardLayout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [collapsed, setCollapsed] = useState(false);

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  // Derive active breadcrumb
  const getBreadcrumb = () => {
    const p = location.pathname;
    if (p === '/') return ['Security Intelligence', 'Overview'];
    if (p.startsWith('/projects/')) return ['Projects', 'Project Details'];
    if (p === '/projects') return ['Projects', 'Inventory'];
    if (p === '/scans/new') return ['Security Operations', 'New Assessment'];
    if (p.startsWith('/scans/')) return ['Security Operations', 'Scan Execution'];
    if (p === '/scans') return ['Security Operations', 'Assessments History'];
    if (p.startsWith('/vulnerabilities/')) return ['Vulnerabilities', 'Issue Details'];
    if (p === '/vulnerabilities') return ['Vulnerabilities', 'Unified Inventory'];
    if (p === '/reports') return ['Management', 'Security Reports'];
    if (p === '/settings') return ['Management', 'Platform Settings'];
    return ['Platform', 'Console'];
  };

  const breadcrumbs = getBreadcrumb();

  return (
    <div className="flex h-screen bg-[#090909] text-[#F5F5F5] overflow-hidden">
      {/* Sidebar matching SysArmor EDR reference */}
      <aside
        className={`${
          collapsed ? 'w-[68px]' : 'w-64'
        } flex flex-col shrink-0 border-r border-[#303033] bg-[#171717] transition-all duration-200 z-30 select-none`}
      >
        {/* Top Brand Header */}
        <div className="flex items-center justify-between h-16 px-4 border-b border-[#303033]">
          <div className="flex items-center gap-3 overflow-hidden">
            <div className="flex items-center justify-center w-8 h-8 rounded-lg bg-[#222225] border border-[#303033] text-[#3B82F6] shrink-0">
              <Shield className="h-4.5 w-4.5" />
            </div>
            {!collapsed && (
              <div className="min-w-0">
                <div className="flex items-center gap-1.5">
                  <h1 className="text-sm font-semibold text-[#F5F5F5] tracking-tight truncate">
                    API Security
                  </h1>
                  <span className="px-1.5 py-0.2 rounded text-[9px] font-mono font-semibold bg-[#222225] text-[#A1A1AA] border border-[#303033]">
                    SOC
                  </span>
                </div>
                <p className="text-[11px] text-[#A1A1AA] truncate">
                  EDR Assessment Console
                </p>
              </div>
            )}
          </div>
          <button
            onClick={() => setCollapsed(!collapsed)}
            className="p-1.5 rounded-md text-[#A1A1AA] hover:text-[#F5F5F5] hover:bg-[#222225] transition-colors"
            title={collapsed ? 'Expand Sidebar' : 'Collapse Sidebar'}
          >
            {collapsed ? <Menu className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
          </button>
        </div>

        {/* Navigation Groups */}
        <nav className="flex-1 py-4 px-2 space-y-5 overflow-y-auto overflow-x-hidden">
          {navGroups.map((group, gIdx) => (
            <div key={gIdx} className="space-y-1">
              {!collapsed && group.groupLabel && (
                <div className="px-3 pb-1 text-[10px] font-semibold tracking-wider text-[#71717A] uppercase font-mono">
                  {group.groupLabel}
                </div>
              )}
              {group.items.map(({ to, icon: Icon, label, end }) => (
                <NavLink
                  key={to}
                  to={to}
                  end={end}
                  title={collapsed ? label : undefined}
                  className={({ isActive }) =>
                    `group flex items-center gap-3 px-3 py-2 rounded-lg text-xs font-medium transition-all ${
                      isActive
                        ? 'bg-[#222225] text-[#F5F5F5] border border-[#303033] shadow-xs'
                        : 'text-[#A1A1AA] hover:text-[#F5F5F5] hover:bg-[#1E1E21] border border-transparent'
                    }`
                  }
                >
                  <Icon className="h-4 w-4 shrink-0 transition-colors" />
                  {!collapsed && <span className="truncate">{label}</span>}
                </NavLink>
              ))}
            </div>
          ))}
        </nav>

        {/* Bottom User Profile */}
        <div className="border-t border-[#303033] p-3 bg-[#171717]">
          {!collapsed && (
            <div className="flex items-center gap-2.5 px-2 py-1.5 mb-2 rounded-lg bg-[#1C1C1E] border border-[#303033]">
              <div className="w-7 h-7 rounded-md bg-[#222225] border border-[#303033] flex items-center justify-center text-xs font-semibold text-[#F5F5F5] shrink-0">
                {user?.username ? user.username.charAt(0).toUpperCase() : 'U'}
              </div>
              <div className="min-w-0 flex-1">
                <p className="text-xs font-medium text-[#F5F5F5] truncate">
                  {user?.username || 'Security Analyst'}
                </p>
                <p className="text-[10px] text-[#A1A1AA] truncate font-mono">
                  {user?.email || 'analyst@soc.local'}
                </p>
              </div>
              <span className="w-2 h-2 rounded-full bg-[#22C55E] shrink-0" title="Active Session" />
            </div>
          )}
          <button
            onClick={handleLogout}
            className="flex items-center justify-center gap-2 w-full px-3 py-2 text-xs font-medium text-[#A1A1AA] hover:text-[#EF4444] hover:bg-[#222225] rounded-lg transition-colors border border-transparent hover:border-[#303033]"
            title="Sign out of console"
          >
            <LogOut className="h-3.5 w-3.5 shrink-0" />
            {!collapsed && <span>Sign Out</span>}
          </button>
        </div>
      </aside>

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-w-0 bg-[#090909]">
        {/* Enterprise Top Bar / Breadcrumb Header */}
        <header className="h-14 px-6 border-b border-[#303033] bg-[#171717]/60 backdrop-blur-md flex items-center justify-between shrink-0 z-20">
          <div className="flex items-center gap-2 text-xs">
            <span className="text-[#71717A]">{breadcrumbs[0]}</span>
            <span className="text-[#303033]">/</span>
            <span className="text-[#F5F5F5] font-medium">{breadcrumbs[1]}</span>
          </div>

          <div className="flex items-center gap-3">
            {/* Live Status indicator */}
            <div className="hidden sm:flex items-center gap-2 px-2.5 py-1 rounded-md bg-[#1C1C1E] border border-[#303033] text-[11px] text-[#A1A1AA]">
              <Radio className="h-3 w-3 text-[#22C55E] animate-pulse" />
              <span className="font-mono">SOC Monitor</span>
              <span className="text-[#303033]">|</span>
              <span className="text-[#22C55E] flex items-center gap-1">
                <CheckCircle2 className="h-3 w-3" /> Live
              </span>
            </div>
            
            <div className="text-[11px] font-mono text-[#71717A] hidden md:block">
              Host: <span className="text-[#A1A1AA]">api-security.local</span>
            </div>
          </div>
        </header>

        {/* Scrollable Page View */}
        <main className="flex-1 overflow-y-auto px-6 py-6 lg:px-8">
          <div className="max-w-[1600px] mx-auto">
            <Outlet />
          </div>
        </main>
      </div>
    </div>
  );
}

import axios from 'axios';
import type {
  AuthResponse,
  LoginCredentials,
  RegisterCredentials,
  User,
  Project,
  CreateProject,
  APIEndpoint,
  Scan,
  CreateScan,
  ScanProgress,
  Vulnerability,
  Report,
  DashboardStats,
  Settings,
} from '../types';

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || '',
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor — attach JWT token
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Response interceptor — handle 401
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      const isAuthUrl =
        error.config?.url?.includes('/auth/login') ||
        error.config?.url?.includes('/auth/register');
      if (!isAuthUrl) {
        localStorage.removeItem('access_token');
        if (window.location.pathname !== '/login' && window.location.pathname !== '/register') {
          window.location.href = '/login';
        }
      }
    }
    return Promise.reject(error);
  }
);

// ─── Auth ────────────────────────────────────────────────────────────────────
export const authAPI = {
  login: async (credentials: LoginCredentials): Promise<AuthResponse> => {
    const formData = new URLSearchParams();
    formData.append('username', credentials.username);
    formData.append('password', credentials.password);
    const { data } = await api.post<AuthResponse>('/api/auth/login', formData, {
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    });
    return data;
  },

  register: async (credentials: RegisterCredentials): Promise<User> => {
    const { data } = await api.post<User>('/api/auth/register', credentials);
    return data;
  },

  me: async (): Promise<User> => {
    const { data } = await api.get<User>('/api/auth/me');
    return data;
  },
};

// ─── Projects ────────────────────────────────────────────────────────────────
export const projectsAPI = {
  list: async (): Promise<Project[]> => {
    const { data } = await api.get<any>('/api/projects');
    return Array.isArray(data) ? data : (data?.projects ?? []);
  },

  get: async (id: string): Promise<Project> => {
    const { data } = await api.get<Project>(`/api/projects/${id}`);
    return data;
  },

  create: async (project: CreateProject): Promise<Project> => {
    const { data } = await api.post<Project>('/api/projects', project);
    return data;
  },

  update: async (id: string, project: Partial<CreateProject>): Promise<Project> => {
    const { data } = await api.put<Project>(`/api/projects/${id}`, project);
    return data;
  },

  delete: async (id: string): Promise<void> => {
    await api.delete(`/api/projects/${id}`);
  },
};

// ─── Discovery ───────────────────────────────────────────────────────────────
export const discoveryAPI = {
  uploadSpec: async (projectId: string, file: File): Promise<APIEndpoint[]> => {
    const formData = new FormData();
    formData.append('file', file);
    const { data } = await api.post<any>(
      `/api/discovery/upload/${projectId}`,
      formData,
      { headers: { 'Content-Type': 'multipart/form-data' } }
    );
    return Array.isArray(data) ? data : (data?.endpoints ?? []);
  },

  discoverFromUrl: async (projectId: string, url: string): Promise<APIEndpoint[]> => {
    const { data } = await api.post<any>(`/api/discovery/url/${projectId}`, { url });
    return Array.isArray(data) ? data : (data?.endpoints ?? []);
  },
};

// ─── Endpoints ───────────────────────────────────────────────────────────────
export const endpointsAPI = {
  list: async (projectId: string): Promise<APIEndpoint[]> => {
    const { data } = await api.get<any>(`/api/projects/${projectId}/endpoints`);
    return Array.isArray(data) ? data : (data?.endpoints ?? []);
  },
};

// ─── Scans ───────────────────────────────────────────────────────────────────
export const scansAPI = {
  list: async (): Promise<Scan[]> => {
    const { data } = await api.get<any>('/api/scans');
    return Array.isArray(data) ? data : (data?.scans ?? []);
  },

  get: async (id: string): Promise<Scan> => {
    const { data } = await api.get<Scan>(`/api/scans/${id}`);
    return data;
  },

  create: async (scan: CreateScan): Promise<Scan> => {
    const { data } = await api.post<Scan>('/api/scans', scan);
    return data;
  },

  cancel: async (id: string): Promise<Scan> => {
    const { data } = await api.post<Scan>(`/api/scans/${id}/cancel`);
    return data;
  },

  delete: async (id: string): Promise<void> => {
    await api.delete(`/api/scans/${id}`);
  },

  progress: async (id: string): Promise<ScanProgress> => {
    const { data } = await api.get<ScanProgress>(`/api/scans/${id}/progress`);
    return data;
  },
};

// ─── Vulnerabilities ─────────────────────────────────────────────────────────
export const vulnerabilitiesAPI = {
  list: async (params?: {
    scan_id?: string;
    project_id?: string;
    severity?: string;
    category?: string;
    status?: string;
    skip?: number;
    limit?: number;
  }): Promise<Vulnerability[]> => {
    const { data } = await api.get<any>('/api/vulnerabilities', { params });
    return Array.isArray(data) ? data : (data?.vulnerabilities ?? []);
  },

  get: async (id: string): Promise<Vulnerability> => {
    const { data } = await api.get<Vulnerability>(`/api/vulnerabilities/${id}`);
    return data;
  },

  updateStatus: async (
    id: string,
    updates: { status?: string; verification_status?: string } | string
  ): Promise<Vulnerability> => {
    const payload = typeof updates === 'string' ? { verification_status: updates } : updates;
    const { data } = await api.put<Vulnerability>(`/api/vulnerabilities/${id}`, payload);
    return data;
  },
};

// ─── Reports ─────────────────────────────────────────────────────────────────
export const reportsAPI = {
  list: async (): Promise<Report[]> => {
    const { data } = await api.get<any>('/api/reports');
    return Array.isArray(data) ? data : (data?.reports ?? []);
  },

  get: async (id: string): Promise<Report> => {
    const { data } = await api.get<Report>(`/api/reports/${id}`);
    return data;
  },

  generate: async (scanId: string): Promise<Report> => {
    const { data } = await api.post<Report>('/api/reports', { scan_id: scanId });
    return data;
  },

  download: async (id: string): Promise<Blob> => {
    const { data } = await api.get(`/api/reports/${id}/download`, {
      responseType: 'blob',
    });
    return data;
  },
};

// ─── Dashboard ───────────────────────────────────────────────────────────────
export const dashboardAPI = {
  stats: async (): Promise<DashboardStats> => {
    const { data } = await api.get<DashboardStats>('/api/dashboard/stats');
    return data;
  },
};

// ─── Settings ────────────────────────────────────────────────────────────────
export const settingsAPI = {
  get: async (): Promise<Settings> => {
    const { data } = await api.get<Settings>('/api/settings');
    return data;
  },

  update: async (settings: Partial<Settings>): Promise<Settings> => {
    const { data } = await api.put<Settings>('/api/settings', settings);
    return data;
  },
};

export default api;

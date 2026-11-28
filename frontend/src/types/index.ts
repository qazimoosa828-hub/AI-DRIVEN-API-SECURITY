// User types
export interface User {
  id: string;
  username: string;
  email: string;
  created_at: string;
}

export interface LoginCredentials {
  username: string;
  password: string;
}

export interface RegisterCredentials {
  username: string;
  email: string;
  password: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
}

// Project types
export interface Project {
  id: string;
  name: string;
  description: string;
  base_url: string;
  specification_path: string | null;
  created_at: string;
  updated_at: string;
  endpoints_count?: number;
  scans_count?: number;
  vulnerabilities_count?: number;
}

export interface CreateProject {
  name: string;
  description?: string;
  base_url: string;
}

// Endpoint types
export interface APIEndpoint {
  id: string;
  project_id: string;
  path: string;
  method: string;
  description: string;
  parameters: Record<string, any>;
  request_schema: Record<string, any> | null;
  response_schema: Record<string, any> | null;
  authentication_required: boolean;
  created_at: string;
}

// Scan types
export type ScanStatus = 'pending' | 'initializing' | 'discovering' | 'generating_tests' | 'testing' | 'analyzing' | 'generating_report' | 'completed' | 'failed' | 'cancelled';

export interface Scan {
  id: string;
  project_id: string;
  project_name?: string;
  name: string;
  status: ScanStatus;
  started_at: string | null;
  completed_at: string | null;
  total_endpoints: number;
  total_tests: number;
  completed_tests: number;
  failed_tests: number;
  findings_count: number;
  error_message: string | null;
}

export interface CreateScan {
  project_id: string;
  name: string;
  authorization_confirmed: boolean;
  selected_categories: string[];
  request_limit: number;
  rate_limit: number;
  timeout: number;
}

export interface ScanProgress {
  scan_id: string;
  status: ScanStatus;
  total_tests: number;
  completed_tests: number;
  current_activity: string;
  findings_count: number;
}

// Vulnerability types
export type Severity = 'critical' | 'high' | 'medium' | 'low' | 'informational';
export type VerificationStatus = 'confirmed' | 'potential' | 'informational' | 'inconclusive' | 'false_positive' | 'resolved';
export type VulnerabilityLifecycleStatus = 'open' | 'confirmed' | 'fixed' | 'reopened' | 'accepted_risk' | 'false_positive';

export interface ScanDetection {
  id: string;
  scan_id: string;
  scan_name?: string;
  detected_at: string;
  evidence_summary?: string;
}

export interface Vulnerability {
  id: string;
  scan_id?: string;
  latest_scan_id?: string | null;
  project_id: string;
  project_name?: string;
  fingerprint?: string;
  endpoint_id: string | null;
  endpoint_path?: string;
  endpoint_method?: string;
  category: string;
  name: string;
  severity: Severity;
  status: VulnerabilityLifecycleStatus;
  verification_status: VerificationStatus;
  risk_score: number;
  confidence_score: number;
  detection_count: number;
  first_seen: string;
  last_seen: string;
  description: string;
  evidence_summary: string;
  impact: string;
  remediation: string;
  detections?: ScanDetection[];
  created_at: string;
  updated_at: string;
}

// Report types
export interface Report {
  id: string;
  scan_id: string;
  scan_name?: string;
  project_name?: string;
  user_id: string;
  report_path: string;
  generated_at: string;
}

// Project Stat types
export interface ProjectStat {
  project_id: string;
  project_name: string;
  base_url: string;
  scans_count: number;
  unique_vulnerabilities: number;
  critical: number;
  high: number;
  medium: number;
  low: number;
  open: number;
  fixed: number;
}

// Dashboard types
export interface DashboardStats {
  total_projects: number;
  total_scans: number;
  completed_scans: number;
  running_scans: number;
  total_vulnerabilities: number;
  critical_count: number;
  high_count: number;
  medium_count: number;
  low_count: number;
  informational_count: number;
  open_vulnerabilities: number;
  fixed_vulnerabilities: number;
  recent_scans: Scan[];
  recent_vulnerabilities?: Vulnerability[];
  vulnerability_distribution: { name: string; value: number }[];
  scan_activity: { date: string; scans: number }[];
  project_stats?: ProjectStat[];
}

// Settings types
export interface Settings {
  gemini_configured: boolean;
  gemini_model: string;
  default_request_limit: number;
  default_rate_limit: number;
  default_timeout: number;
}

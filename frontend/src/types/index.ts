export type Severity = "critical" | "high" | "medium" | "low" | "informational";

export type AnalysisStatus = "pending" | "running" | "completed" | "failed";

export type VerificationStatus = "unverified" | "verified" | "disproved" | "needs_review";

export interface Project {
  id: string;
  user_id: string;
  name: string;
  description?: string | null;
  created_at: string;
  updated_at: string;
  contract_count: number;
  analysis_count: number;
}

export interface Contract {
  id: string;
  project_id: string;
  name: string;
  storage_path: string;
  compiler_version: string;
  source_code?: string | null;
  created_at: string;
}

export interface AnalysisJob {
  id: string;
  status: string;
  progress: number;
  current_stage: string;
  error_message?: string | null;
}

export interface Analysis {
  id: string;
  project_id: string;
  contract_id: string;
  status: AnalysisStatus;
  analysis_type: string;
  error_message?: string | null;
  started_at?: string | null;
  completed_at?: string | null;
  created_at: string;
  job?: AnalysisJob | null;
}

export interface Finding {
  id: string;
  analysis_id: string;
  title: string;
  vulnerability_type: string;
  severity: Severity;
  description: string;
  file_path: string;
  line_number?: number | null;
  verification_status: VerificationStatus;
  attack_preconditions?: string | null;
  remediation_guidance?: string | null;
  historical_reference?: string | null;
  created_at: string;
}

export interface AffectedCode {
  file_path: string;
  start_line: number;
  end_line: number;
  code_snippet: string;
}

export interface HistoricalEvidenceItem {
  incident_name: string;
  similarity_score: number;
  summary: string;
  mitigation: string;
}

export interface TestExecutionInfo {
  test_framework: string;
  test_status: string;
  exploit_harness_available: boolean;
}

export interface RemediationPlan {
  suggested_diff?: string | null;
  summary: string;
}

export interface InvestigationData {
  finding: Finding;
  affected_code?: AffectedCode | null;
  explanation: string;
  historical_evidence: HistoricalEvidenceItem[];
  attack_preconditions: string[];
  related_patterns: string[];
  test_execution: TestExecutionInfo;
  remediation: RemediationPlan;
}

export interface ReportSummary {
  analysis_id: string;
  project_name: string;
  contract_name: string;
  compiler_version: string;
  status: string;
  completed_at?: string | null;
  total_findings: number;
  critical_count: number;
  high_count: number;
  medium_count: number;
  low_count: number;
  informational_count: number;
  findings: Finding[];
}


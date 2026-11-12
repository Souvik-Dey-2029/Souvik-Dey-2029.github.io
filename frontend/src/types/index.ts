export type Severity = "critical" | "high" | "medium" | "low" | "informational";

export type AnalysisStatus = "pending" | "running" | "completed" | "failed";

export type VerificationStatus = "unverified" | "verified" | "disproved" | "needs_review";

export type ReplayResultState = "REPRODUCED" | "NOT_REPRODUCED" | "INCONCLUSIVE";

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
  summary?: string | null;
  error_message?: string | null;
  started_at?: string | null;
  completed_at?: string | null;
  created_at: string;
  job?: AnalysisJob | null;
}

export interface AnalysisStatusResponse {
  analysis_id: string;
  status: string;
  progress: number;
  current_stage: string;
  findings_count: number;
  summary?: string | null;
  error_message?: string | null;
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
  line_start?: number | null;
  line_end?: number | null;
  verification_status: VerificationStatus;
  attack_preconditions?: string | null;
  remediation_guidance?: string | null;
  historical_reference?: string | null;
  detector_id?: string | null;
  analyzer?: string | null;
  affected_contract?: string | null;
  affected_function?: string | null;
  created_at: string;
}

export interface AffectedCode {
  file_path: string;
  start_line: number;
  end_line: number;
  code_snippet: string;
}

export interface PreconditionEvaluationItem {
  description: string;
  status: "verified" | "missing" | "unknown";
  evidence_type?: "DIRECT_SOURCE_EVIDENCE" | "HEURISTIC_INDICATION" | "UNKNOWN_CONDITION";
  evidence?: string | null;
}

export interface HistoricalEvidenceItem {
  incident_id?: string;
  incident_name: string;
  vulnerability_category?: string;
  match_strength?: "STRONG" | "WEAK" | "IRRELEVANT";
  similarity_score: number;
  root_cause?: string;
  attack_mechanism?: string;
  why_it_matches?: string;
  preconditions?: PreconditionEvaluationItem[];
  summary: string;
  mitigation: string;
  evidence_urls?: string[];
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
  has_relevant_incident?: boolean;
  attack_preconditions: string[];
  related_patterns: string[];
  test_execution: TestExecutionInfo;
  remediation: RemediationPlan;
}

export interface VulnerabilityExplanationResponse {
  summary: string;
  why_vulnerable: string;
  exploit_scenario: string;
  consequences: string;
  importance: string;
  referenced_lines: number[];
  is_ai_generated: boolean;
  disclaimer: string;
}

export interface FixRecommendationResponse {
  root_cause: string;
  recommended_remediation: string;
  suggested_code: string;
  explanation_of_changes: string;
  side_effects_and_compatibility: string;
  is_ai_generated: boolean;
  verification_notice: string;
}

export interface ReportExecutiveSummaryResponse {
  audit_overview: string;
  important_vulnerabilities: string[];
  major_security_risks: string[];
  exploit_replay_outcomes: string;
  recommended_next_steps: string[];
  is_ai_generated: boolean;
  disclaimer: string;
}

export interface ReportSummary {
  analysis_id: string;
  project_name: string;
  contract_name: string;
  compiler_version: string;
  status: string;
  summary?: string | null;
  completed_at?: string | null;
  total_findings: number;
  critical_count: number;
  high_count: number;
  medium_count: number;
  low_count: number;
  informational_count: number;
  findings: Finding[];
  ai_executive_summary?: ReportExecutiveSummaryResponse | null;
}

export interface ExploitIncident {
  id: string;
  incident_id: string;
  name: string;
  vulnerability_category: string;
  root_cause: string;
  affected_protocols?: string | null;
  loss_amount_usd?: string | null;
  attack_sequence?: string[] | null;
  required_preconditions?: string[] | null;
  vulnerable_code_snippet?: string | null;
  fixed_code_snippet?: string | null;
  mitigation: string;
  test_harness_template?: string | null;
  evidence_urls?: string[] | null;
  verification_status: string;
  created_at: string;
}

export interface ReplayExecution {
  id: string;
  finding_id: string;
  incident_id?: string | null;
  test_framework: string;
  status: string;
  result_state: ReplayResultState;
  execution_trace?: string | null;
  gas_used?: number | null;
  duration_ms?: number | null;
  stdout?: string | null;
  stderr?: string | null;
  error_message?: string | null;
  executed_at?: string | null;
  created_at: string;
}

export interface ReplayStatus {
  id: string;
  status: string;
  stage: string;
  progress_percent: number;
  result_state?: ReplayResultState | null;
  error_message?: string | null;
  started_at?: string | null;
  completed_at?: string | null;
}

export interface StructuredTraceStep {
  depth: number;
  call_type: string;
  caller: string;
  target: string;
  value_eth: string;
  function_name: string;
  gas_used?: number | null;
  status: string;
  revert_reason?: string | null;
  subcalls: StructuredTraceStep[];
}

export interface ReplayReport {
  id: string;
  project_id?: string | null;
  contract_name?: string | null;
  result_state: ReplayResultState;
  verdict_badge: string;
  duration_ms?: number | null;
  report: Record<string, any>;
  markdown_report: string;
}

export interface ReplayDetails extends ReplayExecution {
  project_id?: string | null;
  contract_id?: string | null;
  contract_name?: string | null;
  stage?: string;
  progress_percent?: number;
  verdict_badge?: string | null;
  deployed_contract_address?: string | null;
  deployment_transaction_hash?: string | null;
  structured_traces?: StructuredTraceStep[];
  report?: Record<string, any> | null;
  markdown_report?: string | null;
}

export interface ReplayListItem {
  id: string;
  finding_id?: string | null;
  finding_title?: string | null;
  vulnerability_type?: string | null;
  severity?: string | null;
  project_id?: string | null;
  contract_name?: string | null;
  status: string;
  stage?: string;
  progress_percent: number;
  result_state: ReplayResultState;
  verdict_badge?: string | null;
  gas_used?: number | null;
  duration_ms?: number | null;
  created_at: string;
  executed_at?: string | null;
}

export interface PatchVerificationResult {
  id: string;
  test_execution_id: string;
  vulnerable_contract_id: string;
  patched_contract_id?: string | null;
  exploit_blocked: boolean;
  legitimate_flow_preserved: boolean;
  verification_verdict: "PATCH_VERIFIED" | "PATCH_FAILED" | "REGRESSION_DETECTED" | "INCONCLUSIVE";
  summary: string;
  test_execution?: ReplayExecution | null;
  created_at: string;
}

export interface PaymentEntitlement {
  user_id: string;
  credits_remaining: number;
  demo_mode: boolean;
  unrestricted_access: boolean;
  has_active_subscription?: boolean;
  active_plans?: string[];
  unlocked_features?: string[];
}

export interface PlanFeature {
  name: string;
  included: boolean;
  description?: string | null;
}

export interface PlanDetail {
  id: string;
  name: string;
  description: string;
  price: number;
  currency: string;
  features: PlanFeature[];
  recommended: boolean;
  coming_soon: boolean;
  tier: number;
}

export interface PaymentConfig {
  client_id: string;
  currency: string;
  mode: string;
  is_live: boolean;
  payment_demo_mode?: boolean;
}

export interface DemoCheckoutResult {
  success: boolean;
  status: string;
  plan_id: string;
  plan_name: string;
  amount: string;
  currency: string;
  entitlements_unlocked: string[];
  message: string;
}


export interface PaymentTransactionSummary {
  id: string;
  paypal_order_id: string;
  paypal_capture_id?: string | null;
  plan_id?: string | null;
  amount: string;
  currency: string;
  status: string;
  created_at: string;
}

export interface UserPaymentProfile {
  user_id: string;
  unlocked_features: string[];
  active_plans: string[];
  recent_transactions: PaymentTransactionSummary[];
}


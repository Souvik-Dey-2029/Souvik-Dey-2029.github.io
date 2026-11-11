export interface GraphNodeData {
  id: string;
  type: 'contract' | 'function' | 'variable' | 'modifier' | 'vulnerability' | 'attack_step';
  label: string;
  sublabel?: string;
  contract_name?: string;
  file_path?: string;
  severity?: 'critical' | 'high' | 'medium' | 'low' | 'informational';
  line_start?: number;
  line_end?: number;
  metadata?: Record<string, string | number | boolean | string[] | undefined>;
}

export interface GraphEdgeData {
  id: string;
  source: string;
  target: string;
  type: string;
  label?: string;
  is_vulnerable?: boolean;
  metadata?: Record<string, string | number | boolean | string[] | undefined>;
}

export interface SecurityGraphResponse {
  nodes: GraphNodeData[];
  edges: GraphEdgeData[];
}

export interface AttackPathStep {
  step_number: number;
  actor: string;
  action: string;
  node_id?: string;
  is_external_call: boolean;
  state_change?: string;
  evidence_status: 'STATIC_EVIDENCE' | 'INFERRED' | 'UNKNOWN_PRECONDITION';
  description: string;
}

export interface AttackPathData {
  id: string;
  title: string;
  vulnerability_id: string;
  severity: string;
  attack_type: string;
  steps: AttackPathStep[];
  inferred: boolean;
  verified_preconditions: string[];
  missing_preconditions: string[];
}

export interface RiskScoreBreakdown {
  overall_score: number;
  risk_level: 'CRITICAL' | 'HIGH' | 'MEDIUM' | 'LOW' | 'INFORMATIONAL' | 'CLEAN';
  severity_score: number;
  confidence_score: number;
  exploitability_score: number;
  reachability_score: number;
  impact_score: number;
  rationale: string;
}

export interface PipelineStageStatus {
  stage_name: string;
  status: 'COMPLETED' | 'COMPLETED_WITH_WARNINGS' | 'RUNNING' | 'FAILED' | 'NOT_CONFIGURED' | 'SKIPPED' | 'INCONCLUSIVE';
  duration_ms: number;
  findings_count: number;
  message: string;
}

export interface FindingData {
  id: string;
  title: string;
  vulnerability_type: string;
  severity: 'critical' | 'high' | 'medium' | 'low' | 'informational';
  description: string;
  source_location?: string;
  line_start?: number;
  line_end?: number;
  evidence?: string;
  recommendation?: string;
  confidence?: number;
  contract_name?: string;
  function_name?: string;
  file_path?: string;
  detector_id?: string;
  analyzer?: string;
  risk_score?: number;
  exploitability?: number;
  economic_impact?: string;
  review_status?: 'OPEN' | 'UNDER_REVIEW' | 'FIXED_PENDING_VERIFICATION' | 'VERIFIED_FIXED' | 'ACCEPTED_RISK';
  review_notes?: string;
}

export interface VisualProjectSummary {
  id: string;
  name: string;
  status: string;
  error_message?: string | null;
  framework: string;
  total_files: number;
  total_findings: number;
  severity_counts: {
    critical: number;
    high: number;
    medium: number;
    low: number;
    informational: number;
  };
  risk_score?: RiskScoreBreakdown | null;
  pipeline_stages?: PipelineStageStatus[] | null;
  files: {
    file_name: string;
    relative_path: string;
    size_bytes: number;
  }[];
}

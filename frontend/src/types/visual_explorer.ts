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
  metadata?: Record<string, any>;
}

export interface GraphEdgeData {
  id: string;
  source: string;
  target: string;
  type: string;
  label?: string;
  is_vulnerable?: boolean;
  metadata?: Record<string, any>;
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
  review_status?: 'OPEN' | 'UNDER_REVIEW' | 'FIXED_PENDING_VERIFICATION' | 'VERIFIED_FIXED' | 'ACCEPTED_RISK';
  review_notes?: string;
}

export interface VisualProjectSummary {
  id: string;
  name: string;
  status: string;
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
  files: {
    file_name: string;
    relative_path: string;
    size_bytes: number;
  }[];
}

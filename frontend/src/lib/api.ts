import { getAuthToken } from "./supabase";
import type {
  Project,
  Contract,
  Analysis,
  Finding,
  InvestigationData,
  ReportSummary,
  Severity,
  VerificationStatus
} from "@/types";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

/**
 * Performs authenticated HTTP requests to the FastAPI backend.
 */
async function apiRequest<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const token = await getAuthToken();

  const headers: Record<string, string> = {
    ...(options.headers as Record<string, string> || {}),
  };

  // Attach Supabase JWT Bearer token if available
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  // Only set application/json if body is not FormData
  if (!(options.body instanceof FormData) && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }

  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    ...options,
    headers,
  });

  if (!response.ok) {
    let errorMessage = `HTTP Error ${response.status}: ${response.statusText}`;
    try {
      const errorJson = await response.json();
      if (errorJson.detail) {
        errorMessage = typeof errorJson.detail === "string" ? errorJson.detail : JSON.stringify(errorJson.detail);
      }
    } catch {
      // Use fallback error message
    }
    throw new Error(errorMessage);
  }

  return response.json() as Promise<T>;
}

export const api = {
  // Health
  checkHealth: async () => {
    return apiRequest<{ status: string; version: string; environment: string; database: string }>("/api/v1/health");
  },

  // Projects
  getProjects: async (): Promise<Project[]> => {
    return apiRequest<Project[]>("/api/v1/projects");
  },

  createProject: async (name: string, description?: string): Promise<Project> => {
    return apiRequest<Project>("/api/v1/projects", {
      method: "POST",
      body: JSON.stringify({ name, description }),
    });
  },

  getProject: async (projectId: string): Promise<Project> => {
    return apiRequest<Project>(`/api/v1/projects/${projectId}`);
  },

  updateProject: async (projectId: string, name?: string, description?: string): Promise<Project> => {
    return apiRequest<Project>(`/api/v1/projects/${projectId}`, {
      method: "PUT",
      body: JSON.stringify({ name, description }),
    });
  },

  deleteProject: async (projectId: string): Promise<{ message: string }> => {
    return apiRequest<{ message: string }>(`/api/v1/projects/${projectId}`, {
      method: "DELETE",
    });
  },

  // Contracts
  uploadContract: async (
    projectId: string,
    file: File,
    compilerVersion = "0.8.20"
  ): Promise<Contract> => {
    const formData = new FormData();
    formData.append("project_id", projectId);
    formData.append("compiler_version", compilerVersion);
    formData.append("file", file);

    return apiRequest<Contract>("/api/v1/contracts/upload", {
      method: "POST",
      body: formData,
    });
  },

  getContract: async (contractId: string): Promise<Contract> => {
    return apiRequest<Contract>(`/api/v1/contracts/${contractId}`);
  },

  getProjectContracts: async (projectId: string): Promise<Contract[]> => {
    return apiRequest<Contract[]>(`/api/v1/contracts/project/${projectId}`);
  },

  // Analyses
  createAnalysis: async (
    projectId: string,
    contractId: string,
    analysisType = "quick"
  ): Promise<Analysis> => {
    return apiRequest<Analysis>("/api/v1/analyses", {
      method: "POST",
      body: JSON.stringify({
        project_id: projectId,
        contract_id: contractId,
        analysis_type: analysisType,
      }),
    });
  },

  getAnalyses: async (projectId?: string): Promise<Analysis[]> => {
    const query = projectId ? `?project_id=${encodeURIComponent(projectId)}` : "";
    return apiRequest<Analysis[]>(`/api/v1/analyses${query}`);
  },

  getAnalysisStatus: async (analysisId: string) => {
    return apiRequest<{
      analysis_id: string;
      status: string;
      progress: number;
      current_stage: string;
      findings_count: number;
      error_message?: string | null;
    }>(`/api/v1/analyses/${analysisId}/status`);
  },

  // Findings
  getFindings: async (params?: {
    projectId?: string;
    analysisId?: string;
    severity?: Severity;
    verificationStatus?: VerificationStatus;
  }): Promise<Finding[]> => {
    const searchParams = new URLSearchParams();
    if (params?.projectId) searchParams.set("project_id", params.projectId);
    if (params?.analysisId) searchParams.set("analysis_id", params.analysisId);
    if (params?.severity) searchParams.set("severity", params.severity);
    if (params?.verificationStatus) searchParams.set("verification_status", params.verificationStatus);

    const query = searchParams.toString() ? `?${searchParams.toString()}` : "";
    return apiRequest<Finding[]>(`/api/v1/findings${query}`);
  },

  getFinding: async (findingId: string): Promise<Finding> => {
    return apiRequest<Finding>(`/api/v1/findings/${findingId}`);
  },

  updateFindingStatus: async (findingId: string, status: VerificationStatus): Promise<Finding> => {
    return apiRequest<Finding>(`/api/v1/findings/${findingId}/status`, {
      method: "PATCH",
      body: JSON.stringify({ verification_status: status }),
    });
  },

  // Investigations
  getInvestigation: async (findingId: string): Promise<InvestigationData> => {
    return apiRequest<InvestigationData>(`/api/v1/investigations/${findingId}`);
  },

  // Reports
  getReport: async (analysisId: string): Promise<ReportSummary> => {
    return apiRequest<ReportSummary>(`/api/v1/reports/${analysisId}`);
  },
};


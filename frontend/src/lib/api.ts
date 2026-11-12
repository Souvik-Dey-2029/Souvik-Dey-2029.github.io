import { getValidAccessToken, clearAuthSession, getSupabase } from "./supabase";
import type {
  Project,
  Contract,
  Analysis,
  AnalysisStatusResponse,
  Finding,
  InvestigationData,
  ReportSummary,
  Severity,
  VerificationStatus,
  ExploitIncident,
  ReplayExecution,
  ReplayListItem,
  ReplayStatus,
  ReplayDetails,
  ReplayReport,
  StructuredTraceStep,
  PatchVerificationResult,
  PaymentEntitlement,
  VulnerabilityExplanationResponse,
  FixRecommendationResponse,
  ReportExecutiveSummaryResponse
} from "@/types";

// In production on Vercel or browser environment, use same-origin relative paths (`/api/v1/...`)
// when NEXT_PUBLIC_API_URL is unset, empty, or mistakenly set to localhost while running on a remote host.
function resolveApiBaseUrl(): string {
  const envUrl = (process.env.NEXT_PUBLIC_API_URL || "").trim().replace(/\/+$/, "");
  if (typeof window !== "undefined") {
    // If the browser is on a remote domain (e.g. vercel.app) but envUrl points to localhost,
    // ignore the localhost setting and use relative requests to avoid mixed-content / unreachable errors.
    const isRemote = window.location.hostname !== "localhost" && window.location.hostname !== "127.0.0.1";
    if (isRemote && (!envUrl || envUrl.includes("localhost") || envUrl.includes("127.0.0.1"))) {
      return "";
    }
  }
  return envUrl;
}

const API_BASE_URL = resolveApiBaseUrl();

/**
 * Performs authenticated HTTP requests to the FastAPI backend.
 * Compatible with both relative same-origin calls on Vercel and absolute URLs in development.
 */
async function apiRequest<T>(
  endpoint: string,
  options: RequestInit = {},
  isRetry: boolean = false
): Promise<T> {
  const token = await getValidAccessToken();

  const headers: Record<string, string> = {
    ...((options.headers as Record<string, string>) || {}),
  };

  // Attach Supabase JWT Bearer token if available; otherwise use public demo bearer token
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  } else if (process.env.NEXT_PUBLIC_DEMO_MODE !== "false") {
    headers["Authorization"] = "Bearer demo_public_bearer_token";
  }

  // Only set application/json if body is not FormData
  if (!(options.body instanceof FormData) && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }

  const url = `${API_BASE_URL}${endpoint}`;
  let response: Response;
  try {
    response = await fetch(url, {
      ...options,
      headers,
    });
  } catch (networkErr: unknown) {
    const err = networkErr as Error;
    const isFetchFailure =
      err.name === "TypeError" ||
      err.message?.toLowerCase().includes("fetch") ||
      err.message?.toLowerCase().includes("network");

    if (isFetchFailure) {
      throw new Error(
        `Unable to reach ExploitReplay API service (${url || endpoint}). ` +
        `The backend service may be initializing, cold-starting, or unreachable due to network restrictions. ` +
        `Please verify your connection and try again in a few moments.`
      );
    }
    throw err;
  }

  // Handle 401 Unauthorized responses with single retry after refreshing token
  if (response.status === 401 && !isRetry) {
    if (process.env.NEXT_PUBLIC_DEMO_MODE !== "false") {
      // In public demo mode, retry with demo bearer token and never redirect to login
      return apiRequest<T>(endpoint, {
        ...options,
        headers: {
          ...headers,
          Authorization: "Bearer demo_public_bearer_token",
        },
      }, true);
    }
    const supabase = getSupabase();
    if (supabase) {
      try {
        const { data: refreshData, error: refreshError } = await supabase.auth.refreshSession();
        if (!refreshError && refreshData?.session?.access_token) {
          return apiRequest<T>(endpoint, options, true);
        }
      } catch {
        // Refresh failed
      }
    }

    // If session could not be refreshed and request returned 401, session is invalid
    if (typeof window !== "undefined") {
      await clearAuthSession();
      const path = window.location.pathname;
      if (!["/", "/login", "/register", "/forgot-password"].includes(path)) {
        window.location.href = `/login?redirect=${encodeURIComponent(path + window.location.search)}`;
      }
    }
  }

  if (!response.ok) {
    let errorMessage = `HTTP Error ${response.status}: ${response.statusText}`;
    try {
      const errorJson = await response.json();
      if (errorJson.detail) {
        errorMessage =
          typeof errorJson.detail === "string"
            ? errorJson.detail
            : JSON.stringify(errorJson.detail);
      } else if (errorJson.error) {
        errorMessage = `${errorJson.error}: ${errorJson.detail || ""}`;
      }
    } catch {
      try {
        const text = await response.text();
        if (text.includes("FUNCTION_INVOCATION_FAILED")) {
          errorMessage = "FastAPI backend function initialization failed on Vercel. Check backend environment variables.";
        }
      } catch {
        // Use fallback error message
      }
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

  getAnalysisStatus: async (analysisId: string): Promise<AnalysisStatusResponse> => {
    return apiRequest<AnalysisStatusResponse>(`/api/v1/analyses/${analysisId}/status`);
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

  // Gemini AI Features (Optional Security Intelligence Assistant)
  explainFindingWithAi: async (findingId: string): Promise<VulnerabilityExplanationResponse> => {
    return apiRequest<VulnerabilityExplanationResponse>(`/api/v1/investigations/${findingId}/ai-explain`, {
      method: "POST",
    });
  },

  recommendFixWithAi: async (findingId: string): Promise<FixRecommendationResponse> => {
    return apiRequest<FixRecommendationResponse>(`/api/v1/investigations/${findingId}/ai-fix`, {
      method: "POST",
    });
  },

  // Reports
  getReport: async (analysisId: string, includeAiSummary = false): Promise<ReportSummary> => {
    const query = includeAiSummary ? "?include_ai_summary=true" : "";
    return apiRequest<ReportSummary>(`/api/v1/reports/${analysisId}${query}`);
  },

  generateReportAiSummary: async (analysisId: string): Promise<ReportExecutiveSummaryResponse> => {
    return apiRequest<ReportExecutiveSummaryResponse>(`/api/v1/reports/${analysisId}/ai-summary`, {
      method: "POST",
    });
  },

  // Historical Exploit Incidents Corpus
  getIncidents: async (category?: string): Promise<ExploitIncident[]> => {
    const query = category ? `?category=${encodeURIComponent(category)}` : "";
    return apiRequest<ExploitIncident[]>(`/api/v1/incidents${query}`);
  },

  getIncident: async (incidentId: string): Promise<ExploitIncident> => {
    return apiRequest<ExploitIncident>(`/api/v1/incidents/${incidentId}`);
  },

  retrieveIncidents: async (query: string, category?: string, limit = 5) => {
    return apiRequest<{
      matches: Array<{
        incident: ExploitIncident;
        relevance_score: number;
        matched_preconditions: string[];
        applicable_mechanisms: string[];
        explanation: string;
      }>;
      total_evaluated: number;
    }>("/api/v1/incidents/retrieve", {
      method: "POST",
      body: JSON.stringify({ query, vulnerability_category: category, limit }),
    });
  },

  // Controlled Sandbox Replay
  executeReplay: async (
    findingId: string,
    incidentId?: string,
    customHarness?: string
  ): Promise<ReplayExecution> => {
    return apiRequest<ReplayExecution>("/api/v1/replays/execute", {
      method: "POST",
      body: JSON.stringify({
        finding_id: findingId,
        incident_id: incidentId,
        custom_harness: customHarness,
      }),
    });
  },

  getReplay: async (executionId: string): Promise<ReplayExecution> => {
    return apiRequest<ReplayExecution>(`/api/v1/replays/${executionId}`);
  },

  // Dynamic EVM Replay (Anvil + Foundry)
  getReplays: async (): Promise<ReplayListItem[]> => {
    return apiRequest<ReplayListItem[]>("/api/v1/replays");
  },

  createReplay: async (params: {
    findingId?: string;
    contractId?: string;
    projectId?: string;
    incidentId?: string;
    customHarness?: string;
    compilerVersion?: string;
  }): Promise<ReplayStatus> => {
    return apiRequest<ReplayStatus>("/api/v1/replays", {
      method: "POST",
      body: JSON.stringify({
        finding_id: params.findingId,
        contract_id: params.contractId,
        project_id: params.projectId,
        incident_id: params.incidentId,
        custom_harness: params.customHarness,
        compiler_version: params.compilerVersion,
      }),
    });
  },

  getReplayStatus: async (executionId: string): Promise<ReplayStatus> => {
    return apiRequest<ReplayStatus>(`/api/v1/replays/${executionId}/status`);
  },

  getReplayTraces: async (executionId: string): Promise<{
    id: string;
    execution_trace?: string | null;
    structured_traces: StructuredTraceStep[];
    raw_stdout?: string | null;
    raw_stderr?: string | null;
  }> => {
    return apiRequest(`/api/v1/replays/${executionId}/traces`);
  },

  getReplayReport: async (executionId: string): Promise<ReplayReport> => {
    return apiRequest<ReplayReport>(`/api/v1/replays/${executionId}/report`);
  },

  getReplayDetails: async (executionId: string): Promise<ReplayDetails> => {
    return apiRequest<ReplayDetails>(`/api/v1/replays/${executionId}`);
  },

  cancelReplay: async (executionId: string): Promise<{ id: string; cancelled: boolean; message: string }> => {
    return apiRequest(`/api/v1/replays/${executionId}/cancel`, { method: "POST" });
  },

  // Comparative Patch Verification
  verifyPatch: async (
    findingId: string,
    patchedSourceCode: string,
    incidentId?: string
  ): Promise<PatchVerificationResult> => {
    return apiRequest<PatchVerificationResult>("/api/v1/replays/patch-verify", {
      method: "POST",
      body: JSON.stringify({
        finding_id: findingId,
        patched_source_code: patchedSourceCode,
        incident_id: incidentId,
      }),
    });
  },

  // PayPal Payments & Entitlements
  getPaymentConfig: async (): Promise<{ client_id: string; currency: string; mode: string; is_live: boolean; payment_demo_mode?: boolean }> => {
    return apiRequest<{ client_id: string; currency: string; mode: string; is_live: boolean; payment_demo_mode?: boolean }>("/api/v1/payments/config");
  },

  getPlansCatalog: async (): Promise<{ plans: any[]; currency: string }> => {
    return apiRequest<{ plans: any[]; currency: string }>("/api/v1/payments/plans");
  },

  createPaymentOrder: async (planId = "advanced_investigation", credits = 1) => {
    return apiRequest<{
      order_id: string;
      approval_url?: string;
      status: string;
      amount: string;
      currency: string;
      plan_id: string;
    }>("/api/v1/payments/create-order", {
      method: "POST",
      body: JSON.stringify({ plan_id: planId, plan_type: planId, credits }),
    });
  },

  capturePaymentOrder: async (orderId: string) => {
    return apiRequest<{
      transaction_id: string;
      paypal_order_id: string;
      paypal_capture_id?: string;
      status: string;
      plan_id: string;
      amount: string;
      currency: string;
      entitlements_unlocked: string[];
      user_id: string;
    }>("/api/v1/payments/capture-order", {
      method: "POST",
      body: JSON.stringify({ order_id: orderId }),
    });
  },

  executeDemoCheckout: async (planId: string) => {
    return apiRequest<{
      success: boolean;
      status: string;
      plan_id: string;
      plan_name: string;
      amount: string;
      currency: string;
      entitlements_unlocked: string[];
      message: string;
    }>("/api/v1/payments/demo-checkout", {
      method: "POST",
      body: JSON.stringify({ plan_id: planId }),
    });
  },

  getTransactions: async (): Promise<any[]> => {
    return apiRequest<any[]>("/api/v1/payments/transactions");
  },

  getMyPaymentProfile: async (): Promise<any> => {
    return apiRequest<any>("/api/v1/payments/me");
  },

  getEntitlements: async (): Promise<PaymentEntitlement> => {
    return apiRequest<PaymentEntitlement>("/api/v1/payments/entitlements");
  },
};

// Named exports for convenient direct destructuring
export const {
  checkHealth,
  getProjects,
  createProject,
  getProject,
  updateProject,
  deleteProject,
  uploadContract,
  getContract,
  getProjectContracts,
  createAnalysis,
  getAnalyses,
  getAnalysisStatus,
  getFindings,
  getFinding,
  updateFindingStatus,
  getInvestigation,
  explainFindingWithAi,
  recommendFixWithAi,
  getReport,
  generateReportAiSummary,
  getIncidents,
  getIncident,
  retrieveIncidents,
  executeReplay,
  getReplay,
  getReplays,
  createReplay,
  getReplayStatus,
  getReplayTraces,
  getReplayReport,
  getReplayDetails,
  cancelReplay,
  verifyPatch,
  getPaymentConfig,
  getPlansCatalog,
  createPaymentOrder,
  capturePaymentOrder,
  executeDemoCheckout,
  getTransactions,
  getMyPaymentProfile,
  getEntitlements,
} = api;

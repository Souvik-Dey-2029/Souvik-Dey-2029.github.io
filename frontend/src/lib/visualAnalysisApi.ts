import { getValidAccessToken, clearAuthSession, getSupabase } from './supabase';
import {
  SecurityGraphResponse,
  VisualProjectSummary,
  FindingData,
  AttackPathData,
} from '@/types/visual_explorer';

function resolveApiBaseUrl(): string {
  const envUrl = (process.env.NEXT_PUBLIC_API_URL || '').trim().replace(/\/+$/, '');
  if (typeof window !== 'undefined') {
    const isRemote = window.location.hostname !== 'localhost' && window.location.hostname !== '127.0.0.1';
    if (isRemote && (!envUrl || envUrl.includes('localhost') || envUrl.includes('127.0.0.1'))) {
      return '';
    }
  }
  return envUrl;
}

const API_BASE_URL = resolveApiBaseUrl();

/**
 * Standard visual analysis API request handler that shares the central
 * authentication token, error formatting, and token refresh capabilities.
 */
async function visualApiRequest<T>(
  endpoint: string,
  options: RequestInit = {},
  isRetry: boolean = false
): Promise<T> {
  let token: string | null = null;
  try {
    token = await getValidAccessToken();
  } catch {
    // If not logged in, proceed without token (FastAPI dev bypass will apply in local dev)
  }

  const headers: Record<string, string> = {
    ...((options.headers as Record<string, string>) || {}),
  };

  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  } else if (process.env.NEXT_PUBLIC_DEMO_MODE !== 'false') {
    headers['Authorization'] = 'Bearer demo_public_bearer_token';
  }

  // Set Content-Type only if body is not FormData
  if (!(options.body instanceof FormData) && !headers['Content-Type']) {
    headers['Content-Type'] = 'application/json';
  }

  const url = `${API_BASE_URL}${endpoint}`;

  let response: Response;
  try {
    response = await fetch(url, {
      ...options,
      headers,
    });
  } catch {
    const isLocal = !API_BASE_URL || API_BASE_URL.includes('localhost') || API_BASE_URL.includes('127.0.0.1');
    const msg = isLocal
      ? `Cannot connect to ExploitReplay backend at ${API_BASE_URL || 'http://localhost:8000'}. Please ensure the backend server is running.`
      : `Network error connecting to security engine. Please check your internet connection or retry.`;
    throw new Error(msg);
  }

  // Handle 401 Unauthorized with token refresh retry
  if (response.status === 401 && !isRetry) {
    if (process.env.NEXT_PUBLIC_DEMO_MODE !== 'false') {
      return visualApiRequest<T>(endpoint, {
        ...options,
        headers: {
          ...headers,
          Authorization: 'Bearer demo_public_bearer_token',
        },
      }, true);
    }
    const supabase = getSupabase();
    if (supabase) {
      try {
        const { data: refreshData, error: refreshError } = await supabase.auth.refreshSession();
        if (!refreshError && refreshData?.session?.access_token) {
          return visualApiRequest<T>(endpoint, options, true);
        }
      } catch {
        // Refresh failed
      }
    }

    if (typeof window !== 'undefined') {
      await clearAuthSession();
      const path = window.location.pathname;
      if (!['/', '/login', '/register', '/forgot-password'].includes(path)) {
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
          typeof errorJson.detail === 'string'
            ? errorJson.detail
            : JSON.stringify(errorJson.detail);
      }
    } catch {
      // Fallback message
    }
    throw new Error(errorMessage);
  }

  return response.json() as Promise<T>;
}

export async function createVisualProject(
  name: string,
  description?: string
): Promise<{ id: string; name: string }> {
  return visualApiRequest<{ id: string; name: string }>('/api/v1/visual-analysis/projects', {
    method: 'POST',
    body: JSON.stringify({ name, description }),
  });
}

export interface VisualUploadResponse { uploaded_files?: number; message?: string; }
export interface VisualAnalysisStartResponse { status?: string; message?: string; }
export interface VisualFindingStatusResponse { id: string; review_status?: string; status?: string; }

export async function uploadProjectZip(projectId: string, file: File): Promise<VisualUploadResponse> {
  const formData = new FormData();
  formData.append('file', file);

  return visualApiRequest<VisualUploadResponse>(`/api/v1/visual-analysis/projects/${projectId}/upload-zip`, {
    method: 'POST',
    body: formData,
  });
}

export async function submitSourceFiles(
  projectId: string,
  files: { file_name: string; relative_path?: string; source_code: string }[]
): Promise<VisualUploadResponse> {
  return visualApiRequest<VisualUploadResponse>(`/api/v1/visual-analysis/projects/${projectId}/sources`, {
    method: 'POST',
    body: JSON.stringify({ files }),
  });
}

export async function triggerVisualAnalysis(projectId: string): Promise<VisualAnalysisStartResponse> {
  return visualApiRequest<VisualAnalysisStartResponse>(`/api/v1/visual-analysis/projects/${projectId}/analyze`, {
    method: 'POST',
  });
}

export async function getProjectSummary(projectId: string): Promise<VisualProjectSummary> {
  return visualApiRequest<VisualProjectSummary>(`/api/v1/visual-analysis/projects/${projectId}`);
}

export async function getProjectGraph(projectId: string): Promise<SecurityGraphResponse> {
  return visualApiRequest<SecurityGraphResponse>(`/api/v1/visual-analysis/projects/${projectId}/graph`);
}

export async function getProjectFindings(projectId: string): Promise<FindingData[]> {
  return visualApiRequest<FindingData[]>(`/api/v1/visual-analysis/projects/${projectId}/findings`);
}

export async function getProjectAttackPaths(projectId: string): Promise<AttackPathData[]> {
  return visualApiRequest<AttackPathData[]>(`/api/v1/visual-analysis/projects/${projectId}/attack-paths`);
}

export async function getProjectSourceFile(projectId: string, filePath: string): Promise<{
  file_name: string;
  relative_path: string;
  source_code: string;
  size_bytes: number;
  solidity_version: string;
}> {
  const encPath = encodeURIComponent(filePath);
  return visualApiRequest<{
    file_name: string;
    relative_path: string;
    source_code: string;
    size_bytes: number;
    solidity_version: string;
  }>(`/api/v1/visual-analysis/projects/${projectId}/source-file?file_path=${encPath}`);
}

export async function updateFindingStatus(
  findingId: string,
  status: string,
  notes?: string
): Promise<VisualFindingStatusResponse> {
  return visualApiRequest<VisualFindingStatusResponse>(`/api/v1/visual-analysis/findings/${findingId}/status`, {
    method: 'PATCH',
    body: JSON.stringify({ status, notes }),
  });
}

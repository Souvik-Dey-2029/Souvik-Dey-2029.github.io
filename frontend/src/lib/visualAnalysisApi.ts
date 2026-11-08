import { SecurityGraphResponse, VisualProjectSummary, FindingData, AttackPathData } from '@/types/visual_explorer';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export async function createVisualProject(name: string, description?: string): Promise<{ id: string; name: string }> {
  const res = await fetch(`${API_BASE_URL}/api/v1/visual-analysis/projects`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ name, description }),
  });
  if (!res.ok) throw new Error('Failed to create visual analysis project');
  return res.json();
}

export async function uploadProjectZip(projectId: string, file: File): Promise<any> {
  const formData = new FormData();
  formData.append('file', file);

  const res = await fetch(`${API_BASE_URL}/api/v1/visual-analysis/projects/${projectId}/upload-zip`, {
    method: 'POST',
    body: formData,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || 'Failed to upload project ZIP');
  }
  return res.json();
}

export async function submitSourceFiles(
  projectId: string,
  files: { file_name: string; relative_path?: string; source_code: string }[]
): Promise<any> {
  const res = await fetch(`${API_BASE_URL}/api/v1/visual-analysis/projects/${projectId}/sources`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ files }),
  });
  if (!res.ok) throw new Error('Failed to submit source files');
  return res.json();
}

export async function triggerVisualAnalysis(projectId: string): Promise<any> {
  const res = await fetch(`${API_BASE_URL}/api/v1/visual-analysis/projects/${projectId}/analyze`, {
    method: 'POST',
  });
  if (!res.ok) throw new Error('Failed to execute visual analysis');
  return res.json();
}

export async function getProjectSummary(projectId: string): Promise<VisualProjectSummary> {
  const res = await fetch(`${API_BASE_URL}/api/v1/visual-analysis/projects/${projectId}`);
  if (!res.ok) throw new Error('Failed to load project summary');
  return res.json();
}

export async function getProjectGraph(projectId: string): Promise<SecurityGraphResponse> {
  const res = await fetch(`${API_BASE_URL}/api/v1/visual-analysis/projects/${projectId}/graph`);
  if (!res.ok) throw new Error('Failed to load project security graph');
  return res.json();
}

export async function getProjectFindings(projectId: string): Promise<FindingData[]> {
  const res = await fetch(`${API_BASE_URL}/api/v1/visual-analysis/projects/${projectId}/findings`);
  if (!res.ok) throw new Error('Failed to load project findings');
  return res.json();
}

export async function getProjectAttackPaths(projectId: string): Promise<AttackPathData[]> {
  const res = await fetch(`${API_BASE_URL}/api/v1/visual-analysis/projects/${projectId}/attack-paths`);
  if (!res.ok) throw new Error('Failed to load attack paths');
  return res.json();
}

export async function updateFindingStatus(findingId: string, status: string, notes?: string): Promise<any> {
  const res = await fetch(`${API_BASE_URL}/api/v1/visual-analysis/findings/${findingId}/status`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ status, notes }),
  });
  if (!res.ok) throw new Error('Failed to update review status');
  return res.json();
}

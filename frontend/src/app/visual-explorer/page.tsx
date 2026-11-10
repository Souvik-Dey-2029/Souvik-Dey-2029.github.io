'use client';

import React, { useState, useEffect, Suspense } from 'react';
import { useSearchParams } from 'next/navigation';
import { AppShell } from '@/components/layout/AppShell';
import {
  ShieldAlert,
  Network,
  GitPullRequest,
  RefreshCw,
  Plus,
  Maximize2,
  Minimize2,
  FileCode,
  ArrowRight,
  ArrowLeft,
  ChevronLeft,
  ChevronRight,
  Sparkles,
  Layers,
  Code2,
  Activity,
  Gauge,
  Terminal,
  CheckCircle2,
  AlertTriangle,
} from 'lucide-react';

import SecurityGraphView from '@/components/visual_explorer/SecurityGraphView';
import VulnerabilityInspector from '@/components/visual_explorer/VulnerabilityInspector';
import ProjectUploadModal from '@/components/visual_explorer/ProjectUploadModal';
import ProjectExplorerTree from '@/components/visual_explorer/ProjectExplorerTree';
import WorkspaceTopBar from '@/components/visual_explorer/WorkspaceTopBar';
import ContextualInspector from '@/components/visual_explorer/ContextualInspector';
import SourceCodeViewer from '@/components/visual_explorer/SourceCodeViewer';

import {
  getProjectSummary,
  getProjectGraph,
  getProjectFindings,
  getProjectAttackPaths,
  getProjectSourceFile,
  triggerVisualAnalysis,
} from '@/lib/visualAnalysisApi';
import {
  VisualProjectSummary,
  GraphNodeData,
  GraphEdgeData,
  FindingData,
  AttackPathData,
} from '@/types/visual_explorer';

function VisualExplorerContent() {
  const searchParams = useSearchParams();
  const initialProjectId = searchParams.get('project_id');

  const [projectId, setProjectId] = useState<string | null>(() => {
    if (initialProjectId) return initialProjectId;
    if (typeof window !== 'undefined') {
      return localStorage.getItem('exploitreplay_last_visual_project_id');
    }
    return null;
  });
  const [summary, setSummary] = useState<VisualProjectSummary | null>(null);
  const [graphNodes, setGraphNodes] = useState<GraphNodeData[]>([]);
  const [graphEdges, setGraphEdges] = useState<GraphEdgeData[]>([]);
  const [findings, setFindings] = useState<FindingData[]>([]);
  const [attackPaths, setAttackPaths] = useState<AttackPathData[]>([]);

  // Workspace layout and view states
  const [activeCenterView, setActiveCenterView] = useState<'graph' | 'attack_paths' | 'source_viewer' | 'telemetry'>('graph');
  const [selectedNode, setSelectedNode] = useState<GraphNodeData | null>(null);
  const [selectedFinding, setSelectedFinding] = useState<FindingData | null>(null);
  const [selectedFilePath, setSelectedFilePath] = useState<string | null>(null);
  const [activeSourceCode, setActiveSourceCode] = useState<string | null>(null);
  const [highlightLine, setHighlightLine] = useState<number | undefined>(undefined);

  // Panels visibility
  const [isLeftPanelOpen, setIsLeftPanelOpen] = useState(true);
  const [isRightPanelOpen, setIsRightPanelOpen] = useState(true);
  const [isFullscreen, setIsFullscreen] = useState(false);
  const [isUploadModalOpen, setIsUploadModalOpen] = useState(false);
  const [filterLayer, setFilterLayer] = useState<'all' | 'contracts' | 'vulnerabilities' | 'critical'>('all');
  const [loading, setLoading] = useState(false);
  const [isAnalyzing, setIsAnalyzing] = useState(false);

  // Load project data with resilient degradation
  const loadProjectData = async (id: string) => {
    setLoading(true);
    try {
      const sum = await getProjectSummary(id);
      setSummary(sum);

      let graph: { nodes: GraphNodeData[]; edges: GraphEdgeData[] } = { nodes: [], edges: [] };
      let fList: FindingData[] = [];
      let aPaths: AttackPathData[] = [];

      try {
        graph = await getProjectGraph(id);
      } catch (e) {
        console.warn('Project graph not yet generated for:', id);
      }

      try {
        fList = await getProjectFindings(id);
      } catch (e) {
        console.warn('Project findings not yet generated for:', id);
      }

      try {
        aPaths = await getProjectAttackPaths(id);
      } catch (e) {
        console.warn('Project attack paths not yet generated for:', id);
      }

      setGraphNodes(graph.nodes || []);
      setGraphEdges(graph.edges || []);
      setFindings(fList || []);
      setAttackPaths(aPaths || []);

      if (fList && fList.length > 0) {
        setSelectedFinding(fList[0]);
      } else {
        setSelectedFinding(null);
      }
    } catch (err) {
      console.error('Failed to load project details:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleTriggerAnalysis = async () => {
    if (!projectId) return;
    setIsAnalyzing(true);
    try {
      await triggerVisualAnalysis(projectId);
      await loadProjectData(projectId);
    } catch (err) {
      console.error('Analysis execution failed:', err);
    } finally {
      setIsAnalyzing(false);
    }
  };

  useEffect(() => {
    if (projectId) {
      if (typeof window !== 'undefined') {
        localStorage.setItem('exploitreplay_last_visual_project_id', projectId);
      }
      loadProjectData(projectId);
    }
  }, [projectId]);

  // Handle node selection in the graph
  const handleSelectNode = (node: GraphNodeData) => {
    setSelectedNode(node);
    if (node.type === 'vulnerability') {
      const matched = findings.find((f) => f.id === node.metadata?.finding_id);
      if (matched) {
        setSelectedFinding(matched);
      }
    } else {
      setSelectedFinding(null);
    }
    setIsRightPanelOpen(true);
  };

  // Select file from explorer via authenticated dedicated endpoint
  const handleSelectFile = async (filePath: string) => {
    setSelectedFilePath(filePath);
    if (!projectId) return;
    try {
      const fileData = await getProjectSourceFile(projectId, filePath);
      setActiveSourceCode(fileData.source_code || '');
      setHighlightLine(undefined);
      setActiveCenterView('source_viewer');
    } catch (err) {
      console.error('Failed to load source code:', err);
    }
  };

  // Inspect source code from finding or node via authenticated dedicated endpoint
  const handleViewSourceCode = async (filePath: string, line?: number) => {
    setSelectedFilePath(filePath);
    if (!projectId) return;
    try {
      const fileData = await getProjectSourceFile(projectId, filePath);
      setActiveSourceCode(fileData.source_code || '');
      setHighlightLine(line);
      setActiveCenterView('source_viewer');
    } catch (err) {
      console.error('Failed to load source code:', err);
    }
  };

  // Calculate findings per file
  const findingCountByFile: Record<string, number> = {};
  findings.forEach((f) => {
    if (f.file_path) {
      findingCountByFile[f.file_path] = (findingCountByFile[f.file_path] || 0) + 1;
    }
  });

  // Step-by-step finding navigation
  const currentFindingIdx = selectedFinding ? findings.findIndex((f) => f.id === selectedFinding.id) : -1;
  const handleNextFinding = () => {
    if (currentFindingIdx < findings.length - 1) {
      const nextF = findings[currentFindingIdx + 1];
      setSelectedFinding(nextF);
      const matchNode = graphNodes.find((n) => n.id === `vuln_${nextF.id}` || n.metadata?.finding_id === nextF.id);
      if (matchNode) setSelectedNode(matchNode);
    }
  };
  const handlePrevFinding = () => {
    if (currentFindingIdx > 0) {
      const prevF = findings[currentFindingIdx - 1];
      setSelectedFinding(prevF);
      const matchNode = graphNodes.find((n) => n.id === `vuln_${prevF.id}` || n.metadata?.finding_id === prevF.id);
      if (matchNode) setSelectedNode(matchNode);
    }
  };

  return (
    <AppShell fullWidth noPadding>
      <div
        className={`flex flex-col w-full bg-er-bg text-er-text ${
          isFullscreen ? 'fixed inset-0 z-50 h-screen' : 'h-[calc(100vh-3.5rem)]'
        }`}
      >
        {/* Workspace Top Context Bar */}
        <WorkspaceTopBar
          summary={summary}
          onNewIngestion={() => setIsUploadModalOpen(true)}
          onRefresh={() => projectId && loadProjectData(projectId)}
          isFullscreen={isFullscreen}
          onToggleFullscreen={() => setIsFullscreen(!isFullscreen)}
          filterLayer={filterLayer}
          onFilterChange={setFilterLayer}
          isLeftPanelOpen={isLeftPanelOpen}
          onToggleLeftPanel={() => setIsLeftPanelOpen(!isLeftPanelOpen)}
          isRightPanelOpen={isRightPanelOpen}
          onToggleRightPanel={() => setIsRightPanelOpen(!isRightPanelOpen)}
          isLoading={loading}
        />

        {/* Workspace Central Flex Layout */}
        <div className="flex-1 flex overflow-hidden relative">
          {/* A. Left Panel — Project Explorer */}
          {isLeftPanelOpen && (
            <aside className="w-64 border-r-2 border-er-border bg-er-surface-alt flex flex-col shrink-0 overflow-y-auto">
              <div className="p-3 border-b border-er-border bg-er-surface flex items-center justify-between">
                <span className="text-[11px] font-mono font-bold uppercase tracking-wider text-er-text">
                  Project Files
                </span>
                <button
                  onClick={() => setIsLeftPanelOpen(false)}
                  className="p-1 hover:bg-er-surface-alt rounded text-er-text-secondary hover:text-er-text"
                  title="Collapse panel"
                >
                  <ChevronLeft className="w-3.5 h-3.5" />
                </button>
              </div>

              <ProjectExplorerTree
                summary={summary}
                selectedFilePath={selectedFilePath}
                onSelectFile={handleSelectFile}
                findingCountByFile={findingCountByFile}
              />
            </aside>
          )}

          {/* B. Center Panel — Interactive Security Workspace */}
          <main className="flex-1 flex flex-col overflow-hidden bg-er-surface relative">
            {/* View Tab Switcher: Simplified Primary Center Control */}
            <div className="h-9 border-b border-er-border bg-er-surface-alt px-3 flex items-center justify-between shrink-0">
              <div className="flex items-center gap-1.5">
                <button
                  onClick={() => setActiveCenterView('graph')}
                  className={`px-3 py-1 rounded-er-sm text-xs font-mono font-bold uppercase transition-colors flex items-center gap-1.5 ${
                    activeCenterView === 'graph'
                      ? 'bg-er-surface text-er-text border border-er-border shadow-xs'
                      : 'text-er-text-secondary hover:text-er-text'
                  }`}
                >
                  <Network className="w-3.5 h-3.5" />
                  <span>Security Graph</span>
                </button>

                {attackPaths.length > 0 && (
                  <button
                    onClick={() => setActiveCenterView('attack_paths')}
                    className={`px-3 py-1 rounded-er-sm text-xs font-mono font-bold uppercase transition-colors flex items-center gap-1.5 ${
                      activeCenterView === 'attack_paths'
                        ? 'bg-er-surface text-er-text border border-er-border shadow-xs'
                        : 'text-er-text-secondary hover:text-er-text'
                    }`}
                  >
                    <GitPullRequest className="w-3.5 h-3.5" />
                    <span>Attack Paths ({attackPaths.length})</span>
                  </button>
                )}

                {activeCenterView === 'source_viewer' && (
                  <div className="flex items-center gap-1.5 px-3 py-1 rounded-er-sm bg-er-surface border border-er-border text-xs font-mono font-bold text-er-text">
                    <FileCode className="w-3.5 h-3.5 text-er-accent-dark" />
                    <span className="truncate max-w-[160px]">{selectedFilePath}</span>
                  </div>
                )}
              </div>

              <div className="flex items-center gap-2">
                {summary && summary.status !== 'INVALID_SOURCE' && summary.status !== 'FAILED' && (
                  <button
                    onClick={handleTriggerAnalysis}
                    disabled={isAnalyzing}
                    className="neo-btn bg-er-accent text-er-text text-[11px] font-bold px-2.5 py-1 flex items-center gap-1.5 cursor-pointer shadow-xs disabled:opacity-50"
                  >
                    <Sparkles className="w-3.5 h-3.5" />
                    <span>{isAnalyzing ? 'Analyzing...' : 'Run Security Analysis'}</span>
                  </button>
                )}

                {summary?.pipeline_stages && summary.pipeline_stages.length > 0 && (
                  <button
                    onClick={() => setActiveCenterView(activeCenterView === 'telemetry' ? 'graph' : 'telemetry')}
                    title="Toggle Pipeline Execution Telemetry"
                    className={`px-2 py-1 rounded-er-sm text-[11px] font-mono font-bold uppercase transition-colors flex items-center gap-1 border ${
                      activeCenterView === 'telemetry'
                        ? 'bg-er-surface text-er-text border-er-border'
                        : 'text-er-text-secondary border-transparent hover:border-er-border hover:text-er-text'
                    }`}
                  >
                    <Activity className="w-3.5 h-3.5" />
                    <span className="hidden sm:inline">Telemetry</span>
                  </button>
                )}

                {activeCenterView === 'source_viewer' && (
                  <button
                    onClick={() => setActiveCenterView('graph')}
                    className="text-[11px] font-mono font-bold text-er-text hover:underline flex items-center gap-1"
                  >
                    <ArrowLeft className="w-3 h-3" />
                    <span>Back to Graph</span>
                  </button>
                )}
              </div>
            </div>

            {/* Central View Content */}
            <div className="flex-1 relative overflow-hidden">
              {activeCenterView === 'graph' && (
                isAnalyzing ? (
                  <div className="flex flex-col items-center justify-center h-full text-center p-8 bg-er-surface">
                    <RefreshCw className="w-10 h-10 text-er-accent-dark animate-spin mb-3" />
                    <h3 className="font-mono text-sm font-bold text-er-text uppercase">Analyzing Security Architecture...</h3>
                    <p className="text-xs font-mono text-er-text-secondary max-w-md mt-1">
                      Running AST parser, Slither detectors, and compiling multi-layer relationships into the security graph.
                    </p>
                  </div>
                ) : summary?.status === 'INVALID_SOURCE' || summary?.status === 'FAILED' ? (
                  <div className="flex flex-col items-center justify-center h-full text-center p-8 bg-er-surface">
                    <div className="w-16 h-16 rounded-full bg-[#E5483F]/10 border-2 border-[#E5483F] flex items-center justify-center mb-4">
                      <AlertTriangle className="w-8 h-8 text-[#E5483F]" />
                    </div>
                    <span className="px-2.5 py-1 rounded-er-sm text-xs font-mono font-bold uppercase bg-[#E5483F] text-white tracking-wider mb-2">
                      {summary.status === 'INVALID_SOURCE' ? 'Invalid Source Code Detected' : 'Solidity Compilation Failed'}
                    </span>
                    <h3 className="font-mono text-base font-bold text-er-text max-w-xl">
                      {summary.error_message || 'The uploaded file does not contain valid Solidity contracts or failed syntax verification.'}
                    </h3>
                    <p className="text-xs font-mono text-er-text-secondary max-w-md mt-2 mb-6">
                      ExploitReplay requires valid Solidity source files (.sol) defining contracts, interfaces, or libraries. Foreign languages (e.g. Python, JS) and syntax errors cannot be analyzed.
                    </p>
                    <button
                      onClick={() => setIsUploadModalOpen(true)}
                      className="neo-btn bg-er-accent text-er-text text-xs font-bold px-5 py-2.5 flex items-center gap-2 cursor-pointer shadow-sm"
                    >
                      <Plus className="w-4 h-4" />
                      <span>Upload Valid Solidity Contract</span>
                    </button>
                  </div>
                ) : graphNodes.length > 0 ? (
                  <SecurityGraphView
                    nodes={graphNodes}
                    edges={graphEdges}
                    onSelectNode={handleSelectNode}
                    selectedNodeId={selectedNode?.id}
                    activeFilter={filterLayer}
                  />
                ) : (
                  <div className="flex flex-col items-center justify-center h-full text-center p-8">
                    <Network className="w-12 h-12 text-er-text-secondary mb-3" />
                    <h3 className="font-mono text-sm font-bold text-er-text uppercase">
                      {summary ? 'Analysis Required for Project' : 'No Security Project Loaded'}
                    </h3>
                    <p className="text-xs font-mono text-er-text-secondary max-w-md mt-1 mb-4">
                      {summary
                        ? `Project "${summary.name}" contains ${summary.total_files || summary.files?.length || 0} contract file(s). Click below to extract relationships, findings, and render the graph.`
                        : 'Upload a Solidity ZIP repository or paste multiple contract files to render the security graph.'}
                    </p>
                    {summary ? (
                      <button
                        onClick={handleTriggerAnalysis}
                        disabled={isAnalyzing}
                        className="neo-btn bg-er-accent text-er-text text-xs font-bold px-4 py-2 flex items-center gap-2 cursor-pointer shadow-sm hover:opacity-90"
                      >
                        <Sparkles className="w-4 h-4" />
                        <span>Run Security Analysis</span>
                      </button>
                    ) : (
                      <button
                        onClick={() => setIsUploadModalOpen(true)}
                        className="neo-btn bg-er-accent text-er-text text-xs font-bold px-4 py-2 cursor-pointer"
                      >
                        Ingest Project
                      </button>
                    )}
                  </div>
                )
              )}

              {activeCenterView === 'attack_paths' && (
                <div className="p-6 overflow-y-auto h-full space-y-6">
                  <div className="flex items-center justify-between border-b border-er-border pb-3">
                    <div>
                      <h2 className="font-mono text-sm font-bold uppercase text-er-text">Synthesized Attack Paths</h2>
                      <p className="text-xs font-mono text-er-text-secondary">
                        Vulnerability propagation paths identified from state changes and external calls.
                      </p>
                    </div>
                    <button
                      onClick={() => setActiveCenterView('graph')}
                      className="neo-btn bg-er-surface-alt border border-er-border text-xs px-3 py-1 font-bold flex items-center gap-1"
                    >
                      <ArrowLeft className="w-3.5 h-3.5" />
                      <span>Return to Graph</span>
                    </button>
                  </div>

                  {attackPaths.length > 0 ? (
                    attackPaths.map((ap) => (
                      <div key={ap.id} className="border-2 border-er-border rounded-er-md bg-er-surface p-5 space-y-4 shadow-er-sm">
                        <div className="flex items-center justify-between border-b border-er-border/30 pb-3">
                          <div>
                            <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-er-danger text-white uppercase tracking-wider">
                              {ap.severity}
                            </span>
                            <h3 className="text-sm font-mono font-bold text-er-text mt-1">{ap.title}</h3>
                          </div>
                          <span className="text-[11px] font-mono text-er-text-secondary bg-er-surface-alt border border-er-border px-2 py-1 rounded-er-sm">
                            {ap.inferred ? 'Inferred Static Path' : 'Verified Execution Path'}
                          </span>
                        </div>

                        <div className="space-y-3">
                          <h4 className="text-xs font-mono font-bold uppercase text-er-text-secondary">Execution Sequence</h4>
                          {ap.steps.map((st) => (
                            <div key={st.step_number} className="flex items-start gap-3 p-3 bg-er-surface-alt rounded-er-sm border border-er-border">
                              <span className="w-6 h-6 rounded-full bg-er-text text-er-surface flex items-center justify-center font-mono text-xs font-bold shrink-0">
                                {st.step_number}
                              </span>
                              <div className="space-y-1">
                                <div className="flex items-center gap-2">
                                  <span className="font-mono text-xs font-bold text-er-text">{st.actor}</span>
                                  <span className="text-[10px] font-mono px-1.5 py-0.2 bg-er-surface border border-er-border rounded text-er-text-secondary">
                                    {st.evidence_status}
                                  </span>
                                </div>
                                <p className="text-xs font-mono text-er-text font-bold">{st.action}</p>
                                <p className="text-[11px] text-er-text-secondary">{st.description}</p>
                                {st.state_change && (
                                  <p className="text-[11px] font-mono text-er-danger font-semibold">
                                    State Mutation: {st.state_change}
                                  </p>
                                )}
                              </div>
                            </div>
                          ))}
                        </div>
                      </div>
                    ))
                  ) : (
                    <div className="text-xs font-mono text-er-text-secondary">
                      No attack paths generated for current findings.
                    </div>
                  )}
                </div>
              )}

              {activeCenterView === 'telemetry' && (
                <div className="p-6 overflow-y-auto h-full space-y-6">
                  <div className="flex items-center justify-between border-b border-er-border pb-3">
                    <div>
                      <h2 className="font-mono text-sm font-bold uppercase text-er-text">Security Intelligence Telemetry</h2>
                      <p className="text-xs font-mono text-er-text-secondary">
                        Multi-layer pipeline stages, evidence-based risk scoring, and detector coverage matrix.
                      </p>
                    </div>
                    <button
                      onClick={() => setActiveCenterView('graph')}
                      className="neo-btn bg-er-surface-alt border border-er-border text-xs px-3 py-1 font-bold flex items-center gap-1"
                    >
                      <ArrowLeft className="w-3.5 h-3.5" />
                      <span>Return to Graph</span>
                    </button>
                  </div>

                  {/* 1. Evidence-Based Risk Score Breakdown */}
                  {summary?.risk_score ? (
                    <div className="border-2 border-er-border rounded-er-md bg-er-surface p-5 shadow-er-sm space-y-4">
                      <div className="flex items-center justify-between border-b border-er-border/30 pb-3">
                        <div className="flex items-center gap-2">
                          <Gauge className="w-5 h-5 text-er-accent-dark" />
                          <h3 className="font-mono text-sm font-bold uppercase text-er-text">
                            Evidence-Based Multi-Dimensional Risk Score
                          </h3>
                        </div>
                        <span className={`px-2.5 py-1 rounded text-xs font-mono font-bold uppercase ${
                          summary.risk_score.risk_level === 'CRITICAL'
                            ? 'bg-[#E5483F] text-white'
                            : summary.risk_score.risk_level === 'HIGH'
                            ? 'bg-[#F08A35] text-white'
                            : summary.risk_score.risk_level === 'MEDIUM'
                            ? 'bg-[#E7B93F] text-black'
                            : 'bg-[#5B91D1] text-white'
                        }`}>
                          {summary.risk_score.risk_level} ({summary.risk_score.overall_score}/100)
                        </span>
                      </div>

                      <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-5 gap-3">
                        <div className="p-3 bg-er-surface-alt border border-er-border rounded-er-sm">
                          <span className="text-[10px] font-mono font-bold uppercase text-er-text-secondary block">Severity</span>
                          <span className="text-base font-mono font-bold text-er-text">{summary.risk_score.severity_score}/100</span>
                        </div>
                        <div className="p-3 bg-er-surface-alt border border-er-border rounded-er-sm">
                          <span className="text-[10px] font-mono font-bold uppercase text-er-text-secondary block">Exploitability</span>
                          <span className="text-base font-mono font-bold text-er-text">{summary.risk_score.exploitability_score}/100</span>
                        </div>
                        <div className="p-3 bg-er-surface-alt border border-er-border rounded-er-sm">
                          <span className="text-[10px] font-mono font-bold uppercase text-er-text-secondary block">Reachability</span>
                          <span className="text-base font-mono font-bold text-er-text">{summary.risk_score.reachability_score}/100</span>
                        </div>
                        <div className="p-3 bg-er-surface-alt border border-er-border rounded-er-sm">
                          <span className="text-[10px] font-mono font-bold uppercase text-er-text-secondary block">Confidence</span>
                          <span className="text-base font-mono font-bold text-er-text">{summary.risk_score.confidence_score}/100</span>
                        </div>
                        <div className="p-3 bg-er-surface-alt border border-er-border rounded-er-sm">
                          <span className="text-[10px] font-mono font-bold uppercase text-er-text-secondary block">Economic Impact</span>
                          <span className="text-base font-mono font-bold text-er-text">{summary.risk_score.impact_score}/100</span>
                        </div>
                      </div>

                      <div className="p-3 bg-er-surface-alt rounded-er-sm border border-er-border text-xs font-mono text-er-text">
                        <span className="font-bold uppercase text-er-text-secondary block mb-1">Scoring Rationale</span>
                        {summary.risk_score.rationale}
                      </div>
                    </div>
                  ) : null}

                  {/* 2. Master Analysis Pipeline Stages */}
                  <div className="border-2 border-er-border rounded-er-md bg-er-surface p-5 shadow-er-sm space-y-4">
                    <div className="flex items-center gap-2 border-b border-er-border/30 pb-3">
                      <Terminal className="w-5 h-5 text-er-accent-dark" />
                      <h3 className="font-mono text-sm font-bold uppercase text-er-text">
                        Pipeline Stages Telemetry
                      </h3>
                    </div>

                    {summary?.pipeline_stages && summary.pipeline_stages.length > 0 ? (
                      <div className="space-y-2">
                        {summary.pipeline_stages.map((st, i) => (
                          <div key={i} className="flex flex-col sm:flex-row sm:items-center justify-between p-3 bg-er-surface-alt rounded-er-sm border border-er-border gap-2">
                            <div className="flex items-center gap-2">
                              {st.status === 'COMPLETED' ? (
                                <CheckCircle2 className="w-4 h-4 text-[#2E7D32] shrink-0" />
                              ) : st.status === 'COMPLETED_WITH_WARNINGS' ? (
                                <AlertTriangle className="w-4 h-4 text-[#F08A35] shrink-0" />
                              ) : (
                                <Activity className="w-4 h-4 text-er-text-secondary shrink-0" />
                              )}
                              <div>
                                <span className="font-mono text-xs font-bold text-er-text uppercase">{st.stage_name.replace(/_/g, ' ')}</span>
                                <p className="text-[11px] font-mono text-er-text-secondary">{st.message}</p>
                              </div>
                            </div>
                            <div className="flex items-center gap-3 shrink-0">
                              <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-er-surface border border-er-border text-er-text">
                                {st.duration_ms} ms
                              </span>
                              <span className={`text-[10px] font-mono font-bold px-2 py-0.5 rounded uppercase ${
                                st.status === 'COMPLETED'
                                  ? 'bg-[#2E7D32]/10 text-[#2E7D32] border border-[#2E7D32]/30'
                                  : st.status === 'COMPLETED_WITH_WARNINGS'
                                  ? 'bg-[#F08A35]/10 text-[#F08A35] border border-[#F08A35]/30'
                                  : 'bg-er-surface text-er-text-secondary border border-er-border'
                              }`}>
                                {st.status}
                              </span>
                            </div>
                          </div>
                        ))}
                      </div>
                    ) : (
                      <p className="text-xs font-mono text-er-text-secondary">
                        Pipeline telemetry will be recorded upon the next project analysis execution.
                      </p>
                    )}
                  </div>

                  {/* 3. Vulnerability Detector Families */}
                  <div className="border-2 border-er-border rounded-er-md bg-er-surface p-5 shadow-er-sm space-y-4">
                    <h3 className="font-mono text-sm font-bold uppercase text-er-text">
                      Detector Family Coverage (Families A – K)
                    </h3>
                    <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-2.5">
                      {[
                        { family: 'Family A', title: 'Reentrancy', dets: 'CEI Violation, Read-Only Reentrancy' },
                        { family: 'Family B', title: 'Access Control', dets: 'Unprotected Privileged, tx.origin, Initializer' },
                        { family: 'Family C', title: 'Numeric Safety', dets: 'Division by Zero, Precision Loss Order' },
                        { family: 'Family D', title: 'Low-Level Calls', dets: 'Unchecked Return Values, Arbitrary Delegatecall' },
                        { family: 'Family E', title: 'Oracle Manipulation', dets: 'Stale Data/Timestamp, Spot Price Manipulation' },
                        { family: 'Family F', title: 'Denial of Service', dets: 'Push Payment Reversion, Unbounded Gas Loop' },
                        { family: 'Family G', title: 'DeFi Logic', dets: 'Missing Slippage Protection, Fee-on-Transfer' },
                        { family: 'Family H', title: 'Token Integration', dets: 'Unchecked ERC-20 Transfer Return' },
                        { family: 'Family I', title: 'Signatures & Crypto', dets: 'Signature Replay Nonce, ecrecover Zero-Address' },
                        { family: 'Family J', title: 'Upgradeability', dets: 'Missing Upgradeable Storage Gap' },
                        { family: 'Family K', title: 'Solidity Quirks', dets: 'Weak Randomness, Zero Address Setter Validation' },
                      ].map((item, idx) => (
                        <div key={idx} className="p-3 bg-er-surface-alt border border-er-border rounded-er-sm space-y-1">
                          <span className="text-[10px] font-mono font-bold text-er-accent-dark uppercase block">{item.family}</span>
                          <span className="font-mono text-xs font-bold text-er-text block">{item.title}</span>
                          <p className="text-[11px] font-mono text-er-text-secondary">{item.dets}</p>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              )}

              {activeCenterView === 'source_viewer' && activeSourceCode && selectedFilePath && (
                <SourceCodeViewer
                  filePath={selectedFilePath}
                  sourceCode={activeSourceCode}
                  highlightLine={highlightLine}
                  onClose={() => setActiveCenterView('graph')}
                />
              )}
            </div>
          </main>

          {/* C. Right Panel — Contextual Inspector */}
          {isRightPanelOpen && (
            <aside className="w-80 md:w-96 border-l-2 border-er-border bg-er-surface-alt flex flex-col shrink-0 overflow-y-auto">
              <div className="p-3 border-b border-er-border bg-er-surface flex items-center justify-between">
                <span className="text-[11px] font-mono font-bold uppercase tracking-wider text-er-text">
                  Context Inspector
                </span>
                <button
                  onClick={() => setIsRightPanelOpen(false)}
                  className="p-1 hover:bg-er-surface-alt rounded text-er-text-secondary hover:text-er-text"
                  title="Collapse inspector"
                >
                  <ChevronRight className="w-3.5 h-3.5" />
                </button>
              </div>

              {selectedFinding ? (
                <VulnerabilityInspector
                  finding={selectedFinding}
                  onClose={() => setSelectedFinding(null)}
                  onStatusChange={(id, newStatus) => {
                    setFindings((prev) =>
                      prev.map((f) => (f.id === id ? { ...f, review_status: newStatus as any } : f))
                    );
                  }}
                  onViewSourceCode={handleViewSourceCode}
                  currentIndex={currentFindingIdx}
                  totalFindings={findings.length}
                  onNext={handleNextFinding}
                  onPrev={handlePrevFinding}
                />
              ) : (
                <ContextualInspector
                  selectedNode={selectedNode}
                  selectedFinding={null}
                  summary={summary}
                  onSelectFinding={(f) => setSelectedFinding(f)}
                  onViewSourceCode={handleViewSourceCode}
                  onClose={() => setIsRightPanelOpen(false)}
                />
              )}
            </aside>
          )}
        </div>

        {/* Project Ingestion Modal */}
        <ProjectUploadModal
          isOpen={isUploadModalOpen}
          onClose={() => setIsUploadModalOpen(false)}
          onProjectAnalyzed={(id) => {
            setProjectId(id);
            loadProjectData(id);
          }}
        />
      </div>
    </AppShell>
  );
}

export default function VisualExplorerPage() {
  return (
    <Suspense
      fallback={
        <div className="flex items-center justify-center h-screen bg-er-bg text-er-text font-mono text-xs">
          Loading Visual Security Explorer...
        </div>
      }
    >
      <VisualExplorerContent />
    </Suspense>
  );
}

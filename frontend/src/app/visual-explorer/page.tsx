'use client';

import React, { useState, useEffect, Suspense } from 'react';
import { useSearchParams } from 'next/navigation';
import {
  ShieldAlert,
  FolderTree,
  Network,
  AlertTriangle,
  GitPullRequest,
  RefreshCw,
  Plus,
  Maximize2,
  Minimize2,
  FileCode,
  ArrowRight,
  ShieldCheck,
} from 'lucide-react';

import SecurityGraphView from '@/components/visual_explorer/SecurityGraphView';
import VulnerabilityInspector from '@/components/visual_explorer/VulnerabilityInspector';
import ProjectUploadModal from '@/components/visual_explorer/ProjectUploadModal';

import {
  getProjectSummary,
  getProjectGraph,
  getProjectFindings,
  getProjectAttackPaths,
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

  const [projectId, setProjectId] = useState<string | null>(initialProjectId);
  const [summary, setSummary] = useState<VisualProjectSummary | null>(null);
  const [graphNodes, setGraphNodes] = useState<GraphNodeData[]>([]);
  const [graphEdges, setGraphEdges] = useState<GraphEdgeData[]>([]);
  const [findings, setFindings] = useState<FindingData[]>([]);
  const [attackPaths, setAttackPaths] = useState<AttackPathData[]>([]);

  const [activeTab, setActiveTab] = useState<'graph' | 'findings' | 'attack_paths' | 'files'>('graph');
  const [selectedFinding, setSelectedFinding] = useState<FindingData | null>(null);
  const [selectedNodeId, setSelectedNodeId] = useState<string | undefined>();
  const [isUploadModalOpen, setIsUploadModalOpen] = useState(false);
  const [filterLayer, setFilterLayer] = useState<'all' | 'contracts' | 'vulnerabilities' | 'critical'>('all');
  const [loading, setLoading] = useState(false);

  // Load project data
  const loadProjectData = async (id: string) => {
    setLoading(true);
    try {
      const [sum, graph, fList, aPaths] = await Promise.all([
        getProjectSummary(id),
        getProjectGraph(id),
        getProjectFindings(id),
        getProjectAttackPaths(id),
      ]);
      setSummary(sum);
      setGraphNodes(graph.nodes);
      setGraphEdges(graph.edges);
      setFindings(fList);
      setAttackPaths(aPaths);

      if (fList.length > 0) {
        setSelectedFinding(fList[0]);
      }
    } catch (err) {
      console.error('Failed to load project details:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (projectId) {
      loadProjectData(projectId);
    }
  }, [projectId]);

  // Handle node selection in the graph
  const handleSelectNode = (node: GraphNodeData) => {
    setSelectedNodeId(node.id);
    if (node.type === 'vulnerability') {
      const matched = findings.find((f) => f.id === node.metadata?.finding_id);
      if (matched) setSelectedFinding(matched);
    }
  };

  // Step-by-step finding navigation
  const currentFindingIdx = selectedFinding ? findings.findIndex((f) => f.id === selectedFinding.id) : -1;
  const handleNextFinding = () => {
    if (currentFindingIdx < findings.length - 1) {
      const nextF = findings[currentFindingIdx + 1];
      setSelectedFinding(nextF);
      setSelectedNodeId(`vuln_${nextF.id}`);
    }
  };
  const handlePrevFinding = () => {
    if (currentFindingIdx > 0) {
      const prevF = findings[currentFindingIdx - 1];
      setSelectedFinding(prevF);
      setSelectedNodeId(`vuln_${prevF.id}`);
    }
  };

  return (
    <div className="flex flex-col h-screen w-full bg-[#F3F0E7] text-[#171A17] overflow-hidden">
      {/* Top Navigation Bar */}
      <header className="h-14 border-b border-[#22251F] bg-[#FAF8F1] px-4 flex items-center justify-between shrink-0">
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2">
            <Network className="w-5 h-5 text-[#171A17]" />
            <h1 className="font-mono text-sm font-bold tracking-tight text-[#171A17] uppercase">
              Visual Security Explorer
            </h1>
          </div>
          {summary && (
            <div className="flex items-center gap-2 ml-4 px-2.5 py-1 bg-[#E9E6DC] border border-[#22251F]/30 rounded text-xs font-mono">
              <span className="font-bold text-[#171A17]">{summary.name}</span>
              <span className="text-[#62665E]">|</span>
              <span className="text-[#62665E] uppercase">{summary.framework}</span>
              <span className="text-[#62665E]">|</span>
              <span>{summary.total_files} files</span>
              <span className="text-[#62665E]">|</span>
              <span className="font-bold text-[#E5483F]">{summary.total_findings} findings</span>
            </div>
          )}
        </div>

        <div className="flex items-center gap-2">
          {/* Layer Filter */}
          <div className="flex items-center gap-1 bg-[#F3F0E7] border border-[#22251F] rounded p-0.5">
            {(['all', 'contracts', 'vulnerabilities', 'critical'] as const).map((filter) => (
              <button
                key={filter}
                onClick={() => setFilterLayer(filter)}
                className={`px-2 py-0.5 rounded text-[11px] font-mono font-bold uppercase cursor-pointer ${
                  filterLayer === filter ? 'bg-[#171A17] text-[#FAF8F1]' : 'text-[#62665E] hover:text-[#171A17]'
                }`}
              >
                {filter}
              </button>
            ))}
          </div>

          <button
            onClick={() => setIsUploadModalOpen(true)}
            className="flex items-center gap-1.5 px-3 py-1.5 bg-[#B7F34A] border border-[#22251F] rounded font-mono text-xs font-bold hover:bg-[#a5e03b] cursor-pointer"
          >
            <Plus className="w-3.5 h-3.5" />
            New Ingestion
          </button>
        </div>
      </header>

      {/* Main Workspace Area */}
      <div className="flex-1 flex overflow-hidden">
        {/* Left Sub-Navigation / Tabs */}
        <aside className="w-14 border-r border-[#22251F] bg-[#FAF8F1] flex flex-col items-center py-3 gap-4 shrink-0">
          <button
            title="Interactive Security Graph"
            onClick={() => setActiveTab('graph')}
            className={`p-2 rounded-lg cursor-pointer ${
              activeTab === 'graph' ? 'bg-[#171A17] text-[#FAF8F1]' : 'text-[#62665E] hover:bg-[#E9E6DC]'
            }`}
          >
            <Network className="w-5 h-5" />
          </button>
          <button
            title="Discovered Vulnerabilities"
            onClick={() => setActiveTab('findings')}
            className={`p-2 rounded-lg cursor-pointer ${
              activeTab === 'findings' ? 'bg-[#171A17] text-[#FAF8F1]' : 'text-[#62665E] hover:bg-[#E9E6DC]'
            }`}
          >
            <ShieldAlert className="w-5 h-5" />
          </button>
          <button
            title="Attack Paths"
            onClick={() => setActiveTab('attack_paths')}
            className={`p-2 rounded-lg cursor-pointer ${
              activeTab === 'attack_paths' ? 'bg-[#171A17] text-[#FAF8F1]' : 'text-[#62665E] hover:bg-[#E9E6DC]'
            }`}
          >
            <GitPullRequest className="w-5 h-5" />
          </button>
          <button
            title="Project File Explorer"
            onClick={() => setActiveTab('files')}
            className={`p-2 rounded-lg cursor-pointer ${
              activeTab === 'files' ? 'bg-[#171A17] text-[#FAF8F1]' : 'text-[#62665E] hover:bg-[#E9E6DC]'
            }`}
          >
            <FolderTree className="w-5 h-5" />
          </button>
        </aside>

        {/* Central Content Area */}
        <main className="flex-1 relative flex flex-col overflow-hidden bg-[#FAF8F1]">
          {activeTab === 'graph' && (
            <div className="w-full h-full relative">
              {graphNodes.length > 0 ? (
                <SecurityGraphView
                  nodes={graphNodes}
                  edges={graphEdges}
                  onSelectNode={handleSelectNode}
                  selectedNodeId={selectedNodeId}
                  activeFilter={filterLayer}
                />
              ) : (
                <div className="flex flex-col items-center justify-center h-full text-center p-8">
                  <Network className="w-12 h-12 text-[#62665E] mb-3" />
                  <h3 className="font-mono text-sm font-bold text-[#171A17] uppercase">No Project Loaded</h3>
                  <p className="text-xs font-mono text-[#62665E] max-w-md mt-1 mb-4">
                    Upload a Solidity ZIP repository or paste multiple contract files to render the security graph.
                  </p>
                  <button
                    onClick={() => setIsUploadModalOpen(true)}
                    className="px-4 py-2 bg-[#B7F34A] border border-[#22251F] font-mono text-xs font-bold rounded cursor-pointer hover:bg-[#a5e03b]"
                  >
                    Upload Project
                  </button>
                </div>
              )}
            </div>
          )}

          {activeTab === 'findings' && (
            <div className="p-6 overflow-y-auto space-y-4">
              <h2 className="font-mono text-sm font-bold uppercase text-[#171A17]">Security Findings Catalog</h2>
              <div className="space-y-3">
                {findings.map((f, idx) => (
                  <div
                    key={f.id}
                    onClick={() => {
                      setSelectedFinding(f);
                      setSelectedNodeId(`vuln_${f.id}`);
                    }}
                    className="p-4 bg-[#FAF8F1] border border-[#22251F] rounded-lg cursor-pointer hover:shadow-md transition-shadow flex items-start justify-between"
                  >
                    <div>
                      <div className="flex items-center gap-2 mb-1">
                        <span className="font-mono text-xs font-bold text-[#E5483F] uppercase">
                          [{f.severity}]
                        </span>
                        <h4 className="font-mono text-xs font-bold text-[#171A17]">{f.title}</h4>
                      </div>
                      <p className="text-xs text-[#62665E] font-mono">{f.description}</p>
                      <div className="mt-2 text-[11px] font-mono text-[#171A17]">
                        Status: <span className="font-bold">{f.review_status || 'OPEN'}</span>
                      </div>
                    </div>
                    <ArrowRight className="w-4 h-4 text-[#62665E] shrink-0" />
                  </div>
                ))}
              </div>
            </div>
          )}

          {activeTab === 'attack_paths' && (
            <div className="p-6 overflow-y-auto space-y-6">
              <h2 className="font-mono text-sm font-bold uppercase text-[#171A17]">Attack Path Scenarios</h2>
              {attackPaths.length > 0 ? (
                attackPaths.map((ap) => (
                  <div key={ap.id} className="border border-[#22251F] rounded-lg bg-[#FAF8F1] p-5 space-y-4 shadow-sm">
                    <div className="flex items-center justify-between border-b border-[#22251F]/20 pb-3">
                      <div>
                        <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-[#E5483F] text-white uppercase tracking-wider">
                          {ap.severity}
                        </span>
                        <h3 className="text-sm font-mono font-bold text-[#171A17] mt-1">{ap.title}</h3>
                      </div>
                      <span className="text-[11px] font-mono text-[#62665E] bg-[#E9E6DC] px-2 py-1 rounded">
                        {ap.inferred ? 'Inferred Static Path' : 'Verified Execution Path'}
                      </span>
                    </div>

                    <div className="space-y-3">
                      <h4 className="text-xs font-mono font-bold uppercase text-[#62665E]">Sequence Steps</h4>
                      {ap.steps.map((st) => (
                        <div key={st.step_number} className="flex items-start gap-3 p-3 bg-[#F3F0E7] rounded border border-[#22251F]/20">
                          <span className="w-6 h-6 rounded-full bg-[#171A17] text-[#FAF8F1] flex items-center justify-center font-mono text-xs font-bold shrink-0">
                            {st.step_number}
                          </span>
                          <div className="space-y-1">
                            <div className="flex items-center gap-2">
                              <span className="font-mono text-xs font-bold text-[#171A17]">{st.actor}</span>
                              <span className="text-[10px] font-mono px-1.5 py-0.2 bg-[#E9E6DC] rounded text-[#62665E]">
                                {st.evidence_status}
                              </span>
                            </div>
                            <p className="text-xs font-mono text-[#171A17] font-semibold">{st.action}</p>
                            <p className="text-[11px] text-[#62665E]">{st.description}</p>
                            {st.state_change && (
                              <p className="text-[11px] font-mono text-[#E5483F]">State Mutation: {st.state_change}</p>
                            )}
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                ))
              ) : (
                <div className="text-xs font-mono text-[#62665E]">No attack paths generated for current findings.</div>
              )}
            </div>
          )}

          {activeTab === 'files' && (
            <div className="p-6 overflow-y-auto space-y-4">
              <h2 className="font-mono text-sm font-bold uppercase text-[#171A17]">Project Files</h2>
              <div className="space-y-2">
                {summary?.files.map((file, idx) => (
                  <div key={idx} className="flex items-center justify-between p-3 bg-[#FAF8F1] border border-[#22251F] rounded font-mono text-xs">
                    <div className="flex items-center gap-2">
                      <FileCode className="w-4 h-4 text-[#171A17]" />
                      <span>{file.relative_path}</span>
                    </div>
                    <span className="text-[#62665E]">{(file.size_bytes / 1024).toFixed(1)} KB</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </main>

        {/* Right Vulnerability Inspector Panel */}
        {selectedFinding && (
          <VulnerabilityInspector
            finding={selectedFinding}
            onClose={() => setSelectedFinding(null)}
            onStatusChange={(id, newStatus) => {
              setFindings((prev) =>
                prev.map((f) => (f.id === id ? { ...f, review_status: newStatus as any } : f))
              );
            }}
            currentIndex={currentFindingIdx}
            totalFindings={findings.length}
            onNext={handleNextFinding}
            onPrev={handlePrevFinding}
          />
        )}
      </div>

      {/* Upload Modal */}
      <ProjectUploadModal
        isOpen={isUploadModalOpen}
        onClose={() => setIsUploadModalOpen(false)}
        onProjectAnalyzed={(id) => {
          setProjectId(id);
          loadProjectData(id);
        }}
      />
    </div>
  );
}

export default function VisualExplorerPage() {
  return (
    <Suspense
      fallback={
        <div className="flex items-center justify-center h-screen bg-[#F3F0E7] text-[#171A17] font-mono text-xs">
          Loading Visual Security Explorer...
        </div>
      }
    >
      <VisualExplorerContent />
    </Suspense>
  );
}

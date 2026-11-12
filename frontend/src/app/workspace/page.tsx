"use client";

import React, { useState, useEffect, Suspense } from "react";
import { useSearchParams } from "next/navigation";
import Link from "next/link";
import { AppShell } from "@/components/layout/AppShell";
import { SolidityEditor } from "@/components/ui/SolidityEditor";
import { Badge } from "@/components/ui/Badge";
import { AnalysisLoadingOverlay } from "@/components/ui/AnalysisLoadingOverlay";
import { api } from "@/lib/api";
import { Finding } from "@/types";
import {
  Play,
  CheckCircle2,
  AlertTriangle,
  FileCode2,
  Terminal,
  Bug,
  ChevronRight,
  Loader2,
  Cpu
} from "lucide-react";

function WorkspaceContent() {
  const searchParams = useSearchParams();
  const analysisIdParam = searchParams.get("analysisId");
  const contractIdParam = searchParams.get("contractId");

  const [code, setCode] = useState("");
  const [contractName, setContractName] = useState("Contract.sol");
  const [compilerVersion, setCompilerVersion] = useState("0.8.20");
  const [projectId, setProjectId] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<"code" | "flow" | "execution" | "history">("code");
  const [highlightLine, setHighlightLine] = useState<number | undefined>(undefined);
  const [findings, setFindings] = useState<Finding[]>([]);
  const [loading, setLoading] = useState(Boolean(analysisIdParam || contractIdParam));
  const [analysisStatus, setAnalysisStatus] = useState<string>(analysisIdParam ? "loading" : "ready");
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [analysisProgress, setAnalysisProgress] = useState<number | undefined>(undefined);
  const [analysisStartedAt, setAnalysisStartedAt] = useState<number | undefined>(undefined);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  // Load contract and analysis data if IDs are provided
  useEffect(() => {
    let intervalId: number | null = null;

    async function loadWorkspaceData() {
      if (!analysisIdParam && !contractIdParam) {
        return;
      }

      setLoading(true);
      setFindings([]);
      setHighlightLine(undefined);
      setAnalysisStatus("loading");
      setStatusMessage(null);
      setErrorMessage(null);
      try {
        // 1. Fetch contract source if contractId provided
        if (contractIdParam) {
          const contract = await api.getContract(contractIdParam);
          setProjectId(contract.project_id);
          if (contract && contract.source_code) {
            setCode(contract.source_code);
            setContractName(contract.name);
            setCompilerVersion(contract.compiler_version || "0.8.20");
          }
        }

        if (!analysisIdParam) {
          setLoading(false);
          return;
        }

        // 2. Poll analysis status until completed or failed
        let terminal = false;
        let pollCount = 0;
        const maxPolls = 120; // 3 minutes timeout at 1.5s interval
        setAnalysisStartedAt(Date.now());

        const pollStatus = async () => {
          pollCount += 1;
          if (pollCount > maxPolls) {
            terminal = true;
            if (intervalId !== null) window.clearInterval(intervalId);
            setLoading(false);
            setAnalysisStatus("failed");
            setErrorMessage("Analysis polling timed out after 3 minutes. Please re-trigger the scan.");
            return;
          }

          try {
            const status = await api.getAnalysisStatus(analysisIdParam);
            setAnalysisStatus(status.status);
            setAnalysisProgress(status.progress);
            setStatusMessage(status.current_stage || status.summary || null);

            if (status.status === "completed" || status.status === "failed") {
              terminal = true;
              if (intervalId !== null) window.clearInterval(intervalId);

              // Fetch genuine findings for this analysis
              const fList = await api.getFindings({ analysisId: analysisIdParam });
              setFindings(fList || []);
              if (fList && fList.length > 0 && fList[0].line_number) {
                setHighlightLine(fList[0].line_number);
              }
              setErrorMessage(null);
              setLoading(false);
            }
          } catch (err: unknown) {
            if (intervalId !== null) window.clearInterval(intervalId);
            setLoading(false);
            setErrorMessage(err instanceof Error ? err.message : "Unable to load analysis results.");
          }
        };

        await pollStatus();
        if (!terminal) {
          intervalId = window.setInterval(pollStatus, 1500);
        }
      } catch (e: unknown) {
        setLoading(false);
        setErrorMessage(e instanceof Error ? e.message : "Unable to load workspace data.");
      }
    }

    loadWorkspaceData();

    return () => {
      if (intervalId !== null) window.clearInterval(intervalId);
    };
  }, [analysisIdParam, contractIdParam]);

  const handleRunAnalysis = async () => {
    setLoading(true);
    setAnalysisStatus("running");
    setStatusMessage("Submitting contract to Slither static analyzer...");
    setFindings([]);
    setHighlightLine(undefined);
    setErrorMessage(null);

    try {
      let project: { id: string } | null = projectId ? { id: projectId } : null;
      if (!project) {
        const projects = await api.getProjects();
        project = projects && projects.length > 0 ? projects[0] : null;
      }
      if (!project) {
        project = await api.createProject("Security Workspace Project");
      }

      const fileBlob = new Blob([code], { type: "text/plain" });
      const file = new File([fileBlob], contractName);
      const contract = await api.uploadContract(project.id, file);

      const analysis = await api.createAnalysis(project.id, contract.id, "quick");
      setProjectId(project.id);

      // Update URL parameters without full page reload
      window.history.pushState({}, "", `/workspace?analysisId=${analysis.id}&contractId=${contract.id}`);

      // Poll until done
      setAnalysisStartedAt(Date.now());
      let pollCount = 0;
      const maxPolls = 120; // 3 minutes timeout

      const interval = setInterval(async () => {
        pollCount += 1;
        if (pollCount > maxPolls) {
          clearInterval(interval);
          setLoading(false);
          setAnalysisStatus("failed");
          setErrorMessage("Analysis polling timed out after 3 minutes. Please re-trigger the scan.");
          return;
        }

        try {
          const st = await api.getAnalysisStatus(analysis.id);
          setAnalysisStatus(st.status);
          setAnalysisProgress(st.progress);
          setStatusMessage(st.current_stage || st.summary || null);

          if (st.status === "completed" || st.status === "failed") {
            clearInterval(interval);
            try {
              const res = await api.getFindings({ analysisId: analysis.id });
              setFindings(res || []);
              if (res && res.length > 0 && res[0].line_number) {
                setHighlightLine(res[0].line_number);
              }
              setErrorMessage(null);
            } catch (err: unknown) {
              setErrorMessage(err instanceof Error ? err.message : "Unable to retrieve analysis findings.");
            } finally {
              setLoading(false);
            }
          }
        } catch (err: unknown) {
          clearInterval(interval);
          setLoading(false);
          setAnalysisStatus("failed");
          setErrorMessage(err instanceof Error ? err.message : "Unable to retrieve analysis status.");
        }
      }, 1500);
    } catch (err: unknown) {
      setLoading(false);
      setAnalysisStatus("failed");
      const message = err instanceof Error ? err.message : "Failed to trigger analysis.";
      setStatusMessage(message);
      setErrorMessage(message);
    }
  };

  return (
    <div className="space-y-4 animate-fade-in-up h-[calc(100vh-7rem)] flex flex-col">
      {/* Workspace Breadcrumb & Header Action */}
      <div className="flex items-center justify-between pb-3 border-b-2 border-er-border shrink-0">
        <div className="flex items-center gap-2 text-xs font-mono font-bold text-er-text">
          <span className="text-er-text-secondary">Workspace</span>
          <span>&gt;</span>
          <span className="bg-er-surface-alt px-2 py-0.5 rounded-er-sm border border-er-border">
            {contractName}
          </span>
          {statusMessage && (
            <span className="text-[11px] text-er-text-secondary ml-3 font-normal">
              [{statusMessage}]
            </span>
          )}
        </div>

        <div className="flex items-center gap-2">
          <Link
            href="/replays"
            className="neo-btn bg-er-surface border-2 border-er-border text-er-text font-bold text-xs px-3 py-2 flex items-center gap-1.5 shadow-er-sm hover:bg-er-accent transition-colors"
          >
            <Cpu className="w-3.5 h-3.5" />
            <span>EVM Replays</span>
          </Link>

          <button
            onClick={handleRunAnalysis}
            disabled={loading}
            className="neo-btn bg-er-accent text-er-text font-bold text-xs px-4 py-2 flex items-center gap-1.5 shadow-er-sm disabled:opacity-50"
          >
            {loading ? (
              <Loader2 className="w-3.5 h-3.5 animate-spin" />
            ) : (
              <Play className="w-3.5 h-3.5 fill-current" />
            )}
            <span>{loading ? "Analyzing..." : "Run Analysis"}</span>
            <span>&gt;</span>
          </button>
        </div>
      </div>

      {/* 3-Column / IDE Layout Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 flex-1 min-h-0">
        {/* Main Code Editor Panel */}
        <div className="lg:col-span-8 flex flex-col h-full neo-card overflow-hidden">
          {/* Editor Top Bar */}
          <div className="bg-er-surface-alt px-4 py-2 border-b-2 border-er-border flex items-center justify-between shrink-0">
            <div className="flex items-center gap-2 text-xs font-mono font-bold text-er-text">
              <FileCode2 className="w-4 h-4 text-er-text-secondary" />
              <span>{contractName}</span>
              <span className="w-2 h-2 rounded-full bg-er-accent-dark ml-2" />
              <span className="text-[11px] text-er-text-secondary">Solidity {compilerVersion}</span>
            </div>
            <span className="text-[10px] font-mono font-bold uppercase bg-er-surface border border-er-border px-2 py-0.5 rounded-er-sm">
              Editable Workspace
            </span>
          </div>

          {/* Monaco Container */}
          <div className="flex-1 min-h-0">
            <SolidityEditor
              value={code}
              onChange={(val) => setCode(val || "")}
              highlightLine={highlightLine}
              height="100%"
            />
          </div>

          {/* Bottom IDE Navigation Tabs */}
          <div className="bg-er-surface-alt border-t-2 border-er-border px-3 py-2 flex items-center gap-2 shrink-0">
            {(["code", "flow", "execution", "history"] as const).map((tab) => (
              <button
                key={tab}
                onClick={() => setActiveTab(tab)}
                className={`px-3 py-1 rounded-er-sm text-xs font-mono font-bold uppercase border-2 transition-all ${
                  activeTab === tab
                    ? "bg-er-accent text-er-text border-er-border shadow-er-sm"
                    : "bg-er-surface text-er-text-secondary border-transparent hover:border-er-border/40"
                }`}
              >
                {tab === "code" && "Code"}
                {tab === "flow" && "Analysis Flow"}
                {tab === "execution" && "Execution"}
                {tab === "history" && "History"}
              </button>
            ))}
          </div>
        </div>

        {/* Right Findings & Intelligence Panel */}
        <div className="lg:col-span-4 flex flex-col h-full neo-card p-5 space-y-4 overflow-y-auto">
          <div className="flex items-center justify-between pb-3 border-b-2 border-er-border shrink-0">
            <h2 className="font-display font-bold text-base text-er-text flex items-center gap-2">
              <Bug className="w-4 h-4 text-er-danger" />
              <span>Security Findings ({findings.length})</span>
            </h2>
            {analysisStatus === "running" && (
              <Badge variant="medium">Analyzing</Badge>
            )}
            {analysisStatus === "completed" && (
              <Badge variant="low">Slither Verified</Badge>
            )}
          </div>

           {errorMessage && (
             <div className="p-3 bg-er-danger/10 border-2 border-er-danger rounded-er-md text-xs font-mono text-er-danger">
               {errorMessage}
             </div>
           )}

           <div className="space-y-3 flex-1 overflow-y-auto">
            {loading && findings.length === 0 ? (
              <AnalysisLoadingOverlay
                stage={statusMessage}
                progress={analysisProgress}
                status={analysisStatus}
                startedAt={analysisStartedAt}
              />
            ) : analysisStatus === "failed" ? (
              <div className="p-6 text-center space-y-2 bg-er-surface rounded-er-md border-2 border-er-danger">
                <AlertTriangle className="w-8 h-8 text-er-danger mx-auto" />
                <div className="font-display font-bold text-sm text-er-text">Analysis failed</div>
                <p className="text-[11px] font-mono text-er-text-secondary">
                  {statusMessage || errorMessage || "The backend could not complete Slither analysis."}
                </p>
              </div>
            ) : errorMessage ? (
              <div className="p-6 text-center space-y-2 bg-er-surface rounded-er-md border-2 border-er-danger">
                <AlertTriangle className="w-8 h-8 text-er-danger mx-auto" />
                <div className="font-display font-bold text-sm text-er-text">Findings unavailable</div>
                <p className="text-[11px] font-mono text-er-text-secondary">{errorMessage}</p>
              </div>
            ) : findings.length === 0 ? (
              <div className="p-6 text-center space-y-2 bg-er-surface rounded-er-md border-2 border-er-border">
                <CheckCircle2 className="w-8 h-8 text-er-accent-dark mx-auto" />
                <div className="font-display font-bold text-sm text-er-text">
                  No vulnerabilities detected
                </div>
                <p className="text-[11px] font-mono text-er-text-secondary">
                  Slither did not identify supported issues in this contract. Note: this does not guarantee the absence of all vulnerabilities.
                </p>
              </div>
            ) : (
              findings.map((f) => (
                <div
                  key={f.id}
                  onClick={() => f.line_number && setHighlightLine(f.line_number)}
                  className={`p-3.5 rounded-er-md border-2 bg-er-surface hover:bg-er-surface-alt cursor-pointer transition-colors space-y-2 shadow-er-sm ${
                    highlightLine === f.line_number ? "border-er-accent" : "border-er-border"
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <span className={`w-5 h-5 rounded-full flex items-center justify-center text-white text-[10px] font-bold ${
                        f.severity === "critical" || f.severity === "high" ? "bg-er-danger" : "bg-er-warning text-er-text"
                      }`}>
                        !
                      </span>
                      <span className="font-display font-bold text-xs text-er-text">
                        {f.title}
                      </span>
                    </div>
                    <ChevronRight className="w-4 h-4 text-er-text-secondary shrink-0" />
                  </div>
                  <div className="flex items-center gap-2 text-[11px] font-mono">
                    <Badge variant={f.severity === "informational" ? "info" : f.severity}>{f.severity}</Badge>
                    <span className="text-er-text-secondary">
                      {f.line_number ? `Line ${f.line_number}` : "Contract Level"}
                    </span>
                    <span className="text-[10px] text-er-text-secondary border border-er-border px-1.5 py-0.2 rounded-er-sm">
                      {f.vulnerability_type}
                    </span>
                  </div>
                  <p className="text-[11px] text-er-text-secondary line-clamp-2 leading-relaxed">
                    {f.description}
                  </p>
                  <div className="pt-1 flex items-center justify-between border-t border-er-border/50 text-[10px] font-mono">
                    <Link
                      href={`/investigations/${f.id}`}
                      onClick={(e) => e.stopPropagation()}
                      className="text-er-accent-dark hover:underline font-bold flex items-center gap-1"
                    >
                      <span>Investigate &amp; Replay</span>
                      <span>&rarr;</span>
                    </Link>
                  </div>
                </div>
              ))
            )}
          </div>

          {/* Historical Corpus Match Callout */}
          <div className="mt-auto pt-4 border-t-2 border-er-border space-y-2 shrink-0">
            <div className="text-xs font-mono font-bold text-er-text-secondary uppercase">
              Static Analyzer Metadata
            </div>
            <div className="p-3 rounded-er-md bg-er-surface-alt border-2 border-er-border text-xs space-y-1">
              <div className="font-bold text-er-text flex items-center gap-1.5">
                <Terminal className="w-3.5 h-3.5 text-er-accent-dark" />
                <span>Slither Static Analysis Engine</span>
              </div>
              <p className="text-[11px] text-er-text-secondary leading-relaxed">
                AST & Dataflow inspection powered by Slither 0.11.6 and Solidity compiler {compilerVersion}.
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default function WorkspacePage() {
  return (
    <AppShell>
      <Suspense fallback={<div className="p-8 text-xs font-mono">Loading workspace...</div>}>
        <WorkspaceContent />
      </Suspense>
    </AppShell>
  );
}

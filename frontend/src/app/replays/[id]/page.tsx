"use client";

import React, { useState, useEffect, useCallback, use } from "react";
import Link from "next/link";
import { AppShell } from "@/components/layout/AppShell";
import { api } from "@/lib/api";
import type { ReplayStatus, ReplayDetails, StructuredTraceStep } from "@/types";
import {
  ArrowLeft,
  AlertTriangle,
  Loader2,
  RefreshCw,
} from "lucide-react";

// ─── Stepper Stages ──────────────────────────────────────────────────────
const REPLAY_STAGES = [
  { key: "initializing", label: "Initializing", icon: "🔧" },
  { key: "compiling",    label: "Compiling",    icon: "⚙️" },
  { key: "booting_evm",  label: "Booting EVM",  icon: "🖥️" },
  { key: "deploying",    label: "Deploying",    icon: "📦" },
  { key: "executing_test", label: "Executing Test", icon: "🧪" },
  { key: "analyzing_traces", label: "Analyzing", icon: "🔬" },
  { key: "completed",    label: "Completed",    icon: "✅" },
];

function stageIndex(stage: string): number {
  const idx = REPLAY_STAGES.findIndex((s) => s.key === stage);
  return idx >= 0 ? idx : 0;
}

// ─── Verdict Badge ───────────────────────────────────────────────────────
function VerdictBadge({ state }: { state: string }) {
  const colors: Record<string, string> = {
    REPRODUCED: "bg-red-600 text-white",
    NOT_REPRODUCED: "bg-green-600 text-white",
    INCONCLUSIVE: "bg-yellow-500 text-gray-900",
    TEST_EXECUTION_FAILED: "bg-gray-600 text-white",
    FAILED: "bg-gray-600 text-white",
  };
  const labels: Record<string, string> = {
    REPRODUCED: "⚠ CONFIRMED VULNERABLE",
    NOT_REPRODUCED: "✓ NOT REPRODUCIBLE",
    INCONCLUSIVE: "? INCONCLUSIVE",
    TEST_EXECUTION_FAILED: "TEST EXECUTION FAILED",
    FAILED: "✗ EXECUTION FAILED",
  };
  return (
    <span className={`px-3 py-1 rounded-full text-xs font-bold ${colors[state] || "bg-gray-500 text-white"}`}>
      {labels[state] || state}
    </span>
  );
}

// ─── Progress Stepper Component ──────────────────────────────────────────
function ProgressStepper({ currentStage }: { currentStage: string }) {
  const current = stageIndex(currentStage);
  return (
    <div className="flex items-center gap-1 overflow-x-auto pb-2">
      {REPLAY_STAGES.map((stage, idx) => {
        const isDone = idx < current;
        const isActive = idx === current;
        return (
          <React.Fragment key={stage.key}>
            {idx > 0 && (
              <div className={`h-0.5 flex-1 min-w-[16px] ${isDone ? "bg-emerald-500" : "bg-gray-700"}`} />
            )}
            <div
              className={`flex items-center gap-1 px-2 py-1 rounded text-xs whitespace-nowrap ${
                isActive
                  ? "bg-blue-600/30 border border-blue-500 text-blue-300 font-semibold"
                  : isDone
                  ? "bg-emerald-900/30 border border-emerald-700 text-emerald-400"
                  : "bg-gray-800 border border-gray-700 text-gray-500"
              }`}
            >
              <span>{stage.icon}</span>
              <span>{stage.label}</span>
            </div>
          </React.Fragment>
        );
      })}
    </div>
  );
}

// ─── Trace Tree Viewer ───────────────────────────────────────────────────
function TraceNode({ step, depth = 0 }: { step: StructuredTraceStep; depth?: number }) {
  const [expanded, setExpanded] = useState(depth < 3);
  const hasChildren = step.subcalls && step.subcalls.length > 0;
  const isRevert = step.status === "REVERTED";

  return (
    <div className="font-mono text-xs">
      <div
        className={`flex items-start gap-1 py-0.5 cursor-pointer hover:bg-gray-800/50 rounded px-1 ${
          isRevert ? "text-red-400" : "text-gray-300"
        }`}
        style={{ paddingLeft: `${depth * 16}px` }}
        onClick={() => setExpanded(!expanded)}
      >
        {hasChildren ? (
          <span className="text-gray-500 select-none w-3">{expanded ? "▼" : "▶"}</span>
        ) : (
          <span className="w-3 text-gray-700">─</span>
        )}
        <span className="text-blue-400">{step.caller}</span>
        <span className="text-gray-500">::</span>
        <span className="text-yellow-300">{step.function_name}</span>
        {step.gas_used != null && (
          <span className="text-gray-600 ml-1">({step.gas_used.toLocaleString()} gas)</span>
        )}
        {isRevert && (
          <span className="text-red-500 ml-1">[REVERT{step.revert_reason ? `: ${step.revert_reason}` : ""}]</span>
        )}
      </div>
      {expanded && hasChildren && (
        <div>
          {step.subcalls.map((sub, i) => (
            <TraceNode key={i} step={sub} depth={depth + 1} />
          ))}
        </div>
      )}
    </div>
  );
}

// ─── Main Replay Detail Page ─────────────────────────────────────────────
export default function ReplayDetailPage({ params }: PageProps) {
  // In Next.js 15+ / React 19, params is a Promise and must be unwrapped with React.use(params)
  const { id: replayId } = use(params);

  const [status, setStatus] = useState<ReplayStatus | null>(null);
  const [details, setDetails] = useState<ReplayDetails | null>(null);
  const [markdownReport, setMarkdownReport] = useState<string>("");
  const [traces, setTraces] = useState<StructuredTraceStep[]>([]);
  const [rawStdout, setRawStdout] = useState<string>("");
  const [error, setError] = useState<string>("");
  const [activeTab, setActiveTab] = useState<"overview" | "traces" | "report" | "raw">("overview");
  const [polling, setPolling] = useState(true);

  const fetchDetailsAndReport = useCallback(async (id: string) => {
    try {
      const d = await api.getReplayDetails(id);
      if (d) {
        setDetails(d);
        setTraces(d.structured_traces || []);
        setRawStdout(d.stdout || d.execution_trace || "");
        if (d.markdown_report) {
          setMarkdownReport(d.markdown_report);
        }
      }
    } catch (detailErr) {
      console.error("Error fetching replay details:", detailErr);
    }

    try {
      const traceData = await api.getReplayTraces(id);
      setTraces(traceData.structured_traces || []);
      setRawStdout(traceData.raw_stdout || traceData.execution_trace || "");
    } catch (traceErr) {
      console.error("Error fetching replay traces:", traceErr);
    }

    try {
      const rep = await api.getReplayReport(id);
      if (rep?.markdown_report) {
        setMarkdownReport(rep.markdown_report);
      }
    } catch (reportErr) {
      console.error("Error fetching replay report:", reportErr);
    }
  }, []);

  const handleRetry = useCallback(() => {
    setError("");
    setPolling(true);
    if (replayId) {
      fetchDetailsAndReport(replayId);
    }
  }, [replayId, fetchDetailsAndReport]);

  // Eagerly attempt to load details/report in case the replay already finished previously
  useEffect(() => {
    if (!replayId || replayId.trim() === "" || replayId === "undefined") return;
    // Async API loading updates state after the external response arrives.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    fetchDetailsAndReport(replayId);
  }, [replayId, fetchDetailsAndReport]);

  // Poll status until completion
  useEffect(() => {
    if (!replayId || replayId.trim() === "" || replayId === "undefined") {
      // eslint-disable-next-line react-hooks/set-state-in-effect
      setError("Invalid or missing Replay ID.");
      setPolling(false);
      return;
    }

    if (!polling) return;
    let cancelled = false;

    const poll = async () => {
      try {
        const s = await api.getReplayStatus(replayId);
        if (!cancelled) {
          setStatus(s);
          setError("");
        }

        const isFinished = ["completed", "failed", "cancelled", "inconclusive"].includes(s.status);
        if (isFinished) {
          setPolling(false);
          if (!cancelled) {
            await fetchDetailsAndReport(replayId);
          }
        }
      } catch (e: unknown) {
        if (!cancelled) {
          const message = e instanceof Error ? e.message : String(e);
          setError(message || `Failed to load replay execution (${replayId}).`);
          setPolling(false);
        }
      }
    };

    poll();
    const timer = setInterval(poll, 1500);
    return () => {
      cancelled = true;
      clearInterval(timer);
    };
  }, [replayId, polling, fetchDetailsAndReport]);

  const handleCancel = async () => {
    if (!replayId) return;
    try {
      await api.cancelReplay(replayId);
      setPolling(false);
      setStatus((prev) => (prev ? { ...prev, status: "cancelled", stage: "cancelled" } : prev));
    } catch {}
  };

  const isRunning = status && !["completed", "failed", "cancelled", "inconclusive"].includes(status.status);
  const resultState = details?.result_state || status?.result_state;

  return (
    <AppShell>
      <div className="space-y-6 animate-fade-in-up">
        {/* Navigation Breadcrumb */}
        <div className="flex items-center justify-between pb-3 border-b-2 border-er-border">
          <div className="flex items-center gap-3">
            <Link
              href="/replays"
              className="text-xs font-mono font-bold text-er-text-secondary hover:text-er-text flex items-center gap-1"
            >
              <ArrowLeft className="w-3.5 h-3.5" />
              <span>Back to Replays</span>
            </Link>
            <span className="text-er-text-secondary">/</span>
            <span className="text-xs font-mono font-bold text-er-text">
              Replay Execution
            </span>
            <code className="text-[11px] text-er-text-secondary bg-er-surface border border-er-border px-2 py-0.5 rounded-er-sm">
              {replayId ? (replayId.length > 12 ? `${replayId.slice(0, 12)}…` : replayId) : "—"}
            </code>
          </div>

          <div className="flex items-center gap-3">
            {resultState && <VerdictBadge state={resultState} />}
            {isRunning && (
              <button
                onClick={handleCancel}
                className="neo-btn bg-er-danger text-white font-bold text-xs px-3 py-1.5 shadow-er-sm hover:bg-rose-700 transition-colors"
              >
                Cancel Replay
              </button>
            )}
          </div>
        </div>

        {/* Error / Missing Replay Notification */}
        {error && (
          <div className="neo-card p-6 bg-er-danger/10 border-2 border-er-danger rounded-er-md space-y-3 font-mono text-xs text-er-danger">
            <div className="flex items-center gap-2 font-bold text-sm">
              <AlertTriangle className="w-4 h-4 shrink-0" />
              <span>Replay Execution Notice</span>
            </div>
            <p className="text-er-text-secondary leading-relaxed">{error}</p>
            <div className="flex items-center gap-3 pt-2">
              <button
                onClick={handleRetry}
                className="neo-btn bg-er-accent text-er-text font-bold text-xs px-3.5 py-1.5 shadow-er-sm hover:bg-er-accent-dark flex items-center gap-1.5"
              >
                <RefreshCw className="w-3 h-3" />
                <span>Retry Connection</span>
              </button>
              <Link
                href="/replays"
                className="neo-btn bg-er-surface text-er-text font-bold text-xs px-3.5 py-1.5 border border-er-border shadow-er-sm hover:bg-er-surface-alt"
              >
                View All Replays
              </Link>
            </div>
          </div>
        )}

        {/* Initial Connecting / Loading State */}
        {!status && !details && !error && (
          <div className="neo-card p-12 text-center space-y-3 font-mono text-xs text-er-text-secondary">
            <Loader2 className="w-8 h-8 animate-spin mx-auto text-er-accent-dark" />
            <div className="text-er-text font-bold">Connecting to isolated EVM replay service...</div>
            <p className="text-[11px]">Querying execution state for ID: {replayId || "—"}</p>
          </div>
        )}

        {/* Stepper */}
        {(status || details) && (
          <section className="neo-card p-5 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="text-xs font-mono font-bold uppercase tracking-wider text-er-text-secondary">
                Isolated Execution Pipeline
              </h2>
              {status && (
                <div className="flex items-center gap-3 text-xs font-mono">
                  <span className="text-er-text-secondary">
                    Stage: <strong className="text-er-text">{status.stage}</strong>
                  </span>
                  <span className="text-er-text-secondary">
                    Progress: <strong className="text-er-text">{status.progress_percent}%</strong>
                  </span>
                  {isRunning && (
                    <span className="flex items-center gap-1 text-blue-500 font-bold">
                      <span className="w-2 h-2 rounded-full bg-blue-500 animate-ping" />
                      <span>Executing</span>
                    </span>
                  )}
                </div>
              )}
            </div>
            <ProgressStepper currentStage={status?.stage || details?.stage || "initializing"} />
          </section>
        )}

        {/* Tabs & Content */}
        {(status || details) && (
          <>
            <div className="flex items-center gap-2 border-b-2 border-er-border pb-2">
              {(["overview", "traces", "report", "raw"] as const).map((tab) => (
                <button
                  key={tab}
                  onClick={() => setActiveTab(tab)}
                  className={`px-3.5 py-1.5 rounded-er-sm text-xs font-mono font-bold uppercase border-2 transition-all ${
                    activeTab === tab
                      ? "bg-er-accent text-er-text border-er-border shadow-er-sm"
                      : "bg-er-surface text-er-text-secondary border-transparent hover:border-er-border/40"
                  }`}
                >
                  {tab === "raw" ? "Raw Output" : tab}
                </button>
              ))}
            </div>

            {/* Tab Content */}
            {activeTab === "overview" && (
              <section className="neo-card p-6 space-y-4">
                <h2 className="font-display font-bold text-base text-er-text">Execution Summary</h2>
                {details ? (
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs font-mono">
                    <InfoRow label="Target Contract" value={details.contract_name || "—"} />
                    <InfoRow label="Result State" value={resultState || "—"} />
                    <InfoRow label="Test Framework" value={details.test_framework || "foundry"} />
                    <InfoRow label="Duration" value={details.duration_ms ? `${details.duration_ms} ms` : "—"} />
                    <InfoRow label="Gas Used" value={details.gas_used?.toLocaleString() || "—"} />
                    <InfoRow label="Deployed Address" value={details.deployed_contract_address || "Ephemeral Sandbox"} mono />
                    <InfoRow label="Deploy Tx Hash" value={details.deployment_transaction_hash || "—"} mono />
                    <InfoRow label="Finding ID" value={details.finding_id || "—"} mono />
                  </div>
                ) : (
                  <p className="text-er-text-secondary text-xs font-mono">Awaiting completion…</p>
                )}
                {details?.error_message && (
                  <div className="p-3 bg-er-danger/10 border-2 border-er-danger rounded-er-sm text-xs font-mono text-er-danger">
                    <strong>Error:</strong> {details.error_message}
                  </div>
                )}
              </section>
            )}

            {activeTab === "traces" && (
              <section className="neo-card p-6 space-y-3">
                <h2 className="font-display font-bold text-base text-er-text">Call Trace Explorer</h2>
                {traces.length > 0 ? (
                  <div className="p-4 bg-er-code-bg rounded-er-md border-2 border-er-border max-h-[500px] overflow-auto">
                    {traces.map((step, i) => (
                      <TraceNode key={i} step={step} />
                    ))}
                  </div>
                ) : (
                  <p className="text-er-text-secondary text-xs font-mono">
                    {isRunning ? "Traces will appear after execution completes…" : "No structured traces available."}
                  </p>
                )}
              </section>
            )}

            {activeTab === "report" && (
              <section className="neo-card p-6 space-y-3">
                <h2 className="font-display font-bold text-base text-er-text">Security Replay Report</h2>
                {markdownReport ? (
                  <div className="p-4 bg-er-code-bg rounded-er-md border-2 border-er-border max-h-[600px] overflow-auto whitespace-pre-wrap font-mono text-xs text-er-code-text">
                    {markdownReport}
                  </div>
                ) : (
                  <p className="text-er-text-secondary text-xs font-mono">
                    {isRunning ? "Report will be generated upon completion…" : "No report generated."}
                  </p>
                )}
              </section>
            )}

            {activeTab === "raw" && (
              <section className="neo-card p-6 space-y-3">
                <h2 className="font-display font-bold text-base text-er-text">Raw Forge Output</h2>
                <pre className="p-4 bg-er-code-bg text-emerald-400 font-mono text-xs rounded-er-md border-2 border-er-border max-h-[500px] overflow-auto whitespace-pre-wrap">
                  {rawStdout || details?.stdout || details?.execution_trace || (isRunning ? "Waiting for output…" : "No output captured.")}
                </pre>
                {(details?.stderr || details?.error_message) && (
                  <>
                    <h3 className="font-mono text-xs font-bold text-rose-500 mt-4 uppercase">Stderr / Diagnostics</h3>
                    <pre className="p-4 bg-rose-950/20 text-rose-300 font-mono text-xs rounded-er-md border-2 border-rose-900 max-h-[300px] overflow-auto whitespace-pre-wrap">
                      {details.stderr || details.error_message}
                    </pre>
                  </>
                )}
              </section>
            )}
          </>
        )}
      </div>
    </AppShell>
  );
}

function InfoRow({ label, value, mono }: { label: string; value: string; mono?: boolean }) {
  return (
    <div>
      <span className="text-er-text-secondary text-xs">{label}</span>
      <p className={`text-er-text font-bold text-xs ${mono ? "font-mono break-all" : ""}`}>{value}</p>
    </div>
  );
}

interface PageProps {
  params: Promise<{ id: string }>;
}


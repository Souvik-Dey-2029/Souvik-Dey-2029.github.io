"use client";

import React, { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import { AppShell } from "@/components/layout/AppShell";
import { Badge } from "@/components/ui/Badge";
import { getInvestigation, createReplay } from "@/lib/api";
import { InvestigationData } from "@/types";
import {
  ShieldAlert,
  Play,
  CheckCircle2,
  XCircle,
  HelpCircle,
  History,
  Terminal,
  FileCode2,
  ExternalLink,
  AlertTriangle,
  ArrowLeft,
  Cpu,
  Loader2
} from "lucide-react";

export default function InvestigationDetailPage() {
  const params = useParams();
  const router = useRouter();
  const findingId = typeof params?.id === "string" ? params.id : "";
  const [data, setData] = useState<InvestigationData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<"incidents" | "code" | "patch">("incidents");
  const [launchingReplay, setLaunchingReplay] = useState(false);

  const handleLaunchReplay = async () => {
    if (!findingId) return;
    try {
      setLaunchingReplay(true);
      const res = await createReplay({
        findingId: findingId,
      });
      if (res && res.id) {
        router.push(`/replays/${res.id}`);
      }
    } catch (err: any) {
      alert("Failed to initiate EVM replay: " + (err.message || String(err)));
    } finally {
      setLaunchingReplay(false);
    }
  };

  const loadData = async () => {
    if (!findingId) return;
    try {
      setLoading(true);
      setError(null);
      const res = await getInvestigation(findingId);
      setData(res);
    } catch (err: any) {
      setError(err.message || "Failed to load investigation data");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [findingId]);

  return (
    <AppShell>
      <div className="space-y-6 animate-fade-in-up">
        {/* Navigation Breadcrumb */}
        <div className="flex items-center gap-2">
          <Link
            href="/findings"
            className="text-xs font-mono font-bold text-er-text-secondary hover:text-er-text flex items-center gap-1"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            <span>Back to Findings</span>
          </Link>
        </div>

        {/* Header Bar */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b-2 border-er-border">
          <div className="space-y-1">
            <div className="flex items-center gap-2">
              <span className="text-xs font-mono font-bold text-er-text-secondary">
                Finding ID: {findingId ? findingId.slice(0, 8) : "N/A"}
              </span>
              {data?.finding && (
                <Badge variant={data.finding.severity as any}>
                  {data.finding.vulnerability_type}
                </Badge>
              )}
            </div>
            <h1 className="font-display text-2xl sm:text-3xl font-black text-er-text tracking-tight">
              {data?.finding ? data.finding.title : "Security Finding Investigation"}
            </h1>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={handleLaunchReplay}
              disabled={launchingReplay}
              className="neo-btn bg-er-accent text-er-text font-bold text-xs px-4 py-2 flex items-center gap-2 shadow-er-sm disabled:opacity-50 hover:bg-er-accent-dark transition-colors"
            >
              {launchingReplay ? (
                <Loader2 className="w-4 h-4 animate-spin" />
              ) : (
                <Cpu className="w-4 h-4" />
              )}
              <span>{launchingReplay ? "Launching Replay..." : "Replay in EVM Sandbox"}</span>
            </button>
          </div>
        </div>

        {/* Tab Selection */}
        <div className="flex items-center gap-2 border-b-2 border-er-border pb-2">
          <button
            onClick={() => setActiveTab("incidents")}
            className={`px-3 py-1.5 rounded-er-sm text-xs font-mono font-bold uppercase border-2 transition-all ${
              activeTab === "incidents"
                ? "bg-er-accent text-er-text border-er-border shadow-er-sm"
                : "bg-er-surface text-er-text-secondary border-transparent hover:border-er-border/40"
            }`}
          >
            Historical Exploit Intelligence
          </button>
          <button
            onClick={() => setActiveTab("code")}
            className={`px-3 py-1.5 rounded-er-sm text-xs font-mono font-bold uppercase border-2 transition-all ${
              activeTab === "code"
                ? "bg-er-accent text-er-text border-er-border shadow-er-sm"
                : "bg-er-surface text-er-text-secondary border-transparent hover:border-er-border/40"
            }`}
          >
            Vulnerable Code Context
          </button>
          <button
            onClick={() => setActiveTab("patch")}
            className={`px-3 py-1.5 rounded-er-sm text-xs font-mono font-bold uppercase border-2 transition-all ${
              activeTab === "patch"
                ? "bg-er-accent text-er-text border-er-border shadow-er-sm"
                : "bg-er-surface text-er-text-secondary border-transparent hover:border-er-border/40"
            }`}
          >
            Remediation Guidance
          </button>
        </div>

        {loading && (
          <div className="neo-card p-12 text-center font-mono text-xs text-er-text-secondary">
            Loading investigation evidence and correlating historical incident corpus...
          </div>
        )}

        {error && (
          <div className="neo-card p-6 bg-er-danger/10 border-2 border-er-danger text-center font-mono text-xs text-er-danger space-y-3">
            <div className="font-bold">{error}</div>
            <div className="text-[11px] text-er-text-secondary">
              Finding &quot;{findingId}&quot; could not be retrieved from the server.
            </div>
            <div className="flex items-center justify-center gap-3 pt-2">
              <button
                onClick={loadData}
                className="neo-btn bg-er-accent text-er-text font-bold text-xs px-3 py-1.5 shadow-er-sm"
              >
                Retry Request
              </button>
              <Link
                href="/findings"
                className="neo-btn bg-er-surface text-er-text font-bold text-xs px-3 py-1.5 border border-er-border shadow-er-sm"
              >
                View Findings List
              </Link>
            </div>
          </div>
        )}

        {/* TAB 1: HISTORICAL EXPLOIT INTELLIGENCE */}
        {!loading && !error && activeTab === "incidents" && (
          <div className="space-y-6">
            {(!data?.historical_evidence || data.historical_evidence.length === 0) ? (
              <div className="neo-card p-8 text-center space-y-2">
                <div className="font-display font-bold text-base text-er-text">
                  No Relevant Historical Incidents Matched
                </div>
                <p className="text-xs font-mono text-er-text-secondary max-w-lg mx-auto">
                  The current vulnerability pattern does not sufficiently match any documented incident in the curated exploit corpus.
                  No unsupported or speculative exploit parallels are presented.
                </p>
              </div>
            ) : (
              data.historical_evidence.map((item, idx) => (
                <div key={item.incident_id || idx} className="neo-card p-6 space-y-4">
                  {/* Incident Header */}
                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 pb-3 border-b-2 border-er-border">
                    <div className="flex items-center gap-2">
                      <History className="w-5 h-5 text-er-accent-dark" />
                      <span className="font-display font-bold text-lg text-er-text">
                        {item.incident_name}
                      </span>
                    </div>
                    <div className="flex items-center gap-2">
                      <span
                        className={`text-xs font-mono font-bold uppercase px-2.5 py-0.5 rounded-er-sm border-2 ${
                          item.match_strength === "STRONG"
                            ? "bg-er-danger text-white border-er-border"
                            : item.match_strength === "WEAK"
                            ? "bg-er-warning text-er-text border-er-border"
                            : "bg-er-surface text-er-text-secondary border-er-border"
                        }`}
                      >
                        {item.match_strength || "CORRELATED"} MATCH
                      </span>
                      <span className="text-xs font-mono text-er-text-secondary">
                        Relevance: {item.similarity_score}
                      </span>
                    </div>
                  </div>

                  {/* Why it matches */}
                  {item.why_it_matches && (
                    <div className="p-3 bg-er-surface-alt border border-er-border rounded-er-sm space-y-1">
                      <div className="text-xs font-mono font-bold text-er-text uppercase">
                        Correlation Rationale:
                      </div>
                      <p className="text-xs text-er-text-secondary font-medium leading-relaxed">
                        {item.why_it_matches}
                      </p>
                    </div>
                  )}

                  {/* Root Cause & Attack Mechanism */}
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div className="p-4 bg-er-surface border border-er-border rounded-er-sm space-y-1">
                      <div className="text-xs font-mono font-bold text-er-danger uppercase">
                        Historical Root Cause:
                      </div>
                      <p className="text-xs text-er-text-secondary leading-relaxed">
                        {item.root_cause || item.summary}
                      </p>
                    </div>

                    <div className="p-4 bg-er-surface border border-er-border rounded-er-sm space-y-1">
                      <div className="text-xs font-mono font-bold text-er-text uppercase">
                        Attack Mechanism:
                      </div>
                      <p className="text-xs text-er-text-secondary leading-relaxed">
                        {item.attack_mechanism || "State corruption and exploitation via un-synchronized callback pathway."}
                      </p>
                    </div>
                  </div>

                  {/* Preconditions Evaluation Table */}
                  {item.preconditions && item.preconditions.length > 0 && (
                    <div className="space-y-2 pt-2">
                      <div className="text-xs font-mono font-bold text-er-text uppercase">
                        Attack Preconditions Evaluation:
                      </div>
                      <div className="space-y-2">
                        {item.preconditions.map((p, pIdx) => (
                          <div
                            key={pIdx}
                            className="p-3 bg-er-surface-alt border border-er-border rounded-er-sm flex items-start gap-3"
                          >
                            {p.status === "verified" ? (
                              <CheckCircle2 className="w-4 h-4 text-emerald-500 shrink-0 mt-0.5" />
                            ) : p.status === "missing" ? (
                              <XCircle className="w-4 h-4 text-rose-500 shrink-0 mt-0.5" />
                            ) : (
                              <HelpCircle className="w-4 h-4 text-amber-500 shrink-0 mt-0.5" />
                            )}
                            <div className="space-y-1 text-xs font-mono flex-1">
                              <div className="flex items-center gap-2 flex-wrap">
                                <span
                                  className={`text-[10px] font-bold uppercase px-1.5 py-0.2 rounded border ${
                                    p.status === "verified"
                                      ? "bg-emerald-500/10 text-emerald-600 border-emerald-500/30"
                                      : p.status === "missing"
                                      ? "bg-rose-500/10 text-rose-600 border-rose-500/30"
                                      : "bg-amber-500/10 text-amber-600 border-amber-500/30"
                                  }`}
                                >
                                  {p.status}
                                </span>

                                {p.evidence_type && (
                                  <span className="text-[9px] font-bold uppercase px-1 py-0.2 rounded bg-er-surface border border-er-border text-er-text-secondary">
                                    {p.evidence_type === "DIRECT_SOURCE_EVIDENCE"
                                      ? "Direct Source Evidence"
                                      : p.evidence_type === "HEURISTIC_INDICATION"
                                      ? "Heuristic Indication"
                                      : "Unknown Condition"}
                                  </span>
                                )}

                                <span className="text-er-text font-bold">{p.description}</span>
                              </div>
                              {p.evidence && (
                                <p className="text-[11px] text-er-text-secondary pl-0.5">
                                  {p.evidence}
                                </p>
                              )}
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Mitigation Guidance & Evidence Links */}
                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pt-3 border-t border-er-border text-xs font-mono">
                    <div className="text-er-text-secondary">
                      <span className="font-bold text-er-text">Mitigation: </span>
                      {item.mitigation}
                    </div>

                    {item.evidence_urls && item.evidence_urls.length > 0 && (
                      <div className="flex items-center gap-3 shrink-0">
                        {item.evidence_urls.map((url, uIdx) => (
                          <a
                            key={uIdx}
                            href={url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="neo-btn bg-er-surface border border-er-border px-2 py-1 text-[11px] font-bold flex items-center gap-1 hover:bg-er-accent"
                          >
                            <span>Reference #{uIdx + 1}</span>
                            <ExternalLink className="w-3 h-3" />
                          </a>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
              ))
            )}
          </div>
        )}

        {/* TAB 2: CODE CONTEXT */}
        {!loading && !error && activeTab === "code" && (
          <div className="neo-card p-6 space-y-4">
            <h2 className="font-display font-bold text-base text-er-text">
              Source Code Context (Lines {data?.affected_code?.start_line || 1} - {data?.affected_code?.end_line || 1})
            </h2>
            <pre className="p-4 bg-er-code-bg text-er-code-text font-mono text-xs rounded-er-md border-2 border-er-border overflow-x-auto">
              <code>{data?.affected_code?.code_snippet || "No source code snippet available."}</code>
            </pre>
          </div>
        )}

        {/* TAB 3: REMEDIATION */}
        {!loading && !error && activeTab === "patch" && (
          <div className="neo-card p-6 space-y-4">
            <h2 className="font-display font-bold text-base text-er-text">
              Remediation Plan
            </h2>
            <p className="text-xs text-er-text-secondary font-medium">
              {data?.remediation.summary}
            </p>
            {data?.remediation.suggested_diff && (
              <pre className="p-4 bg-er-code-bg text-er-code-text font-mono text-xs rounded-er-md border-2 border-er-border overflow-x-auto whitespace-pre">
                <code>{data.remediation.suggested_diff}</code>
              </pre>
            )}
          </div>
        )}
      </div>
    </AppShell>
  );
}

"use client";

import React, { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import { AppShell } from "@/components/layout/AppShell";
import { Badge } from "@/components/ui/Badge";
import { getInvestigation, createReplay, explainFindingWithAi, recommendFixWithAi } from "@/lib/api";
import { InvestigationData, VulnerabilityExplanationResponse, FixRecommendationResponse } from "@/types";
import {
  ShieldAlert,
  CheckCircle2,
  XCircle,
  HelpCircle,
  ExternalLink,
  ArrowLeft,
  Cpu,
  Loader2,
  Sparkles,
  Wrench,
  Copy,
  Check,
  AlertTriangle,
  FileCode,
  Info
} from "lucide-react";

export default function InvestigationDetailPage() {
  const params = useParams();
  const router = useRouter();
  const findingId = typeof params?.id === "string" ? params.id : "";
  const [data, setData] = useState<InvestigationData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<"incidents" | "code" | "patch" | "ai_explain">("incidents");
  const [launchingReplay, setLaunchingReplay] = useState(false);

  // Gemini Feature 1: Vulnerability Explanation state
  const [aiExplanation, setAiExplanation] = useState<VulnerabilityExplanationResponse | null>(null);
  const [loadingExplain, setLoadingExplain] = useState(false);
  const [explainError, setExplainError] = useState<string | null>(null);

  // Gemini Feature 2: Fix Recommendation state
  const [aiFix, setAiFix] = useState<FixRecommendationResponse | null>(null);
  const [loadingFix, setLoadingFix] = useState(false);
  const [fixError, setFixError] = useState<string | null>(null);
  const [copiedCode, setCopiedCode] = useState(false);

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
    } catch (err: unknown) {
      const e = err as Error;
      alert("Failed to initiate EVM replay: " + (e.message || String(err)));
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
    } catch (err: unknown) {
      const e = err as Error;
      setError(e.message || "Failed to load investigation data");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [findingId]);

  // Handler for Feature 1: Explain with AI
  const handleExplainWithAi = async () => {
    if (!findingId) return;
    try {
      setLoadingExplain(true);
      setExplainError(null);
      const result = await explainFindingWithAi(findingId);
      setAiExplanation(result);
      setActiveTab("ai_explain");
    } catch (err: unknown) {
      const e = err as Error;
      setExplainError(e.message || "Failed to generate AI explanation. Please check your Gemini API key.");
    } finally {
      setLoadingExplain(false);
    }
  };

  // Handler for Feature 2: Suggest Fix with AI
  const handleSuggestFixWithAi = async () => {
    if (!findingId) return;
    try {
      setLoadingFix(true);
      setFixError(null);
      const result = await recommendFixWithAi(findingId);
      setAiFix(result);
      setActiveTab("patch");
    } catch (err: unknown) {
      const e = err as Error;
      setFixError(e.message || "Failed to generate AI fix recommendation. Please check your Gemini API key.");
    } finally {
      setLoadingFix(false);
    }
  };

  const handleCopyCode = async (code: string) => {
    try {
      await navigator.clipboard.writeText(code);
      setCopiedCode(true);
      setTimeout(() => setCopiedCode(false), 2000);
    } catch {
      // Fallback
    }
  };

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

          {/* Action Buttons: Explain with AI, Suggest Fix with AI, Replay */}
          <div className="flex items-center flex-wrap gap-2">
            <button
              onClick={handleExplainWithAi}
              disabled={loadingExplain || loading}
              className="neo-btn bg-er-surface border-2 border-er-border text-er-text font-bold text-xs px-3.5 py-2 flex items-center gap-1.5 shadow-er-sm disabled:opacity-50 hover:bg-er-surface-alt transition-colors"
              title="Explain this Slither vulnerability using Gemini"
            >
              {loadingExplain ? (
                <Loader2 className="w-3.5 h-3.5 animate-spin text-purple-600" />
              ) : (
                <Sparkles className="w-3.5 h-3.5 text-purple-600" />
              )}
              <span>{loadingExplain ? "Explaining..." : "Explain with AI"}</span>
            </button>

            <button
              onClick={handleSuggestFixWithAi}
              disabled={loadingFix || loading}
              className="neo-btn bg-er-surface border-2 border-er-border text-er-text font-bold text-xs px-3.5 py-2 flex items-center gap-1.5 shadow-er-sm disabled:opacity-50 hover:bg-er-surface-alt transition-colors"
              title="Suggest a safe code fix using Gemini"
            >
              {loadingFix ? (
                <Loader2 className="w-3.5 h-3.5 animate-spin text-emerald-600" />
              ) : (
                <Wrench className="w-3.5 h-3.5 text-emerald-600" />
              )}
              <span>{loadingFix ? "Synthesizing Fix..." : "Suggest Fix with AI"}</span>
            </button>

            <button
              onClick={handleLaunchReplay}
              disabled={launchingReplay || loading}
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
        <div className="flex items-center gap-2 border-b-2 border-er-border pb-2 overflow-x-auto">
          <button
            onClick={() => setActiveTab("incidents")}
            className={`px-3 py-1.5 rounded-er-sm text-xs font-mono font-bold uppercase border-2 transition-all shrink-0 ${
              activeTab === "incidents"
                ? "bg-er-accent text-er-text border-er-border shadow-er-sm"
                : "bg-er-surface text-er-text-secondary border-transparent hover:border-er-border/40"
            }`}
          >
            Historical Exploit Intelligence
          </button>
          <button
            onClick={() => setActiveTab("code")}
            className={`px-3 py-1.5 rounded-er-sm text-xs font-mono font-bold uppercase border-2 transition-all shrink-0 ${
              activeTab === "code"
                ? "bg-er-accent text-er-text border-er-border shadow-er-sm"
                : "bg-er-surface text-er-text-secondary border-transparent hover:border-er-border/40"
            }`}
          >
            Vulnerable Code Context
          </button>
          <button
            onClick={() => setActiveTab("patch")}
            className={`px-3 py-1.5 rounded-er-sm text-xs font-mono font-bold uppercase border-2 transition-all shrink-0 ${
              activeTab === "patch"
                ? "bg-er-accent text-er-text border-er-border shadow-er-sm"
                : "bg-er-surface text-er-text-secondary border-transparent hover:border-er-border/40"
            }`}
          >
            Remediation Guidance
          </button>
          <button
            onClick={() => setActiveTab("ai_explain")}
            className={`px-3 py-1.5 rounded-er-sm text-xs font-mono font-bold uppercase border-2 transition-all shrink-0 flex items-center gap-1.5 ${
              activeTab === "ai_explain"
                ? "bg-purple-100 text-purple-900 border-purple-400 shadow-er-sm"
                : "bg-er-surface text-er-text-secondary border-transparent hover:border-er-border/40"
            }`}
          >
            <Sparkles className="w-3.5 h-3.5 text-purple-600" />
            <span>AI Explanation {aiExplanation && "✓"}</span>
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
                      <ShieldAlert className="w-5 h-5 text-er-danger shrink-0" />
                      <span className="font-display font-bold text-sm sm:text-base text-er-text">
                        {item.incident_name}
                      </span>
                    </div>
                    <div className="flex items-center gap-2">
                      <span
                        className={`text-[10px] font-mono font-bold uppercase px-2 py-0.5 rounded-er-sm border ${
                          item.match_strength === "STRONG"
                            ? "bg-rose-500/10 text-rose-600 border-rose-500/30"
                            : "bg-amber-500/10 text-amber-600 border-amber-500/30"
                        }`}
                      >
                        {item.match_strength} MATCH ({Math.round(item.similarity_score * 100)}%)
                      </span>
                      <span className="text-[10px] font-mono text-er-text-secondary border border-er-border px-1.5 py-0.5 rounded-er-sm">
                        {item.vulnerability_category}
                      </span>
                    </div>
                  </div>

                  {/* Root Cause & Attack Mechanism */}
                  <div className="space-y-2">
                    <div className="space-y-1">
                      <div className="text-xs font-mono font-bold text-er-text uppercase">
                        Historical Root Cause:
                      </div>
                      <p className="text-xs text-er-text-secondary leading-relaxed">
                        {item.root_cause}
                      </p>
                    </div>

                    <div className="space-y-1 pt-1">
                      <div className="text-xs font-mono font-bold text-er-text uppercase">
                        Attack Vector &amp; Mechanism:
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
          <div className="space-y-4">
            <div className="neo-card p-6 space-y-4">
              <div className="flex items-center justify-between">
                <h2 className="font-display font-bold text-base text-er-text flex items-center gap-2">
                  <FileCode className="w-4 h-4 text-er-accent-dark" />
                  <span>Source Code Context (Lines {data?.affected_code?.start_line || 1} - {data?.affected_code?.end_line || 1})</span>
                </h2>
                {!aiExplanation && (
                  <button
                    onClick={handleExplainWithAi}
                    disabled={loadingExplain}
                    className="neo-btn bg-purple-50 text-purple-900 border border-purple-300 text-xs font-bold px-3 py-1 flex items-center gap-1.5 shadow-er-sm hover:bg-purple-100"
                  >
                    {loadingExplain ? <Loader2 className="w-3 h-3 animate-spin" /> : <Sparkles className="w-3 h-3 text-purple-600" />}
                    <span>Explain with AI</span>
                  </button>
                )}
              </div>
              <pre className="p-4 bg-er-code-bg text-er-code-text font-mono text-xs rounded-er-md border-2 border-er-border overflow-x-auto">
                <code>{data?.affected_code?.code_snippet || "No source code snippet available."}</code>
              </pre>
            </div>
          </div>
        )}

        {/* TAB 3: REMEDIATION (Includes Feature 2: Suggest Fix with AI) */}
        {!loading && !error && activeTab === "patch" && (
          <div className="space-y-6">
            {/* Rule-based Standard Remediation */}
            <div className="neo-card p-6 space-y-4">
              <div className="flex items-center justify-between">
                <h2 className="font-display font-bold text-base text-er-text">
                  Standard Remediation Guidance
                </h2>
                {!aiFix && (
                  <button
                    onClick={handleSuggestFixWithAi}
                    disabled={loadingFix}
                    className="neo-btn bg-emerald-50 text-emerald-900 border border-emerald-300 text-xs font-bold px-3 py-1 flex items-center gap-1.5 shadow-er-sm hover:bg-emerald-100"
                  >
                    {loadingFix ? <Loader2 className="w-3 h-3 animate-spin" /> : <Sparkles className="w-3 h-3 text-emerald-600" />}
                    <span>Suggest Fix with AI</span>
                  </button>
                )}
              </div>
              <p className="text-xs text-er-text-secondary font-medium">
                {data?.remediation.summary}
              </p>
              {data?.remediation.suggested_diff && (
                <pre className="p-4 bg-er-code-bg text-er-code-text font-mono text-xs rounded-er-md border-2 border-er-border overflow-x-auto whitespace-pre">
                  <code>{data.remediation.suggested_diff}</code>
                </pre>
              )}
            </div>

            {/* Error banner for Fix */}
            {fixError && (
              <div className="neo-card p-4 bg-er-danger/10 border-2 border-er-danger text-xs font-mono text-er-danger flex items-center justify-between">
                <span>{fixError}</span>
                <button
                  onClick={handleSuggestFixWithAi}
                  className="neo-btn bg-er-surface border border-er-border px-2.5 py-1 text-[11px] font-bold"
                >
                  Retry
                </button>
              </div>
            )}

            {/* AI Fix Recommendation Card */}
            {aiFix && (
              <div className="neo-card p-6 border-2 border-emerald-400 bg-emerald-50/20 space-y-5 animate-fade-in-up">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 pb-3 border-b-2 border-emerald-200">
                  <div className="flex items-center gap-2">
                    <Sparkles className="w-5 h-5 text-emerald-600" />
                    <span className="font-display font-bold text-base text-emerald-950">
                      AI Fix Recommendation (Gemini Assistant)
                    </span>
                  </div>
                  <span className="text-[10px] font-mono font-bold uppercase px-2 py-0.5 rounded-er-sm bg-emerald-100 text-emerald-800 border border-emerald-300">
                    AI Suggested • Not Empirically Verified
                  </span>
                </div>

                <div className="space-y-4">
                  {/* Root Cause */}
                  <div>
                    <div className="text-xs font-mono font-bold text-er-text uppercase">Root Cause Analysis</div>
                    <p className="text-xs text-er-text-secondary leading-relaxed pt-1">{aiFix.root_cause}</p>
                  </div>

                  {/* Recommended Remediation */}
                  <div>
                    <div className="text-xs font-mono font-bold text-er-text uppercase">Recommended Remediation</div>
                    <p className="text-xs text-er-text-secondary leading-relaxed pt-1">{aiFix.recommended_remediation}</p>
                  </div>

                  {/* Suggested Code Snippet */}
                  <div className="space-y-2">
                    <div className="flex items-center justify-between">
                      <div className="text-xs font-mono font-bold text-emerald-900 uppercase">Suggested Corrected Solidity Code</div>
                      <button
                        onClick={() => handleCopyCode(aiFix.suggested_code)}
                        className="neo-btn bg-er-surface border border-er-border text-xs px-2.5 py-1 flex items-center gap-1 shadow-er-sm hover:bg-er-surface-alt"
                      >
                        {copiedCode ? <Check className="w-3.5 h-3.5 text-emerald-600" /> : <Copy className="w-3.5 h-3.5 text-er-text-secondary" />}
                        <span>{copiedCode ? "Copied" : "Copy Code"}</span>
                      </button>
                    </div>
                    <pre className="p-4 bg-er-code-bg text-emerald-400 font-mono text-xs rounded-er-md border-2 border-emerald-400/40 overflow-x-auto whitespace-pre">
                      <code>{aiFix.suggested_code}</code>
                    </pre>
                  </div>

                  {/* Explanation of Changes */}
                  <div>
                    <div className="text-xs font-mono font-bold text-er-text uppercase">Explanation of Changes</div>
                    <p className="text-xs text-er-text-secondary leading-relaxed pt-1">{aiFix.explanation_of_changes}</p>
                  </div>

                  {/* Side Effects & Compatibility */}
                  <div>
                    <div className="text-xs font-mono font-bold text-er-text uppercase">Potential Side Effects &amp; Compatibility Considerations</div>
                    <p className="text-xs text-er-text-secondary leading-relaxed pt-1">{aiFix.side_effects_and_compatibility}</p>
                  </div>

                  {/* Safety & Verification Notice */}
                  <div className="p-3.5 bg-amber-500/10 border-2 border-amber-400/40 rounded-er-sm text-xs font-mono text-amber-900 flex items-start gap-2.5">
                    <AlertTriangle className="w-4 h-4 text-amber-600 shrink-0 mt-0.5" />
                    <div>
                      <div className="font-bold">Empirical Safety Notice:</div>
                      <p className="text-[11px] text-amber-800 pt-0.5 leading-relaxed">{aiFix.verification_notice}</p>
                    </div>
                  </div>
                </div>
              </div>
            )}
          </div>
        )}

        {/* TAB 4: FEATURE 1 — AI VULNERABILITY EXPLANATION */}
        {!loading && !error && activeTab === "ai_explain" && (
          <div className="space-y-6">
            {!aiExplanation && !loadingExplain && !explainError && (
              <div className="neo-card p-10 text-center space-y-4">
                <Sparkles className="w-10 h-10 text-purple-600 mx-auto" />
                <div className="font-display font-bold text-base text-er-text">
                  Get Plain-Language Vulnerability Explanation with Gemini
                </div>
                <p className="text-xs font-mono text-er-text-secondary max-w-md mx-auto">
                  Gemini analyzes this Slither static finding and the relevant source lines to explain why the code is vulnerable,
                  how an attacker could exploit it, potential consequences, and why this finding matters.
                </p>
                <button
                  onClick={handleExplainWithAi}
                  className="neo-btn bg-purple-600 text-white font-bold text-xs px-5 py-2.5 shadow-er-sm hover:bg-purple-700 transition-colors"
                >
                  Generate AI Explanation
                </button>
              </div>
            )}

            {loadingExplain && (
              <div className="neo-card p-12 text-center space-y-3">
                <Loader2 className="w-8 h-8 animate-spin text-purple-600 mx-auto" />
                <div className="font-display font-bold text-sm text-er-text">Analyzing vulnerability with Gemini...</div>
                <p className="text-xs font-mono text-er-text-secondary">Referencing source lines and detector definitions.</p>
              </div>
            )}

            {explainError && (
              <div className="neo-card p-6 bg-er-danger/10 border-2 border-er-danger text-center font-mono text-xs text-er-danger space-y-3">
                <div className="font-bold">AI Explanation Failed</div>
                <p className="text-[11px] text-er-text-secondary">{explainError}</p>
                <button
                  onClick={handleExplainWithAi}
                  className="neo-btn bg-er-surface border border-er-border text-er-text font-bold text-xs px-3 py-1.5"
                >
                  Retry
                </button>
              </div>
            )}

            {aiExplanation && (
              <div className="neo-card p-6 border-2 border-purple-400 bg-purple-50/20 space-y-5 animate-fade-in-up">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 pb-3 border-b-2 border-purple-200">
                  <div className="flex items-center gap-2">
                    <Sparkles className="w-5 h-5 text-purple-600" />
                    <span className="font-display font-bold text-base text-purple-950">
                      Vulnerability Explanation (Gemini Assistant)
                    </span>
                  </div>
                  <div className="flex items-center gap-2">
                    {aiExplanation.referenced_lines && aiExplanation.referenced_lines.length > 0 && (
                      <span className="text-[10px] font-mono font-bold px-2 py-0.5 rounded-er-sm bg-purple-100 text-purple-800 border border-purple-300">
                        Lines Referenced: {aiExplanation.referenced_lines.join(", ")}
                      </span>
                    )}
                    <span className="text-[10px] font-mono font-bold uppercase px-2 py-0.5 rounded-er-sm bg-purple-100 text-purple-800 border border-purple-300">
                      AI Generated
                    </span>
                  </div>
                </div>

                <div className="space-y-4 text-xs">
                  {/* Summary */}
                  <div>
                    <div className="font-mono font-bold text-er-text uppercase text-[11px]">Overview</div>
                    <p className="text-er-text-secondary leading-relaxed pt-1 text-xs sm:text-sm font-medium">
                      {aiExplanation.summary}
                    </p>
                  </div>

                  {/* Why Vulnerable */}
                  <div className="p-3.5 bg-er-surface-alt border border-purple-200 rounded-er-sm space-y-1">
                    <div className="font-mono font-bold text-purple-900 uppercase text-[11px]">Why the Code is Vulnerable</div>
                    <p className="text-er-text-secondary leading-relaxed font-mono text-[11px]">
                      {aiExplanation.why_vulnerable}
                    </p>
                  </div>

                  {/* Exploit Scenario */}
                  <div className="space-y-1">
                    <div className="font-mono font-bold text-er-text uppercase text-[11px]">How an Attacker Could Exploit This</div>
                    <p className="text-er-text-secondary leading-relaxed">
                      {aiExplanation.exploit_scenario}
                    </p>
                  </div>

                  {/* Consequences */}
                  <div className="space-y-1">
                    <div className="font-mono font-bold text-er-text uppercase text-[11px]">Potential Consequences</div>
                    <p className="text-er-text-secondary leading-relaxed">
                      {aiExplanation.consequences}
                    </p>
                  </div>

                  {/* Importance */}
                  <div className="space-y-1">
                    <div className="font-mono font-bold text-er-text uppercase text-[11px]">Why This Finding Matters</div>
                    <p className="text-er-text-secondary leading-relaxed">
                      {aiExplanation.importance}
                    </p>
                  </div>

                  {/* Disclaimer banner */}
                  <div className="p-3 bg-purple-100/60 border border-purple-300 rounded-er-sm text-[11px] font-mono text-purple-900 flex items-center gap-2">
                    <Info className="w-4 h-4 text-purple-600 shrink-0" />
                    <span>{aiExplanation.disclaimer}</span>
                  </div>
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </AppShell>
  );
}

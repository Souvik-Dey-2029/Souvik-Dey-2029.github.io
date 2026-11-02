"use client";

import React, { useEffect, useState, Suspense } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import {
  ArrowLeft,
  ShieldAlert,
  History,
  FileCode2,
  Terminal,
  CheckCircle2,
  AlertTriangle,
  Play,
  RotateCcw,
  Check,
  X,
  ExternalLink,
} from "lucide-react";
import { Navbar } from "@/components/ui/Navbar";
import { Sidebar } from "@/components/ui/Sidebar";
import { SeverityBadge, VerificationBadge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { api } from "@/lib/api";
import type { InvestigationData, VerificationStatus } from "@/types";

function InvestigationWorkspaceContent() {
  const params = useParams();
  const router = useRouter();
  const findingId = params?.id as string;

  const [data, setData] = useState<InvestigationData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [updatingStatus, setUpdatingStatus] = useState(false);

  const fetchInvestigation = async () => {
    if (!findingId) return;
    setLoading(true);
    try {
      const inv = await api.getInvestigation(findingId);
      setData(inv);
    } catch (err: any) {
      setError(err.message || "Failed to load investigation details");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchInvestigation();
  }, [findingId]);

  const handleUpdateStatus = async (newStatus: VerificationStatus) => {
    if (!data) return;
    setUpdatingStatus(true);
    try {
      await api.updateFindingStatus(data.finding.id, newStatus);
      await fetchInvestigation();
    } catch (err: any) {
      alert(err.message || "Failed to update status");
    } finally {
      setUpdatingStatus(false);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-[#0B0D12] text-[#F4F6FA] flex flex-col">
        <Navbar />
        <div className="flex flex-1">
          <Sidebar />
          <div className="flex-1 flex items-center justify-center">
            <div className="text-center space-y-3">
              <div className="w-8 h-8 border-2 border-indigo-500 border-t-transparent rounded-full animate-spin mx-auto" />
              <p className="text-xs text-[#929BAA]">Loading investigation workspace...</p>
            </div>
          </div>
        </div>
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="min-h-screen bg-[#0B0D12] text-[#F4F6FA] flex flex-col">
        <Navbar />
        <div className="flex flex-1">
          <Sidebar />
          <div className="flex-1 p-8 text-center max-w-md mx-auto my-auto">
            <AlertTriangle className="w-10 h-10 text-red-400 mx-auto mb-3" />
            <h2 className="text-base font-semibold text-[#F4F6FA]">Investigation Not Found</h2>
            <p className="text-xs text-[#929BAA] mt-1">{error || "Finding record does not exist."}</p>
            <Button
              variant="outline"
              size="sm"
              onClick={() => router.push("/findings")}
              className="mt-4 text-xs"
            >
              <ArrowLeft className="w-3.5 h-3.5 mr-1" /> Back to Findings
            </Button>
          </div>
        </div>
      </div>
    );
  }

  const { finding, affected_code, explanation, historical_evidence, attack_preconditions, related_patterns, test_execution, remediation } = data;

  return (
    <div className="min-h-screen bg-[#0B0D12] text-[#F4F6FA] flex flex-col">
      <Navbar />
      <div className="flex flex-1">
        <Sidebar />
        <main className="flex-1 p-6 sm:p-8 max-w-6xl overflow-y-auto">
          {/* Back Navigation & Actions */}
          <div className="flex items-center justify-between pb-4 border-b border-[#232836] mb-6">
            <div className="flex items-center gap-3">
              <Link
                href="/findings"
                className="p-1.5 rounded bg-[#171B24] border border-[#232836] text-[#929BAA] hover:text-[#F4F6FA] transition-colors"
              >
                <ArrowLeft className="w-4 h-4" />
              </Link>
              <div>
                <span className="text-[11px] font-mono uppercase text-[#929BAA]">
                  Investigation Workspace
                </span>
                <h1 className="text-lg font-bold text-[#F4F6FA] tracking-tight">
                  {finding.title}
                </h1>
              </div>
            </div>

            {/* Verification Status Controls */}
            <div className="flex items-center gap-2">
              <span className="text-xs text-[#929BAA] mr-1">Mark:</span>
              <button
                disabled={updatingStatus}
                onClick={() => handleUpdateStatus("verified")}
                className={`px-2.5 py-1 rounded text-xs font-medium border flex items-center gap-1 transition-colors ${
                  finding.verification_status === "verified"
                    ? "bg-emerald-950/60 border-emerald-700 text-emerald-300"
                    : "bg-[#171B24] border-[#232836] text-[#929BAA] hover:text-[#F4F6FA]"
                }`}
              >
                <Check className="w-3.5 h-3.5" /> Verified
              </button>

              <button
                disabled={updatingStatus}
                onClick={() => handleUpdateStatus("needs_review")}
                className={`px-2.5 py-1 rounded text-xs font-medium border flex items-center gap-1 transition-colors ${
                  finding.verification_status === "needs_review"
                    ? "bg-amber-950/60 border-amber-700 text-amber-300"
                    : "bg-[#171B24] border-[#232836] text-[#929BAA] hover:text-[#F4F6FA]"
                }`}
              >
                <RotateCcw className="w-3.5 h-3.5" /> Needs Review
              </button>

              <button
                disabled={updatingStatus}
                onClick={() => handleUpdateStatus("disproved")}
                className={`px-2.5 py-1 rounded text-xs font-medium border flex items-center gap-1 transition-colors ${
                  finding.verification_status === "disproved"
                    ? "bg-slate-800 border-slate-600 text-slate-300"
                    : "bg-[#171B24] border-[#232836] text-[#929BAA] hover:text-[#F4F6FA]"
                }`}
              >
                <X className="w-3.5 h-3.5" /> Disproved
              </button>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* Left 2 Columns: Code, Explanation, Historical Corpus */}
            <div className="lg:col-span-2 space-y-6">
              {/* 1. Finding Overview Card */}
              <div className="p-5 rounded-lg bg-[#11141B] border border-[#232836]">
                <div className="flex flex-wrap items-center gap-2 mb-3">
                  <SeverityBadge severity={finding.severity} />
                  <VerificationBadge status={finding.verification_status} />
                  <span className="text-xs font-mono text-[#929BAA] bg-[#171B24] px-2 py-0.5 rounded border border-[#232836]">
                    Category: {finding.vulnerability_type}
                  </span>
                  <span className="text-xs font-mono text-[#929BAA] bg-[#171B24] px-2 py-0.5 rounded border border-[#232836]">
                    Target: {finding.file_path}:{finding.line_number || "global"}
                  </span>
                </div>
                <p className="text-xs text-[#F4F6FA] leading-relaxed">
                  {finding.description}
                </p>
              </div>

              {/* 2. Affected Code Snippet */}
              <div className="rounded-lg bg-[#11141B] border border-[#232836] overflow-hidden">
                <div className="px-4 py-2.5 bg-[#171B24] border-b border-[#232836] flex items-center justify-between text-xs">
                  <div className="flex items-center gap-2 font-mono text-[#F4F6FA]">
                    <FileCode2 className="w-3.5 h-3.5 text-indigo-400" />
                    <span>{finding.file_path}</span>
                    {finding.line_number && (
                      <span className="text-indigo-400">: line {finding.line_number}</span>
                    )}
                  </div>
                  <span className="text-[11px] text-[#929BAA] font-mono">AST Extracted Window</span>
                </div>
                <div className="p-4 bg-[#0E1118] overflow-x-auto">
                  <pre className="text-xs font-mono text-slate-300 leading-relaxed">
                    {affected_code?.code_snippet || "// Code window unavailable for this finding"}
                  </pre>
                </div>
              </div>

              {/* 3. Deep Technical Explanation */}
              <div className="p-5 rounded-lg bg-[#11141B] border border-[#232836]">
                <h3 className="text-xs font-semibold text-[#F4F6FA] uppercase font-mono tracking-wider mb-2">
                  Technical Vulnerability Analysis
                </h3>
                <p className="text-xs text-[#929BAA] leading-relaxed">
                  {explanation}
                </p>
              </div>

              {/* 4. Historical Exploit Evidence */}
              <div className="p-5 rounded-lg bg-[#11141B] border border-[#232836]">
                <div className="flex items-center justify-between mb-4 pb-2 border-b border-[#232836]">
                  <div className="flex items-center gap-2">
                    <History className="w-4 h-4 text-indigo-400" />
                    <h3 className="text-xs font-semibold text-[#F4F6FA] uppercase font-mono tracking-wider">
                      Corpus Match: Historical Exploit Intelligence
                    </h3>
                  </div>
                  <span className="text-[10px] font-mono text-[#929BAA] bg-[#171B24] px-1.5 py-0.5 rounded border border-[#232836]">
                    Vetted Incident Corpus
                  </span>
                </div>

                {historical_evidence.length === 0 ? (
                  <div className="py-6 text-center text-xs text-[#929BAA]">
                    <p>No exact historical exploit signature match registered in corpus.</p>
                  </div>
                ) : (
                  <div className="space-y-4">
                    {historical_evidence.map((item, idx) => (
                      <div
                        key={idx}
                        className="p-3.5 rounded-md bg-[#0E1118] border border-[#232836]"
                      >
                        <div className="flex items-center justify-between gap-2 mb-1.5">
                          <span className="text-xs font-semibold text-[#F4F6FA]">
                            {item.incident_name}
                          </span>
                          <span className="text-[11px] font-mono text-indigo-400 bg-indigo-950/40 px-2 py-0.5 rounded border border-indigo-800/50">
                            Similarity: {(item.similarity_score * 100).toFixed(0)}%
                          </span>
                        </div>
                        <p className="text-xs text-[#929BAA] leading-relaxed mb-2">
                          {item.summary}
                        </p>
                        <div className="pt-2 border-t border-[#232836]/60 text-[11px]">
                          <span className="text-slate-400 font-medium">Historical Mitigation: </span>
                          <span className="text-indigo-300">{item.mitigation}</span>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              {/* 5. Remediation Recommendation & Code Diff */}
              <div className="p-5 rounded-lg bg-[#11141B] border border-[#232836]">
                <h3 className="text-xs font-semibold text-[#F4F6FA] uppercase font-mono tracking-wider mb-2">
                  Remediation Guidance
                </h3>
                <p className="text-xs text-[#929BAA] mb-3">
                  {remediation.summary}
                </p>
                {remediation.suggested_diff && (
                  <div className="rounded border border-[#232836] bg-[#0E1118] p-3 text-xs font-mono">
                    <pre className="text-slate-300 leading-relaxed whitespace-pre-wrap">
                      {remediation.suggested_diff}
                    </pre>
                  </div>
                )}
              </div>
            </div>

            {/* Right Column: Preconditions, Patterns, Controlled Test Replay */}
            <div className="space-y-6">
              {/* Attack Preconditions */}
              <div className="p-5 rounded-lg bg-[#11141B] border border-[#232836]">
                <h3 className="text-xs font-semibold text-[#F4F6FA] uppercase font-mono tracking-wider mb-3">
                  Attack Preconditions
                </h3>
                <ul className="space-y-2">
                  {attack_preconditions.map((prec, i) => (
                    <li key={i} className="text-xs text-[#929BAA] flex items-start gap-2">
                      <span className="w-1.5 h-1.5 rounded-full bg-red-400 mt-1.5 shrink-0" />
                      <span>{prec}</span>
                    </li>
                  ))}
                </ul>
              </div>

              {/* Related Patterns */}
              <div className="p-5 rounded-lg bg-[#11141B] border border-[#232836]">
                <h3 className="text-xs font-semibold text-[#F4F6FA] uppercase font-mono tracking-wider mb-3">
                  Related Vulnerability Patterns
                </h3>
                <div className="space-y-2">
                  {related_patterns.map((pat, i) => (
                    <div
                      key={i}
                      className="p-2 rounded bg-[#171B24] border border-[#232836] text-xs text-[#F4F6FA] font-mono"
                    >
                      {pat}
                    </div>
                  ))}
                </div>
              </div>

              {/* Controlled Test Execution (Foundry Sandbox) */}
              <div className="p-5 rounded-lg bg-[#11141B] border border-[#232836]">
                <div className="flex items-center justify-between mb-3">
                  <div className="flex items-center gap-2">
                    <Terminal className="w-4 h-4 text-indigo-400" />
                    <h3 className="text-xs font-semibold text-[#F4F6FA] uppercase font-mono tracking-wider">
                      Controlled Test Replay
                    </h3>
                  </div>
                  <span className="text-[10px] font-mono text-amber-400 bg-amber-950/40 px-1.5 py-0.5 rounded border border-amber-800/40">
                    Sandbox
                  </span>
                </div>

                <p className="text-xs text-[#929BAA] leading-relaxed mb-4">
                  Framework: <span className="text-[#F4F6FA] font-mono">{test_execution.test_framework}</span>
                </p>

                <div className="p-3 rounded bg-[#0E1118] border border-[#232836] text-[11px] font-mono text-[#929BAA] space-y-1 mb-4">
                  <p>Harness: {test_execution.exploit_harness_available ? "Ready (Corpus-derived)" : "Standard Invariant"}</p>
                  <p>Network: Isolated / Local Anvil (Egress blocked)</p>
                  <p>Status: {test_execution.test_status}</p>
                </div>

                <Button
                  size="sm"
                  variant="secondary"
                  className="w-full text-xs"
                  onClick={() => alert("Controlled test harness queued for local worker.")}
                >
                  <Play className="w-3.5 h-3.5 mr-1 text-indigo-400" />
                  Execute Sandbox Replay
                </Button>
              </div>
            </div>
          </div>
        </main>
      </div>
    </div>
  );
}

export default function InvestigationWorkspacePage() {
  return (
    <Suspense
      fallback={
        <div className="min-h-screen bg-[#0B0D12] text-[#F4F6FA] flex items-center justify-center text-xs font-mono">
          Loading investigation...
        </div>
      }
    >
      <InvestigationWorkspaceContent />
    </Suspense>
  );
}

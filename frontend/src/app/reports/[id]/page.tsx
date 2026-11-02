"use client";

import React, { useEffect, useState, Suspense } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import {
  ShieldAlert,
  ArrowLeft,
  FileCode2,
  Calendar,
  AlertTriangle,
  ExternalLink,
  Printer,
  History,
} from "lucide-react";
import { Navbar } from "@/components/ui/Navbar";
import { Sidebar } from "@/components/ui/Sidebar";
import { SeverityBadge, VerificationBadge } from "@/components/ui/Badge";
import { StatusIndicator } from "@/components/ui/StatusIndicator";
import { Button } from "@/components/ui/Button";
import { api } from "@/lib/api";
import { formatDate } from "@/lib/utils";
import type { ReportSummary } from "@/types";

function SecurityReportContent() {
  const params = useParams();
  const router = useRouter();
  const analysisId = params?.id as string;

  const [report, setReport] = useState<ReportSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!analysisId) return;
    setLoading(true);
    api.getReport(analysisId)
      .then((data) => setReport(data))
      .catch((err: any) => setError(err.message || "Failed to load audit report."))
      .finally(() => setLoading(false));
  }, [analysisId]);

  if (loading) {
    return (
      <div className="min-h-screen bg-[#0B0D12] text-[#F4F6FA] flex flex-col">
        <Navbar />
        <div className="flex flex-1">
          <Sidebar />
          <div className="flex-1 flex items-center justify-center">
            <div className="text-center space-y-3">
              <div className="w-8 h-8 border-2 border-indigo-500 border-t-transparent rounded-full animate-spin mx-auto" />
              <p className="text-xs text-[#929BAA]">Generating security report...</p>
            </div>
          </div>
        </div>
      </div>
    );
  }

  if (error || !report) {
    return (
      <div className="min-h-screen bg-[#0B0D12] text-[#F4F6FA] flex flex-col">
        <Navbar />
        <div className="flex flex-1">
          <Sidebar />
          <div className="flex-1 p-8 text-center max-w-md mx-auto my-auto">
            <AlertTriangle className="w-10 h-10 text-red-400 mx-auto mb-3" />
            <h2 className="text-base font-semibold text-[#F4F6FA]">Report Not Found</h2>
            <p className="text-xs text-[#929BAA] mt-1">{error || "Analysis report does not exist."}</p>
            <Button
              variant="outline"
              size="sm"
              onClick={() => router.push("/analyses")}
              className="mt-4 text-xs"
            >
              <ArrowLeft className="w-3.5 h-3.5 mr-1" /> Back to Analyses
            </Button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-[#0B0D12] text-[#F4F6FA] flex flex-col">
      <Navbar />
      <div className="flex flex-1">
        <Sidebar />
        <main className="flex-1 p-6 sm:p-8 max-w-5xl overflow-y-auto">
          {/* Top Bar */}
          <div className="flex items-center justify-between pb-6 border-b border-[#232836] mb-6">
            <div className="flex items-center gap-3">
              <Link
                href="/analyses"
                className="p-1.5 rounded bg-[#171B24] border border-[#232836] text-[#929BAA] hover:text-[#F4F6FA] transition-colors"
              >
                <ArrowLeft className="w-4 h-4" />
              </Link>
              <div>
                <span className="text-[11px] font-mono uppercase text-[#929BAA]">
                  Audit Report
                </span>
                <h1 className="text-lg font-bold text-[#F4F6FA] tracking-tight">
                  {report.contract_name} Security Assessment
                </h1>
              </div>
            </div>

            <Button
              variant="outline"
              size="sm"
              onClick={() => window.print()}
              className="text-xs"
            >
              <Printer className="w-3.5 h-3.5 mr-1.5" /> Print / Export
            </Button>
          </div>

          {/* Report Metadata Banner */}
          <div className="p-5 rounded-lg bg-[#11141B] border border-[#232836] mb-6 grid grid-cols-2 sm:grid-cols-4 gap-4">
            <div>
              <span className="text-[11px] text-[#929BAA] block mb-1">Target Project</span>
              <span className="text-xs font-semibold text-[#F4F6FA]">{report.project_name}</span>
            </div>
            <div>
              <span className="text-[11px] text-[#929BAA] block mb-1">Compiler Target</span>
              <span className="text-xs font-mono text-[#F4F6FA]">v{report.compiler_version}</span>
            </div>
            <div>
              <span className="text-[11px] text-[#929BAA] block mb-1">Audit Status</span>
              <StatusIndicator status={report.status} />
            </div>
            <div>
              <span className="text-[11px] text-[#929BAA] block mb-1">Completion Date</span>
              <span className="text-xs text-[#F4F6FA]">
                {report.completed_at ? formatDate(report.completed_at) : "In Progress"}
              </span>
            </div>
          </div>

          {/* Severity Breakdown Grid */}
          <div className="grid grid-cols-2 sm:grid-cols-5 gap-3 mb-8">
            <div className="p-3.5 rounded bg-[#11141B] border border-red-900/40 text-center">
              <span className="text-xs text-red-400 font-medium block">Critical</span>
              <span className="text-2xl font-bold text-red-400 font-mono">{report.critical_count}</span>
            </div>
            <div className="p-3.5 rounded bg-[#11141B] border border-orange-900/40 text-center">
              <span className="text-xs text-orange-400 font-medium block">High</span>
              <span className="text-2xl font-bold text-orange-400 font-mono">{report.high_count}</span>
            </div>
            <div className="p-3.5 rounded bg-[#11141B] border border-amber-900/40 text-center">
              <span className="text-xs text-amber-400 font-medium block">Medium</span>
              <span className="text-2xl font-bold text-amber-400 font-mono">{report.medium_count}</span>
            </div>
            <div className="p-3.5 rounded bg-[#11141B] border border-blue-900/40 text-center">
              <span className="text-xs text-blue-400 font-medium block">Low</span>
              <span className="text-2xl font-bold text-blue-400 font-mono">{report.low_count}</span>
            </div>
            <div className="p-3.5 rounded bg-[#11141B] border border-[#232836] text-center">
              <span className="text-xs text-slate-400 font-medium block">Info</span>
              <span className="text-2xl font-bold text-slate-300 font-mono">{report.informational_count}</span>
            </div>
          </div>

          {/* Detailed Findings Section */}
          <div className="space-y-4">
            <div className="flex items-center justify-between pb-2 border-b border-[#232836]">
              <h2 className="text-sm font-semibold text-[#F4F6FA] uppercase font-mono tracking-wider">
                Vulnerability Findings ({report.findings.length})
              </h2>
            </div>

            {report.findings.length === 0 ? (
              <div className="py-8 text-center text-xs text-[#929BAA] bg-[#11141B] rounded-lg border border-[#232836]">
                No vulnerabilities detected in this contract.
              </div>
            ) : (
              report.findings.map((f, index) => (
                <div
                  key={f.id}
                  className="p-5 rounded-lg bg-[#11141B] border border-[#232836] space-y-3"
                >
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <div className="flex items-center gap-2">
                      <span className="text-xs font-mono font-semibold text-[#929BAA]">
                        #{index + 1}
                      </span>
                      <SeverityBadge severity={f.severity} />
                      <VerificationBadge status={f.verification_status} />
                      <h3 className="text-sm font-semibold text-[#F4F6FA]">
                        {f.title}
                      </h3>
                    </div>

                    <Link
                      href={`/investigations/${f.id}`}
                      className="text-xs text-indigo-400 hover:text-indigo-300 inline-flex items-center gap-1 font-medium"
                    >
                      Investigation Workspace <ExternalLink className="w-3 h-3" />
                    </Link>
                  </div>

                  <p className="text-xs text-[#929BAA] leading-relaxed">
                    {f.description}
                  </p>

                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3 pt-2 text-[11px] font-mono">
                    <div className="p-2.5 rounded bg-[#0E1118] border border-[#232836]">
                      <span className="text-[#929BAA] block text-[10px] uppercase">Location</span>
                      <span className="text-[#F4F6FA]">
                        {f.file_path} {f.line_number && `: Line ${f.line_number}`}
                      </span>
                    </div>

                    <div className="p-2.5 rounded bg-[#0E1118] border border-[#232836]">
                      <span className="text-[#929BAA] block text-[10px] uppercase">Category</span>
                      <span className="text-[#F4F6FA]">{f.vulnerability_type}</span>
                    </div>
                  </div>

                  {f.historical_reference && (
                    <div className="p-3 rounded bg-[#171B24] border border-[#232836] text-xs">
                      <span className="text-indigo-300 font-semibold block mb-0.5">
                        Historical Exploit Incident Reference:
                      </span>
                      <span className="text-[#929BAA]">{f.historical_reference}</span>
                    </div>
                  )}

                  {f.remediation_guidance && (
                    <div className="text-xs pt-1">
                      <span className="text-slate-300 font-medium">Remediation: </span>
                      <span className="text-[#929BAA]">{f.remediation_guidance}</span>
                    </div>
                  )}
                </div>
              ))
            )}
          </div>

          {/* Scope Limitations Disclaimer */}
          <div className="mt-12 p-4 rounded-lg bg-[#0E1118] border border-[#232836] text-xs text-[#929BAA] space-y-1">
            <p className="font-semibold text-[#F4F6FA]">Scope & Security Disclaimer</p>
            <p className="text-[11px] leading-relaxed">
              Automated static analysis and historical exploit correlation provide rapid vulnerability detection, but do not replace formal mathematical verification or multi-firm manual code audits. Never deploy smart contracts to mainnet without comprehensive testnet testing and economic invariant review.
            </p>
          </div>
        </main>
      </div>
    </div>
  );
}

export default function SecurityReportPage() {
  return (
    <Suspense
      fallback={
        <div className="min-h-screen bg-[#0B0D12] text-[#F4F6FA] flex items-center justify-center text-xs font-mono">
          Loading report...
        </div>
      }
    >
      <SecurityReportContent />
    </Suspense>
  );
}

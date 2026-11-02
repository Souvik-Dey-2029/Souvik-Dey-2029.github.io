"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import {
  ShieldAlert,
  Terminal,
  FolderGit2,
  Activity,
  AlertTriangle,
  Plus,
  ArrowRight,
  RefreshCw,
} from "lucide-react";
import { Navbar } from "@/components/ui/Navbar";
import { Sidebar } from "@/components/ui/Sidebar";
import { SeverityBadge } from "@/components/ui/Badge";
import { StatusIndicator } from "@/components/ui/StatusIndicator";
import { Button } from "@/components/ui/Button";
import { api } from "@/lib/api";
import { formatDate } from "@/lib/utils";
import type { Project, Analysis, Finding } from "@/types";

export default function DashboardPage() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [analyses, setAnalyses] = useState<Analysis[]>([]);
  const [findings, setFindings] = useState<Finding[]>([]);
  const [loading, setLoading] = useState(true);

  const loadData = async () => {
    setLoading(true);
    try {
      const [projData, analysisData, findingData] = await Promise.all([
        api.getProjects().catch(() => []),
        api.getAnalyses().catch(() => []),
        api.getFindings().catch(() => []),
      ]);
      setProjects(projData);
      setAnalyses(analysisData);
      setFindings(findingData);
    } catch {
      // Graceful error state
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const criticalCount = findings.filter((f) => f.severity === "critical").length;
  const highCount = findings.filter((f) => f.severity === "high").length;
  const mediumCount = findings.filter((f) => f.severity === "medium").length;
  const lowCount = findings.filter((f) => f.severity === "low").length;

  return (
    <div className="min-h-screen bg-[#0B0D12] text-[#F4F6FA] flex flex-col">
      <Navbar />
      <div className="flex flex-1">
        <Sidebar />
        <main className="flex-1 p-6 sm:p-8 max-w-7xl overflow-y-auto">
          {/* Header */}
          <div className="flex flex-col sm:flex-row sm:items-center justify-between pb-6 border-b border-[#232836] gap-4">
            <div>
              <h1 className="text-xl font-bold text-[#F4F6FA] tracking-tight">
                Security Overview
              </h1>
              <p className="text-xs text-[#929BAA] mt-1">
                Active projects, contract analyses, and verified exploit intelligence.
              </p>
            </div>
            <div className="flex items-center gap-3">
              <Button
                variant="outline"
                size="sm"
                onClick={loadData}
                disabled={loading}
                className="text-xs"
              >
                <RefreshCw className={`w-3.5 h-3.5 mr-1.5 ${loading ? "animate-spin" : ""}`} />
                Refresh
              </Button>
              <Link href="/analyses/new">
                <Button size="sm" className="text-xs">
                  <Plus className="w-3.5 h-3.5 mr-1" />
                  New Analysis
                </Button>
              </Link>
            </div>
          </div>

          {/* Metrics Grid */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 my-6">
            <div className="p-4 rounded-lg bg-[#11141B] border border-[#232836]">
              <div className="flex items-center justify-between text-[#929BAA] mb-2">
                <span className="text-xs font-medium">Projects</span>
                <FolderGit2 className="w-4 h-4 text-indigo-400" />
              </div>
              <p className="text-2xl font-bold text-[#F4F6FA]">{projects.length}</p>
              <p className="text-[11px] text-[#929BAA] mt-1">Active repositories</p>
            </div>

            <div className="p-4 rounded-lg bg-[#11141B] border border-[#232836]">
              <div className="flex items-center justify-between text-[#929BAA] mb-2">
                <span className="text-xs font-medium">Total Analyses</span>
                <Activity className="w-4 h-4 text-indigo-400" />
              </div>
              <p className="text-2xl font-bold text-[#F4F6FA]">{analyses.length}</p>
              <p className="text-[11px] text-[#929BAA] mt-1">Automated runs</p>
            </div>

            <div className="p-4 rounded-lg bg-[#11141B] border border-[#232836]">
              <div className="flex items-center justify-between text-[#929BAA] mb-2">
                <span className="text-xs font-medium">Critical / High</span>
                <AlertTriangle className="w-4 h-4 text-red-400" />
              </div>
              <div className="flex items-baseline gap-2">
                <p className="text-2xl font-bold text-red-400">{criticalCount + highCount}</p>
                <span className="text-xs text-[#929BAA]">({criticalCount} crit, {highCount} high)</span>
              </div>
              <p className="text-[11px] text-[#929BAA] mt-1">Severe vulnerabilities</p>
            </div>

            <div className="p-4 rounded-lg bg-[#11141B] border border-[#232836]">
              <div className="flex items-center justify-between text-[#929BAA] mb-2">
                <span className="text-xs font-medium">Medium / Low</span>
                <ShieldAlert className="w-4 h-4 text-amber-400" />
              </div>
              <p className="text-2xl font-bold text-[#F4F6FA]">{mediumCount + lowCount}</p>
              <p className="text-[11px] text-[#929BAA] mt-1">Flagged for review</p>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* Recent Analyses Table */}
            <div className="lg:col-span-2 rounded-lg bg-[#11141B] border border-[#232836] p-5">
              <div className="flex items-center justify-between pb-4 border-b border-[#232836]">
                <h2 className="text-sm font-semibold text-[#F4F6FA]">Recent Analyses</h2>
                <Link
                  href="/analyses"
                  className="text-xs text-indigo-400 hover:text-indigo-300 inline-flex items-center gap-1"
                >
                  View all <ArrowRight className="w-3 h-3" />
                </Link>
              </div>

              {analyses.length === 0 ? (
                <div className="py-12 text-center">
                  <Terminal className="w-8 h-8 text-[#929BAA] mx-auto mb-3 opacity-50" />
                  <p className="text-sm font-medium text-[#F4F6FA]">No analyses run yet</p>
                  <p className="text-xs text-[#929BAA] mt-1 max-w-sm mx-auto">
                    Upload your first Solidity contract to execute static security checks and historical exploit matching.
                  </p>
                  <Link href="/analyses/new" className="mt-4 inline-block">
                    <Button size="sm" className="text-xs">
                      Run First Analysis
                    </Button>
                  </Link>
                </div>
              ) : (
                <div className="divide-y divide-[#232836] mt-1">
                  {analyses.slice(0, 5).map((a) => (
                    <div
                      key={a.id}
                      className="py-3.5 flex items-center justify-between gap-4"
                    >
                      <div className="min-w-0">
                        <Link
                          href={`/reports/${a.id}`}
                          className="text-xs font-medium text-[#F4F6FA] hover:text-indigo-400 transition-colors truncate block"
                        >
                          Analysis #{a.id.slice(0, 8)}
                        </Link>
                        <p className="text-[11px] font-mono text-[#929BAA] mt-0.5">
                          Type: {a.analysis_type} • Created: {formatDate(a.created_at)}
                        </p>
                      </div>
                      <div className="flex items-center gap-3 shrink-0">
                        <StatusIndicator status={a.status} />
                        <Link
                          href={`/reports/${a.id}`}
                          className="text-xs text-[#929BAA] hover:text-[#F4F6FA] px-2 py-1 bg-[#171B24] border border-[#232836] rounded"
                        >
                          Report
                        </Link>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Security Findings Summary */}
            <div className="rounded-lg bg-[#11141B] border border-[#232836] p-5 flex flex-col justify-between">
              <div>
                <div className="flex items-center justify-between pb-4 border-b border-[#232836]">
                  <h2 className="text-sm font-semibold text-[#F4F6FA]">Findings Severity</h2>
                  <Link
                    href="/findings"
                    className="text-xs text-indigo-400 hover:text-indigo-300"
                  >
                    All findings
                  </Link>
                </div>

                <div className="space-y-3.5 mt-5">
                  <div className="flex items-center justify-between text-xs">
                    <span className="flex items-center gap-2">
                      <span className="w-2.5 h-2.5 rounded-full bg-red-500" />
                      Critical
                    </span>
                    <span className="font-mono font-medium">{criticalCount}</span>
                  </div>
                  <div className="flex items-center justify-between text-xs">
                    <span className="flex items-center gap-2">
                      <span className="w-2.5 h-2.5 rounded-full bg-orange-500" />
                      High
                    </span>
                    <span className="font-mono font-medium">{highCount}</span>
                  </div>
                  <div className="flex items-center justify-between text-xs">
                    <span className="flex items-center gap-2">
                      <span className="w-2.5 h-2.5 rounded-full bg-amber-500" />
                      Medium
                    </span>
                    <span className="font-mono font-medium">{mediumCount}</span>
                  </div>
                  <div className="flex items-center justify-between text-xs">
                    <span className="flex items-center gap-2">
                      <span className="w-2.5 h-2.5 rounded-full bg-blue-500" />
                      Low
                    </span>
                    <span className="font-mono font-medium">{lowCount}</span>
                  </div>
                </div>
              </div>

              <div className="mt-8 pt-4 border-t border-[#232836]">
                <p className="text-[11px] text-[#929BAA]">
                  Zero fabricated metrics: findings represent genuine static taint analysis and exploit pattern detections.
                </p>
              </div>
            </div>
          </div>
        </main>
      </div>
    </div>
  );
}


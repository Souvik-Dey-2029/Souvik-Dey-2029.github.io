"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import {
  Activity,
  Plus,
  RefreshCw,
  ArrowRight,
  Terminal,
  FileCode2,
} from "lucide-react";
import { Navbar } from "@/components/ui/Navbar";
import { Sidebar } from "@/components/ui/Sidebar";
import { StatusIndicator } from "@/components/ui/StatusIndicator";
import { Button } from "@/components/ui/Button";
import { api } from "@/lib/api";
import { formatDate } from "@/lib/utils";
import type { Analysis } from "@/types";

export default function AnalysesPage() {
  const [analyses, setAnalyses] = useState<Analysis[]>([]);
  const [loading, setLoading] = useState(true);

  const fetchAnalyses = async () => {
    setLoading(true);
    try {
      const data = await api.getAnalyses();
      setAnalyses(data);
    } catch {
      // Graceful error state
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAnalyses();
  }, []);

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
                Security Analyses
              </h1>
              <p className="text-xs text-[#929BAA] mt-1">
                Historical record of static scans, AST passes, and exploit correlation jobs.
              </p>
            </div>
            <div className="flex items-center gap-3">
              <Button
                variant="outline"
                size="sm"
                onClick={fetchAnalyses}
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

          {/* Analyses Table */}
          {analyses.length === 0 && !loading ? (
            <div className="mt-12 py-16 text-center border border-dashed border-[#232836] rounded-lg bg-[#11141B]/40">
              <Terminal className="w-10 h-10 text-[#929BAA] mx-auto mb-3 opacity-50" />
              <h3 className="text-sm font-semibold text-[#F4F6FA]">No analyses recorded</h3>
              <p className="text-xs text-[#929BAA] mt-1 max-w-sm mx-auto">
                Launch your first analysis run to scan a Solidity contract and inspect exploit patterns.
              </p>
              <Link href="/analyses/new" className="mt-4 inline-block">
                <Button size="sm" className="text-xs">
                  Run New Analysis
                </Button>
              </Link>
            </div>
          ) : (
            <div className="mt-6 bg-[#11141B] border border-[#232836] rounded-lg overflow-hidden">
              <table className="w-full text-left text-xs">
                <thead className="bg-[#171B24] border-b border-[#232836] text-[#929BAA] uppercase font-mono">
                  <tr>
                    <th className="py-3 px-4 font-medium">Analysis ID</th>
                    <th className="py-3 px-4 font-medium">Pipeline Type</th>
                    <th className="py-3 px-4 font-medium">Status</th>
                    <th className="py-3 px-4 font-medium">Current Stage</th>
                    <th className="py-3 px-4 font-medium">Executed At</th>
                    <th className="py-3 px-4 font-medium text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#232836]">
                  {analyses.map((a) => (
                    <tr key={a.id} className="hover:bg-[#171B24]/50 transition-colors">
                      <td className="py-3.5 px-4 font-mono font-medium text-[#F4F6FA]">
                        #{a.id.slice(0, 8)}
                      </td>
                      <td className="py-3.5 px-4 text-[#929BAA] font-medium capitalize">
                        {a.analysis_type.replace(/_/g, " ")}
                      </td>
                      <td className="py-3.5 px-4">
                        <StatusIndicator status={a.status} />
                      </td>
                      <td className="py-3.5 px-4 text-[#929BAA] font-mono text-[11px]">
                        {a.job?.current_stage || "Completed"}
                      </td>
                      <td className="py-3.5 px-4 text-[#929BAA]">
                        {formatDate(a.created_at)}
                      </td>
                      <td className="py-3.5 px-4 text-right">
                        <Link
                          href={`/reports/${a.id}`}
                          className="inline-flex items-center gap-1 text-indigo-400 hover:text-indigo-300 font-medium"
                        >
                          View Report <ArrowRight className="w-3.5 h-3.5" />
                        </Link>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </main>
      </div>
    </div>
  );
}


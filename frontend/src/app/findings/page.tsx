"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import {
  AlertTriangle,
  Search,
  Filter,
  RefreshCw,
  ExternalLink,
  ShieldCheck,
  FileCode2,
} from "lucide-react";
import { Navbar } from "@/components/ui/Navbar";
import { Sidebar } from "@/components/ui/Sidebar";
import { SeverityBadge, VerificationBadge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { api } from "@/lib/api";
import { formatDate } from "@/lib/utils";
import type { Finding, Severity, VerificationStatus } from "@/types";

export default function FindingsPage() {
  const [findings, setFindings] = useState<Finding[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState("");
  const [severityFilter, setSeverityFilter] = useState<string>("all");
  const [statusFilter, setStatusFilter] = useState<string>("all");

  const fetchFindings = async () => {
    setLoading(true);
    try {
      const data = await api.getFindings();
      setFindings(data);
    } catch {
      // Handle error gracefully
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchFindings();
  }, []);

  const filteredFindings = findings.filter((f) => {
    const matchesSearch =
      f.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
      f.vulnerability_type.toLowerCase().includes(searchQuery.toLowerCase()) ||
      f.file_path.toLowerCase().includes(searchQuery.toLowerCase());

    const matchesSeverity =
      severityFilter === "all" || f.severity.toLowerCase() === severityFilter.toLowerCase();

    const matchesStatus =
      statusFilter === "all" ||
      f.verification_status.toLowerCase() === statusFilter.toLowerCase();

    return matchesSearch && matchesSeverity && matchesStatus;
  });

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
                Security Findings
              </h1>
              <p className="text-xs text-[#929BAA] mt-1">
                Discovered vulnerabilities, tainted execution flows, and verification statuses.
              </p>
            </div>
            <Button
              variant="outline"
              size="sm"
              onClick={fetchFindings}
              disabled={loading}
              className="text-xs self-start sm:self-auto"
            >
              <RefreshCw className={`w-3.5 h-3.5 mr-1.5 ${loading ? "animate-spin" : ""}`} />
              Refresh
            </Button>
          </div>

          {/* Filter Bar */}
          <div className="my-6 grid grid-cols-1 sm:grid-cols-3 gap-3">
            <div className="relative">
              <Search className="w-4 h-4 text-[#929BAA] absolute left-3 top-2.5" />
              <input
                type="text"
                placeholder="Search findings, types, or contracts..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="w-full bg-[#11141B] border border-[#232836] rounded-md pl-9 pr-3 py-2 text-xs text-[#F4F6FA] placeholder-[#475266] focus:outline-none focus:border-indigo-500"
              />
            </div>

            <div>
              <select
                value={severityFilter}
                onChange={(e) => setSeverityFilter(e.target.value)}
                className="w-full bg-[#11141B] border border-[#232836] rounded-md px-3 py-2 text-xs text-[#F4F6FA] focus:outline-none focus:border-indigo-500"
              >
                <option value="all">All Severities</option>
                <option value="critical">Critical</option>
                <option value="high">High</option>
                <option value="medium">Medium</option>
                <option value="low">Low</option>
                <option value="informational">Informational</option>
              </select>
            </div>

            <div>
              <select
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value)}
                className="w-full bg-[#11141B] border border-[#232836] rounded-md px-3 py-2 text-xs text-[#F4F6FA] focus:outline-none focus:border-indigo-500"
              >
                <option value="all">All Verification Statuses</option>
                <option value="verified">Verified</option>
                <option value="needs_review">Needs Review</option>
                <option value="unverified">Unverified</option>
                <option value="disproved">Disproved</option>
              </select>
            </div>
          </div>

          {/* Findings Table */}
          {filteredFindings.length === 0 && !loading ? (
            <div className="py-16 text-center border border-dashed border-[#232836] rounded-lg bg-[#11141B]/40">
              <ShieldCheck className="w-10 h-10 text-[#929BAA] mx-auto mb-3 opacity-50" />
              <h3 className="text-sm font-semibold text-[#F4F6FA]">No findings matched</h3>
              <p className="text-xs text-[#929BAA] mt-1">
                Try modifying your search or severity filters.
              </p>
            </div>
          ) : (
            <div className="bg-[#11141B] border border-[#232836] rounded-lg overflow-hidden">
              <table className="w-full text-left text-xs">
                <thead className="bg-[#171B24] border-b border-[#232836] text-[#929BAA] uppercase font-mono">
                  <tr>
                    <th className="py-3 px-4 font-medium">Severity</th>
                    <th className="py-3 px-4 font-medium">Finding Title</th>
                    <th className="py-3 px-4 font-medium">Category</th>
                    <th className="py-3 px-4 font-medium">Contract & Line</th>
                    <th className="py-3 px-4 font-medium">Verification</th>
                    <th className="py-3 px-4 font-medium text-right">Investigation</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#232836]">
                  {filteredFindings.map((f) => (
                    <tr
                      key={f.id}
                      className="hover:bg-[#171B24]/50 transition-colors"
                    >
                      <td className="py-3.5 px-4">
                        <SeverityBadge severity={f.severity} />
                      </td>
                      <td className="py-3.5 px-4">
                        <Link
                          href={`/investigations/${f.id}`}
                          className="font-medium text-[#F4F6FA] hover:text-indigo-400 transition-colors block"
                        >
                          {f.title}
                        </Link>
                        <p className="text-[11px] text-[#929BAA] mt-0.5 line-clamp-1">
                          {f.description}
                        </p>
                      </td>
                      <td className="py-3.5 px-4 text-[#929BAA] font-medium">
                        {f.vulnerability_type}
                      </td>
                      <td className="py-3.5 px-4 font-mono text-[11px] text-[#929BAA]">
                        <span className="text-[#F4F6FA]">{f.file_path}</span>
                        {f.line_number && (
                          <span className="text-indigo-400"> :L{f.line_number}</span>
                        )}
                      </td>
                      <td className="py-3.5 px-4">
                        <VerificationBadge status={f.verification_status} />
                      </td>
                      <td className="py-3.5 px-4 text-right">
                        <Link
                          href={`/investigations/${f.id}`}
                          className="inline-flex items-center gap-1 text-indigo-400 hover:text-indigo-300 font-medium"
                        >
                          Deep Dive <ExternalLink className="w-3.5 h-3.5" />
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


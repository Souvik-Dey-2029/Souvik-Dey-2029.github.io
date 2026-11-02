"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import {
  Database,
  History,
  Terminal,
  ShieldAlert,
  Search,
  ExternalLink,
  RefreshCw,
  AlertCircle,
  FileCode2,
} from "lucide-react";
import { Navbar } from "@/components/ui/Navbar";
import { Sidebar } from "@/components/ui/Sidebar";
import { Button } from "@/components/ui/Button";
import { api } from "@/lib/api";
import type { ExploitIncident } from "@/types";

export default function KnowledgeBasePage() {
  const [incidents, setIncidents] = useState<ExploitIncident[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedCategory, setSelectedCategory] = useState<string>("All");
  const [searchQuery, setSearchQuery] = useState<string>("");
  const [expandedId, setExpandedId] = useState<string | null>(null);

  const fetchIncidents = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.getIncidents();
      setIncidents(data);
    } catch (err: any) {
      setError(err.message || "Failed to load incidents from database");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchIncidents();
  }, []);

  const categories = ["All", "Reentrancy", "Access Control", "Oracle Manipulation"];

  const filteredIncidents = incidents.filter((inc) => {
    const matchesCategory =
      selectedCategory === "All" ||
      inc.vulnerability_category.toLowerCase().includes(selectedCategory.toLowerCase());
    const matchesSearch =
      searchQuery === "" ||
      inc.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      inc.root_cause.toLowerCase().includes(searchQuery.toLowerCase()) ||
      inc.incident_id.toLowerCase().includes(searchQuery.toLowerCase());
    return matchesCategory && matchesSearch;
  });

  return (
    <div className="min-h-screen bg-[#0B0D12] text-[#F4F6FA] flex flex-col">
      <Navbar />
      <div className="flex flex-1">
        <Sidebar />
        <main className="flex-1 p-6 sm:p-8 max-w-6xl overflow-y-auto">
          {/* Header */}
          <div className="pb-6 border-b border-[#232836] flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-xl font-bold text-[#F4F6FA] tracking-tight">
                  Historical Exploit Intelligence Corpus
                </h1>
                <span className="text-[10px] font-mono uppercase bg-indigo-950/40 border border-indigo-800/40 text-indigo-400 px-2 py-0.5 rounded">
                  Live Database
                </span>
              </div>
              <p className="text-xs text-[#929BAA] mt-1">
                Curated Web3 exploit corpus containing root causes, attack preconditions, Foundry replay harnesses, and mitigations.
              </p>
            </div>
            <Button
              variant="outline"
              size="sm"
              onClick={fetchIncidents}
              disabled={loading}
              className="text-xs"
            >
              <RefreshCw className={`w-3.5 h-3.5 mr-1.5 ${loading ? "animate-spin" : ""}`} />
              Refresh
            </Button>
          </div>

          {/* RAG Architecture Box */}
          <div className="my-6 p-5 rounded-lg bg-[#11141B] border border-[#232836]">
            <div className="flex items-center gap-2 mb-2">
              <Database className="w-4 h-4 text-indigo-400" />
              <h2 className="text-xs font-semibold text-[#F4F6FA] uppercase font-mono tracking-wider">
                Hybrid Retrieval & Exploit Correlation
              </h2>
            </div>
            <p className="text-xs text-[#929BAA] leading-relaxed">
              ExploitReplay indexes post-mortems and proof-of-concept attack scripts using hybrid search (BM25 keyword matching + semantic embeddings). Each incident includes documented preconditions and reusable Foundry regression templates.
            </p>
          </div>

          {/* Filters & Search */}
          <div className="flex flex-col sm:flex-row items-center justify-between gap-3 mb-6">
            <div className="flex items-center gap-1.5 overflow-x-auto w-full sm:w-auto">
              {categories.map((cat) => (
                <button
                  key={cat}
                  onClick={() => setSelectedCategory(cat)}
                  className={`px-3 py-1.5 rounded-md text-xs font-medium transition-colors ${
                    selectedCategory === cat
                      ? "bg-indigo-600 text-white"
                      : "bg-[#171B24] text-[#929BAA] hover:text-[#F4F6FA] border border-[#232836]"
                  }`}
                >
                  {cat}
                </button>
              ))}
            </div>

            <div className="relative w-full sm:w-64">
              <Search className="w-3.5 h-3.5 absolute left-3 top-1/2 -translate-y-1/2 text-[#929BAA]" />
              <input
                type="text"
                placeholder="Search incidents or root causes..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="w-full bg-[#11141B] border border-[#232836] rounded-md pl-9 pr-3 py-1.5 text-xs text-[#F4F6FA] placeholder-[#929BAA] focus:outline-none focus:border-indigo-500"
              />
            </div>
          </div>

          {/* Incidents Table / Cards */}
          {error && (
            <div className="p-4 rounded bg-red-950/40 border border-red-800/50 text-red-400 text-xs flex items-center gap-2 mb-4">
              <AlertCircle className="w-4 h-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          {loading ? (
            <div className="py-16 text-center">
              <div className="w-8 h-8 border-2 border-indigo-500 border-t-transparent rounded-full animate-spin mx-auto mb-2" />
              <p className="text-xs text-[#929BAA]">Loading indexed incidents from database...</p>
            </div>
          ) : filteredIncidents.length === 0 ? (
            <div className="p-8 text-center bg-[#11141B] border border-[#232836] rounded-lg text-xs text-[#929BAA]">
              No historical incidents match the selected filter.
            </div>
          ) : (
            <div className="space-y-4">
              {filteredIncidents.map((inc) => (
                <div
                  key={inc.id}
                  className="bg-[#11141B] border border-[#232836] rounded-lg p-5 hover:border-[#2f3547] transition-colors"
                >
                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 pb-3 border-b border-[#232836]">
                    <div className="flex items-center gap-3">
                      <span className="text-xs font-mono text-indigo-400 font-semibold">
                        {inc.incident_id}
                      </span>
                      <h3 className="text-sm font-bold text-[#F4F6FA]">{inc.name}</h3>
                      <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-[#171B24] border border-[#232836] text-[#929BAA]">
                        {inc.vulnerability_category}
                      </span>
                    </div>
                    {inc.loss_amount_usd && (
                      <span className="text-xs font-mono font-medium text-red-400 bg-red-950/30 px-2.5 py-0.5 rounded border border-red-800/40 shrink-0">
                        Loss: {inc.loss_amount_usd}
                      </span>
                    )}
                  </div>

                  <div className="mt-3 space-y-2">
                    <div>
                      <span className="text-xs font-semibold text-slate-300">Root Cause: </span>
                      <span className="text-xs text-[#929BAA]">{inc.root_cause}</span>
                    </div>

                    <div>
                      <span className="text-xs font-semibold text-indigo-400">Mitigation: </span>
                      <span className="text-xs text-[#929BAA]">{inc.mitigation}</span>
                    </div>

                    {/* Preconditions */}
                    {inc.required_preconditions && inc.required_preconditions.length > 0 && (
                      <div className="pt-2">
                        <span className="text-[11px] font-mono uppercase text-[#929BAA] block mb-1">
                          Required Attack Preconditions:
                        </span>
                        <ul className="space-y-1">
                          {inc.required_preconditions.map((prec, i) => (
                            <li key={i} className="text-xs text-[#929BAA] flex items-start gap-2">
                              <span className="w-1.5 h-1.5 rounded-full bg-amber-400 mt-1.5 shrink-0" />
                              <span>{prec}</span>
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}

                    {/* Toggle Code and Test Harness */}
                    <div className="pt-3 flex items-center justify-between">
                      <button
                        onClick={() => setExpandedId(expandedId === inc.id ? null : inc.id)}
                        className="text-xs text-indigo-400 hover:text-indigo-300 font-mono flex items-center gap-1"
                      >
                        <FileCode2 className="w-3.5 h-3.5" />
                        {expandedId === inc.id ? "Hide Code & Harness" : "View Code & Foundry Harness"}
                      </button>

                      {inc.evidence_urls && inc.evidence_urls.length > 0 && (
                        <div className="flex items-center gap-2">
                          {inc.evidence_urls.map((url, i) => (
                            <a
                              key={i}
                              href={url}
                              target="_blank"
                              rel="noreferrer"
                              className="text-[11px] text-[#929BAA] hover:text-[#F4F6FA] flex items-center gap-1"
                            >
                              Post-Mortem <ExternalLink className="w-3 h-3" />
                            </a>
                          ))}
                        </div>
                      )}
                    </div>

                    {expandedId === inc.id && (
                      <div className="mt-4 pt-4 border-t border-[#232836] space-y-3">
                        {inc.vulnerable_code_snippet && (
                          <div>
                            <span className="text-[11px] font-mono text-red-400 block mb-1">
                              Vulnerable Implementation Pattern:
                            </span>
                            <pre className="p-3 rounded bg-[#0E1118] border border-red-950 text-xs font-mono text-slate-300 overflow-x-auto">
                              {inc.vulnerable_code_snippet}
                            </pre>
                          </div>
                        )}
                        {inc.fixed_code_snippet && (
                          <div>
                            <span className="text-[11px] font-mono text-emerald-400 block mb-1">
                              Fixed / Defensive Pattern:
                            </span>
                            <pre className="p-3 rounded bg-[#0E1118] border border-emerald-950 text-xs font-mono text-slate-300 overflow-x-auto">
                              {inc.fixed_code_snippet}
                            </pre>
                          </div>
                        )}
                        {inc.test_harness_template && (
                          <div>
                            <span className="text-[11px] font-mono text-indigo-400 block mb-1">
                              Foundry Replay Regression Harness:
                            </span>
                            <pre className="p-3 rounded bg-[#0E1118] border border-[#232836] text-xs font-mono text-slate-300 overflow-x-auto">
                              {inc.test_harness_template}
                            </pre>
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </main>
      </div>
    </div>
  );
}

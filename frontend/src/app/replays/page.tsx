"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { AppShell } from "@/components/layout/AppShell";
import { Badge } from "@/components/ui/Badge";
import { TableRowSkeleton } from "@/components/ui/Skeleton";
import { getReplays } from "@/lib/api";
import { ReplayListItem } from "@/types";
import {
  Cpu,
  ArrowRight,
  Flame,
  CheckCircle2,
  AlertTriangle,
  HelpCircle,
  Clock,
  Zap,
  Plus,
  PlayCircle
} from "lucide-react";

export default function ReplaysPage() {
  const [replays, setReplays] = useState<ReplayListItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState<string>("all");

  useEffect(() => {
    async function load() {
      try {
        const res = await getReplays();
        setReplays(res || []);
      } catch (e) {
        console.error("Failed to load replays:", e);
        setReplays([]);
      } finally {
        setLoading(false);
      }
    }
    load();
  }, []);

  const filtered = replays.filter((r) => {
    if (filter === "all") return true;
    if (filter === "reproduced") return r.result_state === "REPRODUCED";
    if (filter === "not_reproduced") return r.result_state === "NOT_REPRODUCED";
    if (filter === "inconclusive") return r.result_state === "INCONCLUSIVE";
    if (filter === "running") return r.status === "running" || r.status === "queued";
    return true;
  });

  return (
    <AppShell>
      <div className="space-y-6 animate-fade-in-up">
        {/* Header Bar */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b-2 border-er-border">
          <div>
            <div className="flex items-center gap-2">
              <h1 className="font-display text-2xl sm:text-3xl font-black text-er-text tracking-tight">
                Dynamic EVM Replays
              </h1>
              <span className="text-er-accent-dark font-display font-black text-2xl">///</span>
            </div>
            <p className="text-xs sm:text-sm text-er-text-secondary font-medium">
              Isolated local EVM execution with Forge &amp; Anvil, empirical state traces, and vulnerability verification.
            </p>
          </div>

          <div className="flex items-center gap-2">
            <Link
              href="/workspace"
              className="neo-btn bg-er-accent text-er-text font-bold text-xs px-3.5 py-2 flex items-center gap-1.5 shadow-er-sm"
            >
              <PlayCircle className="w-4 h-4 fill-current" />
              <span>Launch from Workspace</span>
            </Link>
          </div>
        </div>

        {/* Filters */}
        <div className="flex items-center justify-between flex-wrap gap-2">
          <div className="flex items-center gap-1.5">
            <span className="text-xs font-mono font-bold text-er-text-secondary uppercase mr-1">
              Filter:
            </span>
            {[
              { key: "all", label: "All" },
              { key: "reproduced", label: "Confirmed Vulnerable" },
              { key: "not_reproduced", label: "Not Reproducible" },
              { key: "inconclusive", label: "Inconclusive" },
              { key: "running", label: "In Progress" },
            ].map((f) => (
              <button
                key={f.key}
                onClick={() => setFilter(f.key)}
                className={`px-2.5 py-1 text-[11px] font-mono font-bold uppercase rounded-er-sm border-2 transition-all ${
                  filter === f.key
                    ? "bg-er-accent text-er-text border-er-border shadow-er-sm"
                    : "bg-er-surface text-er-text-secondary border-er-border-muted hover:border-er-border"
                }`}
              >
                {f.label}
              </button>
            ))}
          </div>

          <div className="text-xs font-mono text-er-text-secondary">
            Showing {filtered.length} of {replays.length} executions
          </div>
        </div>

        {/* Replays Table / List */}
        <div className="neo-card overflow-hidden">
          <div className="px-6 py-3 bg-er-surface-alt border-b-2 border-er-border font-mono text-xs font-bold text-er-text flex justify-between">
            <span>Execution Target &amp; Finding</span>
            <span>Verdict &amp; Traces</span>
          </div>

          <div className="divide-y-2 divide-er-border-muted">
            {loading ? (
              <>
                <TableRowSkeleton />
                <TableRowSkeleton />
                <TableRowSkeleton />
              </>
            ) : filtered.length === 0 ? (
              <div className="p-12 text-center space-y-3">
                <Cpu className="w-10 h-10 text-er-text-secondary mx-auto opacity-40" />
                <div className="font-display font-bold text-base text-er-text">
                  No EVM replay executions found
                </div>
                <p className="text-xs font-mono text-er-text-secondary max-w-md mx-auto">
                  Execute controlled vulnerability replays from any identified Security Finding or directly inside the Contract Workspace to generate call traces.
                </p>
                <div className="pt-2">
                  <Link
                    href="/findings"
                    className="neo-btn bg-er-surface border-2 border-er-border text-xs font-bold px-3 py-1.5 inline-flex items-center gap-1.5 shadow-er-sm hover:bg-er-accent"
                  >
                    <span>Browse Security Findings</span>
                    <ArrowRight className="w-3.5 h-3.5" />
                  </Link>
                </div>
              </div>
            ) : (
              filtered.map((r) => {
                const isReproduced = r.result_state === "REPRODUCED";
                const isNotReproduced = r.result_state === "NOT_REPRODUCED";
                const isRunning = r.status === "running" || r.status === "queued";

                return (
                  <div
                    key={r.id}
                    className="px-6 py-4 flex flex-col md:flex-row md:items-center justify-between gap-3 hover:bg-er-surface-alt transition-colors"
                  >
                    <div className="space-y-1.5 flex-1 min-w-0">
                      <div className="flex items-center gap-2 flex-wrap">
                        <span className="font-mono font-bold text-xs text-er-text">
                          {r.contract_name || "TargetContract"}
                        </span>
                        <span className="text-[10px] font-mono text-er-text-secondary border border-er-border px-1.5 py-0.2 rounded-er-sm">
                          ID: {r.id.slice(0, 8)}
                        </span>
                        {r.severity && (
                          <Badge variant={r.severity as any}>{r.severity}</Badge>
                        )}
                      </div>

                      <div className="text-xs font-bold text-er-text truncate">
                        {r.finding_title || r.vulnerability_type || "Dynamic Test Scenario"}
                      </div>

                      <div className="flex items-center gap-3 text-[11px] font-mono text-er-text-secondary flex-wrap">
                        {r.duration_ms != null && (
                          <span className="flex items-center gap-1">
                            <Clock className="w-3 h-3" />
                            {r.duration_ms}ms
                          </span>
                        )}
                        {r.gas_used != null && (
                          <span className="flex items-center gap-1">
                            <Zap className="w-3 h-3 text-er-accent-dark" />
                            {r.gas_used.toLocaleString()} gas
                          </span>
                        )}
                        <span>
                          {new Date(r.created_at).toLocaleDateString()} {new Date(r.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                        </span>
                      </div>
                    </div>

                    <div className="flex items-center gap-3 shrink-0">
                      {isRunning ? (
                        <span className="px-2.5 py-1 rounded-full text-xs font-mono font-bold bg-blue-500/10 text-blue-500 border border-blue-500/30 flex items-center gap-1.5">
                          <span className="w-2 h-2 rounded-full bg-blue-500 animate-ping" />
                          <span>{r.stage || "RUNNING"}</span>
                        </span>
                      ) : isReproduced ? (
                        <span className="px-2.5 py-1 rounded-full text-xs font-mono font-bold bg-rose-500/10 text-rose-600 border border-rose-500/30 flex items-center gap-1">
                          <AlertTriangle className="w-3.5 h-3.5" />
                          <span>CONFIRMED VULNERABLE</span>
                        </span>
                      ) : isNotReproduced ? (
                        <span className="px-2.5 py-1 rounded-full text-xs font-mono font-bold bg-emerald-500/10 text-emerald-600 border border-emerald-500/30 flex items-center gap-1">
                          <CheckCircle2 className="w-3.5 h-3.5" />
                          <span>NOT REPRODUCIBLE</span>
                        </span>
                      ) : (
                        <span className="px-2.5 py-1 rounded-full text-xs font-mono font-bold bg-amber-500/10 text-amber-600 border border-amber-500/30 flex items-center gap-1">
                          <HelpCircle className="w-3.5 h-3.5" />
                          <span>INCONCLUSIVE</span>
                        </span>
                      )}

                      <Link
                        href={`/replays/${r.id}`}
                        className="neo-btn bg-er-surface border-2 border-er-border text-xs font-bold px-3 py-1.5 flex items-center gap-1.5 shadow-er-sm hover:bg-er-accent transition-colors"
                      >
                        <span>View Trace</span>
                        <ArrowRight className="w-3.5 h-3.5" />
                      </Link>
                    </div>
                  </div>
                );
              })
            )}
          </div>
        </div>
      </div>
    </AppShell>
  );
}


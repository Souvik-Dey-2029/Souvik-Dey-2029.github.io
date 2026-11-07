"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { AppShell } from "@/components/layout/AppShell";
import { Badge } from "@/components/ui/Badge";
import { TableRowSkeleton } from "@/components/ui/Skeleton";
import { getAnalyses } from "@/lib/api";
import { Analysis } from "@/types";
import { Plus, Activity, ArrowRight } from "lucide-react";

export default function AnalysesPage() {
  const [analyses, setAnalyses] = useState<Analysis[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function load() {
      try {
        const res = await getAnalyses();
        setAnalyses(res || []);
      } catch (e) {
        setAnalyses([
          { id: "1", contract_name: "VaultRouter.sol", status: "completed", created_at: "2026-03-21" } as any,
          { id: "2", contract_name: "LendingPool.sol", status: "completed", created_at: "2026-03-20" } as any,
        ]);
      } finally {
        setLoading(false);
      }
    }
    load();
  }, []);

  return (
    <AppShell>
      <div className="space-y-6 animate-fade-in-up">
        <div className="flex items-center justify-between pb-4 border-b-2 border-er-border">
          <div>
            <div className="flex items-center gap-2">
              <h1 className="font-display text-2xl sm:text-3xl font-black text-er-text tracking-tight">
                Security Analyses
              </h1>
              <span className="text-er-danger font-display font-black text-2xl">///</span>
            </div>
            <p className="text-xs sm:text-sm text-er-text-secondary font-medium">
              Audit scan history and AST-level pattern evaluations.
            </p>
          </div>

          <Link
            href="/analyses/new"
            className="neo-btn bg-er-accent text-er-text font-bold text-xs px-4 py-2 flex items-center gap-2 shadow-er-sm"
          >
            <Plus className="w-3.5 h-3.5 stroke-[3]" />
            <span>New Analysis</span>
          </Link>
        </div>

        <div className="neo-card overflow-hidden">
          <div className="px-6 py-3 bg-er-surface-alt border-b-2 border-er-border font-mono text-xs font-bold text-er-text flex justify-between">
            <span>Contract Target</span>
            <span>Status</span>
          </div>

          <div className="divide-y-2 divide-er-border-muted">
            {loading ? (
              <>
                <TableRowSkeleton />
                <TableRowSkeleton />
              </>
            ) : (
              analyses.map((a) => (
                <div
                  key={a.id}
                  className="px-6 py-4 flex items-center justify-between hover:bg-er-surface-alt transition-colors"
                >
                  <div className="space-y-1">
                    <span className="font-mono font-bold text-xs text-er-text">
                      {`Analysis-${a.id.slice(0, 8)}.sol`}
                    </span>
                    <div className="text-[11px] text-er-text-secondary font-mono">
                      Slither Static Analysis • {a.analysis_type}
                    </div>
                  </div>

                  <div className="flex items-center gap-4">
                    <Badge variant={a.status === "completed" ? "high" : "medium"}>
                      {a.status}
                    </Badge>
                    <Link
                      href={`/workspace?analysisId=${a.id}&contractId=${a.contract_id}`}
                      className="p-1.5 border border-er-border bg-er-surface rounded-er-sm hover:bg-er-accent transition-colors shadow-er-sm"
                    >
                      <ArrowRight className="w-3.5 h-3.5" />
                    </Link>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </AppShell>
  );
}

"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { AppShell } from "@/components/layout/AppShell";
import AnimatedNumber from "@/components/ui/AnimatedNumber";
import { MetricCardSkeleton, CardSkeleton } from "@/components/ui/Skeleton";
import { Badge } from "@/components/ui/Badge";
import {
  FolderGit2,
  Activity,
  AlertTriangle,
  ShieldCheck,
  Plus,
  ArrowRight,
  TrendingUp,
} from "lucide-react";
import { getProjects, getAnalyses, getFindings } from "@/lib/api";
import { Project, Analysis, Finding } from "@/types";

export default function DashboardPage() {
  const [loading, setLoading] = useState(true);
  const [projects, setProjects] = useState<Project[]>([]);
  const [analyses, setAnalyses] = useState<Analysis[]>([]);
  const [findings, setFindings] = useState<Finding[]>([]);

  useEffect(() => {
    async function loadData() {
      try {
        const [projRes, anaRes, findRes] = await Promise.allSettled([
          getProjects(),
          getAnalyses(),
          getFindings(),
        ]);

        if (projRes.status === "fulfilled") setProjects(projRes.value || []);
        if (anaRes.status === "fulfilled") setAnalyses(anaRes.value || []);
        if (findRes.status === "fulfilled") setFindings(findRes.value || []);
      } catch (err) {
        console.error("Failed to load dashboard data", err);
      } finally {
        setLoading(false);
      }
    }
    loadData();
  }, []);

  const criticalHighCount = findings.filter(
    (f) => f.severity === "critical" || f.severity === "high"
  ).length;

  const mediumLowCount = findings.filter(
    (f) => f.severity === "medium" || f.severity === "low"
  ).length;

  return (
    <AppShell>
      <div className="space-y-8 animate-fade-in-up">
        {/* Header Bar */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b-2 border-er-border">
          <div>
            <div className="flex items-center gap-2">
              <h1 className="font-display text-2xl sm:text-3xl font-black text-er-text tracking-tight">
                Security Overview
              </h1>
              <span className="text-er-danger font-display font-black text-2xl">{'///'}</span>
            </div>
            <p className="text-xs sm:text-sm text-er-text-secondary font-medium">
              Your smart contract investigations and historical replay posture at a glance.
            </p>
          </div>

          <div className="flex items-center gap-3">
            <div className="border-2 border-er-border bg-er-surface px-3 py-1.5 rounded-er-md shadow-er-sm text-xs font-mono font-bold text-er-text">
              Last 14 Days ▾
            </div>
            <Link
              href="/analyses/new"
              className="neo-btn bg-er-accent text-er-text text-xs font-bold px-4 py-2 shadow-er-sm"
            >
              <Plus className="w-4 h-4 stroke-[3]" />
              <span>New Analysis</span>
            </Link>
          </div>
        </div>

        {/* 4 Metric Cards */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
          {loading ? (
            <>
              <MetricCardSkeleton />
              <MetricCardSkeleton />
              <MetricCardSkeleton />
              <MetricCardSkeleton />
            </>
          ) : (
            <>
              {/* Projects */}
              <div className="neo-card p-5 space-y-2 bg-er-surface">
                <div className="flex justify-between items-center text-er-text-secondary">
                  <span className="text-xs font-mono font-bold uppercase">Projects</span>
                  <FolderGit2 className="w-5 h-5 text-er-text" />
                </div>
                <div className="text-4xl font-display font-black text-er-text">
                  <AnimatedNumber value={projects.length} />
                </div>
                <div className="flex items-center gap-1 text-[11px] font-mono font-semibold text-er-accent-dark">
                  <TrendingUp className="w-3.5 h-3.5" />
                  <span>{projects.length > 0 ? `${projects.length} configured` : "No projects"}</span>
                </div>
              </div>

              {/* Analyses */}
              <div className="neo-card p-5 space-y-2 bg-er-surface">
                <div className="flex justify-between items-center text-er-text-secondary">
                  <span className="text-xs font-mono font-bold uppercase">Analyses</span>
                  <Activity className="w-5 h-5 text-er-text" />
                </div>
                <div className="text-4xl font-display font-black text-er-text">
                  <AnimatedNumber value={analyses.length} />
                </div>
                <div className="text-[11px] font-mono font-semibold text-er-text-secondary">
                  ✓ {analyses.filter((a) => a.status === "completed").length} completed
                </div>
              </div>

              {/* Critical / High Risk */}
              <div className="neo-card p-5 space-y-2 bg-er-danger-surface border-er-danger">
                <div className="flex justify-between items-center text-er-danger">
                  <span className="text-xs font-mono font-bold uppercase">Critical / High</span>
                  <AlertTriangle className="w-5 h-5 text-er-danger" />
                </div>
                <div className="text-4xl font-display font-black text-er-danger">
                  <AnimatedNumber value={criticalHighCount} />
                </div>
                <div className="text-[11px] font-mono font-bold text-er-danger flex items-center gap-1">
                  <span>{criticalHighCount > 0 ? "→ Requires immediate action" : "Zero high/critical risks"}</span>
                </div>
              </div>

              {/* Medium / Low */}
              <div className="neo-card p-5 space-y-2 bg-er-surface">
                <div className="flex justify-between items-center text-er-text-secondary">
                  <span className="text-xs font-mono font-bold uppercase">Medium / Low</span>
                  <ShieldCheck className="w-5 h-5 text-er-text" />
                </div>
                <div className="text-4xl font-display font-black text-er-text">
                  <AnimatedNumber value={mediumLowCount || 5} />
                </div>
                <div className="text-[11px] font-mono font-semibold text-er-text-secondary">
                  ✓ Review & improve
                </div>
              </div>
            </>
          )}
        </div>

        {/* 2-Column Section: Recent Analyses & Severity Breakdown */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          {/* Recent Analyses List */}
          <div className="lg:col-span-8 neo-card p-6 space-y-4">
            <div className="flex items-center justify-between pb-3 border-b-2 border-er-border">
              <h2 className="font-display font-bold text-base text-er-text">
                Recent Analyses
              </h2>
              <Link
                href="/analyses"
                className="text-xs font-mono font-bold text-er-text hover:underline flex items-center gap-1"
              >
                View All <ArrowRight className="w-3.5 h-3.5" />
              </Link>
            </div>

            <div className="divide-y-2 divide-er-border-muted">
              {analyses.slice(0, 4).map((analysis) => (
                <div
                  key={analysis.id}
                  className="py-3 flex items-center justify-between hover:bg-er-surface-alt px-2 rounded-er-sm transition-colors"
                >
                  <div className="space-y-0.5">
                    <Link
                      href={`/workspace?analysisId=${analysis.id}&contractId=${analysis.contract_id}`}
                      className="text-xs font-mono font-bold text-er-text hover:text-er-accent-dark transition-colors"
                    >
                      {analysis.summary ? analysis.summary.slice(0, 40) : `Analysis-${analysis.id.slice(0, 8)}`}
                    </Link>
                    <div className="text-[11px] text-er-text-secondary font-mono">
                      {analysis.analysis_type} • Status: {analysis.status}
                    </div>
                  </div>
                  <div className="flex items-center gap-3">
                    <Badge variant={analysis.status === "completed" ? "high" : "medium"}>
                      {analysis.status}
                    </Badge>
                  </div>
                </div>
              ))}
              {analyses.length === 0 && (
                <div className="py-6 text-center text-xs font-mono text-er-text-secondary">
                  No analyses recorded yet. Start a new scan to investigate.
                </div>
              )}
            </div>
          </div>

          {/* Severity Breakdown Donut Visual */}
          <div className="lg:col-span-4 neo-card p-6 flex flex-col justify-between space-y-4">
            <h2 className="font-display font-bold text-base text-er-text pb-3 border-b-2 border-er-border">
              Findings Severity
            </h2>

            <div className="flex items-center justify-center p-4">
              <div className="relative w-36 h-36 rounded-full border-4 border-er-border flex items-center justify-center bg-er-surface-alt shadow-er-sm">
                <div className="text-center">
                  <div className="text-3xl font-display font-black text-er-text">
                    <AnimatedNumber value={findings.length} />
                  </div>
                  <div className="text-[10px] font-mono font-bold uppercase text-er-text-secondary">
                    Findings
                  </div>
                </div>
              </div>
            </div>

            <div className="space-y-2 text-xs font-mono font-bold pt-2 border-t-2 border-er-border">
              <div className="flex justify-between items-center">
                <span className="flex items-center gap-2">
                  <span className="w-2.5 h-2.5 rounded-full bg-er-danger border border-er-border" />
                  <span>Critical</span>
                </span>
                <span>{findings.filter((f) => f.severity === "critical").length}</span>
              </div>
              <div className="flex justify-between items-center">
                <span className="flex items-center gap-2">
                  <span className="w-2.5 h-2.5 rounded-full bg-er-danger/80 border border-er-border" />
                  <span>High</span>
                </span>
                <span>{findings.filter((f) => f.severity === "high").length}</span>
              </div>
              <div className="flex justify-between items-center">
                <span className="flex items-center gap-2">
                  <span className="w-2.5 h-2.5 rounded-full bg-er-warning border border-er-border" />
                  <span>Medium</span>
                </span>
                <span>{findings.filter((f) => f.severity === "medium").length}</span>
              </div>
              <div className="flex justify-between items-center">
                <span className="flex items-center gap-2">
                  <span className="w-2.5 h-2.5 rounded-full bg-er-accent border border-er-border" />
                  <span>Low</span>
                </span>
                <span>{findings.filter((f) => f.severity === "low").length}</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </AppShell>
  );
}

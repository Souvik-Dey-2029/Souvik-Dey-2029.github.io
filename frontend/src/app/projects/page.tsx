"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { AppShell } from "@/components/layout/AppShell";
import { Badge } from "@/components/ui/Badge";
import { Skeleton } from "@/components/ui/Skeleton";
import { getProjects } from "@/lib/api";
import { Project } from "@/types";
import { FolderGit2, Plus, ArrowRight } from "lucide-react";

export default function ProjectsPage() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function load() {
      try {
        const res = await getProjects();
        setProjects(res || []);
      } catch (e) {
        setProjects([]);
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
                Projects
              </h1>
              <span className="text-er-danger font-display font-black text-2xl">///</span>
            </div>
            <p className="text-xs sm:text-sm text-er-text-secondary font-medium">
              Manage your audited repositories and target smart contract suites.
            </p>
          </div>

          <button className="neo-btn bg-er-accent text-er-text font-bold text-xs px-4 py-2 flex items-center gap-2 shadow-er-sm">
            <Plus className="w-3.5 h-3.5 stroke-[3]" />
            <span>New Project</span>
          </button>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {loading ? (
            <div className="neo-card p-6 space-y-3">
              <Skeleton className="h-6 w-1/2" />
              <Skeleton className="h-4 w-full" />
            </div>
          ) : projects.length === 0 ? (
            <div className="col-span-full neo-card p-12 text-center space-y-3 bg-er-surface">
              <FolderGit2 className="w-12 h-12 text-er-text-secondary mx-auto" />
              <h3 className="font-display font-bold text-base text-er-text">No Projects Ingested Yet</h3>
              <p className="text-xs font-mono text-er-text-secondary max-w-md mx-auto">
                Create a new project or upload a Solidity contract suite in the Visual Security Explorer to begin security analysis.
              </p>
              <Link
                href="/visual-explorer"
                className="inline-flex neo-btn bg-er-accent text-er-text font-bold text-xs px-4 py-2 mt-2"
              >
                <span>Go to Visual Security Explorer</span>
              </Link>
            </div>
          ) : (
            projects.map((p) => (
              <div key={p.id} className="neo-card p-6 flex flex-col justify-between space-y-4">
                <div className="space-y-2">
                  <div className="flex items-center gap-2 text-er-text-secondary">
                    <FolderGit2 className="w-4 h-4" />
                    <span className="text-[11px] font-mono">{p.created_at || "Recent"}</span>
                  </div>
                  <h3 className="font-display font-bold text-base text-er-text">
                    {p.name}
                  </h3>
                  <p className="text-xs text-er-text-secondary font-medium">
                    Automated static rules + replay benchmark tests configured.
                  </p>
                </div>

                <Link
                  href="/workspace"
                  className="neo-btn bg-er-surface-alt border-2 border-er-border text-xs font-bold py-1.5 flex items-center justify-center gap-1.5 hover:bg-er-accent transition-colors shadow-er-sm"
                >
                  <span>Open Workspace</span>
                  <ArrowRight className="w-3.5 h-3.5" />
                </Link>
              </div>
            ))
          )}
        </div>
      </div>
    </AppShell>
  );
}

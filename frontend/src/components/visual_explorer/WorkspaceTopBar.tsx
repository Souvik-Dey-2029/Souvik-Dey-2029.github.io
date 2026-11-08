'use client';

import React from 'react';
import Link from 'next/link';
import {
  ArrowLeft,
  ChevronRight,
  Maximize2,
  Minimize2,
  RefreshCw,
  Plus,
  Filter,
  Shield,
  Layers,
  FileCode,
  Download,
} from 'lucide-react';
import { VisualProjectSummary } from '@/types/visual_explorer';

interface WorkspaceTopBarProps {
  summary: VisualProjectSummary | null;
  onNewIngestion: () => void;
  onRefresh: () => void;
  isFullscreen: boolean;
  onToggleFullscreen: () => void;
  filterLayer: 'all' | 'contracts' | 'vulnerabilities' | 'critical';
  onFilterChange: (layer: 'all' | 'contracts' | 'vulnerabilities' | 'critical') => void;
  isLeftPanelOpen: boolean;
  onToggleLeftPanel: () => void;
  isRightPanelOpen: boolean;
  onToggleRightPanel: () => void;
  isLoading?: boolean;
}

export default function WorkspaceTopBar({
  summary,
  onNewIngestion,
  onRefresh,
  isFullscreen,
  onToggleFullscreen,
  filterLayer,
  onFilterChange,
  isLeftPanelOpen,
  onToggleLeftPanel,
  isRightPanelOpen,
  onToggleRightPanel,
  isLoading = false,
}: WorkspaceTopBarProps) {
  return (
    <div className="h-12 border-b-2 border-er-border bg-er-surface px-4 flex items-center justify-between gap-3 shrink-0 select-none">
      {/* Left: Back to Dashboard & Breadcrumbs */}
      <div className="flex items-center gap-3 min-w-0">
        <Link
          href="/dashboard"
          className="flex items-center gap-1 px-2.5 py-1 rounded-er-sm bg-er-surface-alt border border-er-border text-xs font-mono font-bold text-er-text hover:bg-er-accent hover:border-er-border transition-colors shrink-0"
          title="Return to ExploitReplay Dashboard"
        >
          <ArrowLeft className="w-3.5 h-3.5" />
          <span className="hidden sm:inline">Dashboard</span>
        </Link>

        <div className="flex items-center gap-1.5 text-xs font-mono text-er-text-secondary truncate">
          <ChevronRight className="w-3.5 h-3.5 text-er-text-secondary shrink-0" />
          <span className="font-bold text-er-text uppercase tracking-wider hidden md:inline">Visual Security Explorer</span>
          {summary && (
            <>
              <ChevronRight className="w-3.5 h-3.5 text-er-text-secondary shrink-0" />
              <span className="px-2 py-0.5 rounded-er-sm bg-er-surface-alt border border-er-border text-er-text font-bold truncate max-w-[180px]">
                {summary.name}
              </span>
              <span className="hidden lg:inline-flex items-center gap-1 px-1.5 py-0.5 rounded-er-sm bg-er-accent/20 border border-er-border text-[10px] font-bold uppercase text-er-text">
                {summary.framework}
              </span>
              {summary.status === 'INVALID_SOURCE' ? (
                <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-er-sm border text-[10px] font-mono font-bold uppercase bg-[#E5483F] text-white border-[#22251F]">
                  <Shield className="w-3 h-3" />
                  <span>INVALID SOURCE</span>
                </span>
              ) : summary.status === 'FAILED' ? (
                <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-er-sm border text-[10px] font-mono font-bold uppercase bg-[#E5483F] text-white border-[#22251F]">
                  <Shield className="w-3 h-3" />
                  <span>ANALYSIS FAILED</span>
                </span>
              ) : summary.risk_score ? (
                <span className={`hidden sm:inline-flex items-center gap-1 px-2 py-0.5 rounded-er-sm border text-[10px] font-mono font-bold uppercase ${
                  summary.risk_score.risk_level === 'CRITICAL'
                    ? 'bg-[#E5483F] text-white border-[#22251F]'
                    : summary.risk_score.risk_level === 'HIGH'
                    ? 'bg-[#F08A35] text-white border-[#22251F]'
                    : summary.risk_score.risk_level === 'MEDIUM'
                    ? 'bg-[#E7B93F] text-black border-[#22251F]'
                    : summary.risk_score.risk_level === 'CLEAN'
                    ? 'bg-[#2E7D32] text-white border-[#22251F]'
                    : 'bg-[#5B91D1] text-white border-[#22251F]'
                }`}>
                  <Shield className="w-3 h-3" />
                  <span>
                    {summary.risk_score.risk_level === 'CLEAN'
                      ? 'RISK: CLEAN (0/100)'
                      : `RISK: ${summary.risk_score.risk_level} (${summary.risk_score.overall_score}/100)`}
                  </span>
                </span>
              ) : null}
            </>
          )}
        </div>
      </div>

      {/* Right Controls: Filters, Layers, Fullscreen, Ingestion */}
      <div className="flex items-center gap-2 shrink-0">
        {/* Graph Layer Filter */}
        <div className="hidden sm:flex items-center gap-0.5 bg-er-surface-alt border border-er-border rounded-er-sm p-0.5">
          {(['all', 'contracts', 'vulnerabilities', 'critical'] as const).map((filter) => (
            <button
              key={filter}
              onClick={() => onFilterChange(filter)}
              className={`px-2 py-0.5 rounded-er-sm text-[10px] font-mono font-bold uppercase transition-all ${
                filterLayer === filter
                  ? 'bg-er-text text-er-surface shadow-xs'
                  : 'text-er-text-secondary hover:text-er-text'
              }`}
            >
              {filter}
            </button>
          ))}
        </div>

        {/* Refresh / Reanalyze Action */}
        <button
          onClick={onRefresh}
          disabled={isLoading || !summary}
          title="Reload Project Analysis"
          className="p-1.5 rounded-er-sm border border-er-border bg-er-surface-alt hover:bg-er-surface text-er-text transition-colors disabled:opacity-40"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${isLoading ? 'animate-spin' : ''}`} />
        </button>

        {/* Toggle Left Explorer Panel */}
        <button
          onClick={onToggleLeftPanel}
          title={isLeftPanelOpen ? 'Collapse Project Explorer' : 'Expand Project Explorer'}
          className={`px-2 py-1 rounded-er-sm border text-[11px] font-mono font-bold transition-colors hidden md:flex items-center gap-1 ${
            isLeftPanelOpen
              ? 'bg-er-surface-alt border-er-border text-er-text'
              : 'bg-transparent border-dashed border-er-border text-er-text-secondary hover:text-er-text'
          }`}
        >
          <FileCode className="w-3.5 h-3.5" />
          <span>Files</span>
        </button>

        {/* Toggle Fullscreen Graph */}
        <button
          onClick={onToggleFullscreen}
          title={isFullscreen ? 'Exit Fullscreen' : 'Enter Fullscreen'}
          className="p-1.5 rounded-er-sm border border-er-border bg-er-surface-alt hover:bg-er-surface text-er-text transition-colors"
        >
          {isFullscreen ? <Minimize2 className="w-3.5 h-3.5" /> : <Maximize2 className="w-3.5 h-3.5" />}
        </button>

        {/* Primary Action: New Ingestion */}
        <button
          onClick={onNewIngestion}
          className="neo-btn bg-er-accent text-er-text text-xs px-3 py-1 font-bold flex items-center gap-1.5 shadow-xs"
        >
          <Plus className="w-3.5 h-3.5 stroke-[2.5]" />
          <span className="hidden sm:inline">Ingest Project</span>
        </button>
      </div>
    </div>
  );
}


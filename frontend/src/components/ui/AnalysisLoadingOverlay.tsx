'use client';

import React, { useEffect, useState } from 'react';
import { Loader2, ShieldAlert, Cpu, CheckCircle2, AlertTriangle } from 'lucide-react';

interface AnalysisLoadingOverlayProps {
  stage?: string | null;
  progress?: number;
  status?: string;
  errorMessage?: string | null;
  startedAt?: number;
  className?: string;
}

export function AnalysisLoadingOverlay({
  stage,
  progress,
  status = 'running',
  errorMessage,
  startedAt,
  className = '',
}: AnalysisLoadingOverlayProps) {
  const [elapsed, setElapsed] = useState(0);

  useEffect(() => {
    const start = startedAt || Date.now();
    const timer = setInterval(() => {
      setElapsed(Math.floor((Date.now() - start) / 1000));
    }, 500);
    return () => clearInterval(timer);
  }, [startedAt]);

  // Map backend current_stage or derive professional contextual message
  const getStageDescription = () => {
    if (stage) {
      const lower = stage.toLowerCase();
      if (lower.includes('queued') || lower.includes('initializ')) {
        return 'Initializing ExploitReplay analysis environment...';
      }
      if (lower.includes('fetch') || lower.includes('retriev') || lower.includes('connect')) {
        return 'Retrieving available information and contract AST...';
      }
      if (lower.includes('slither') || lower.includes('static') || lower.includes('analyz')) {
        return 'Analyzing the collected information and running Slither static detectors...';
      }
      if (lower.includes('custom') || lower.includes('detector') || lower.includes('vulnerabilit')) {
        return 'Identifying potential security vulnerabilities and evaluating risks...';
      }
      if (lower.includes('taint') || lower.includes('flow') || lower.includes('cfg')) {
        return 'Tracing control flow paths and evaluating security risks...';
      }
      if (lower.includes('final') || lower.includes('report') || lower.includes('synthes')) {
        return 'Finalizing analysis results and preparing your security report...';
      }
      return stage;
    }

    if (progress !== undefined && progress > 0) {
      if (progress < 25) return 'Initializing ExploitReplay...';
      if (progress < 50) return 'Analyzing the collected information...';
      if (progress < 75) return 'Identifying potential security vulnerabilities...';
      if (progress < 95) return 'Evaluating security risks and synthesizing attack paths...';
      return 'Finalizing analysis results...';
    }

    return 'Analyzing Solidity source code and evaluating security risks...';
  };

  const calculatedProgress =
    progress !== undefined && progress >= 0
      ? Math.min(100, Math.max(5, progress))
      : 45;

  return (
    <div
      className={`p-6 bg-er-surface-alt border-2 border-er-border rounded-er-md shadow-er-sm space-y-4 animate-fade-in ${className}`}
    >
      <div className="flex items-center justify-between pb-3 border-b border-er-border">
        <div className="flex items-center gap-2">
          <div className="w-2.5 h-2.5 rounded-full bg-er-accent-dark animate-pulse" />
          <span className="font-mono text-xs font-bold text-er-text uppercase tracking-wider">
            ExploitReplay Security Engine
          </span>
        </div>
        <div className="font-mono text-[11px] text-er-text-secondary flex items-center gap-1.5">
          <span>Elapsed:</span>
          <span className="font-bold text-er-text">{elapsed}s</span>
        </div>
      </div>

      <div className="space-y-3 py-1">
        <div className="flex items-start gap-3">
          <div className="p-2 rounded-er-sm bg-er-accent/20 border border-er-border shrink-0 mt-0.5">
            <Loader2 className="w-5 h-5 text-er-accent-dark animate-spin" />
          </div>
          <div className="space-y-1 flex-1 min-w-0">
            <div className="font-display font-bold text-sm text-er-text">
              Analysis in Progress
            </div>
            <p className="text-xs font-mono text-er-text-secondary leading-relaxed">
              {getStageDescription()}
            </p>
          </div>
        </div>

        {/* Dynamic Progress Bar */}
        <div className="space-y-1.5 pt-1">
          <div className="flex items-center justify-between text-[11px] font-mono">
            <span className="text-er-text-secondary">
              Stage: <strong className="text-er-text">{stage || 'Deep Security Inspection'}</strong>
            </span>
            <span className="font-bold text-er-text">
              {progress !== undefined ? `${progress}%` : `${calculatedProgress}%`}
            </span>
          </div>

          <div className="w-full h-2.5 bg-er-surface rounded-full border border-er-border overflow-hidden p-0.5">
            <div
              className="h-full bg-er-accent rounded-full transition-all duration-500 ease-out"
              style={{ width: `${calculatedProgress}%` }}
            />
          </div>
        </div>

        <p className="text-[11px] font-mono text-er-text-secondary/80 text-center pt-1">
          Please wait while ExploitReplay collects and analyzes the available security data.
        </p>
      </div>
    </div>
  );
}


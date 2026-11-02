import React from "react";
import { cn } from "@/lib/utils";
import type { Severity, VerificationStatus } from "@/types";

interface SeverityBadgeProps {
  severity: Severity | string;
  className?: string;
}

export function SeverityBadge({ severity, className }: SeverityBadgeProps) {
  const normalized = severity.toLowerCase();

  const styles: Record<string, string> = {
    critical: "bg-red-950/40 text-red-400 border-red-800/60",
    high: "bg-orange-950/40 text-orange-400 border-orange-800/60",
    medium: "bg-amber-950/40 text-amber-400 border-amber-800/60",
    low: "bg-blue-950/40 text-blue-400 border-blue-800/60",
    informational: "bg-slate-800/60 text-slate-300 border-slate-700/60",
  };

  const style = styles[normalized] || styles.informational;

  return (
    <span
      className={cn(
        "inline-flex items-center px-2 py-0.5 rounded text-xs font-mono font-medium uppercase tracking-wider border",
        style,
        className
      )}
    >
      {severity}
    </span>
  );
}

interface VerificationBadgeProps {
  status: VerificationStatus | string;
  className?: string;
}

export function VerificationBadge({ status, className }: VerificationBadgeProps) {
  const normalized = status.toLowerCase();

  const styles: Record<string, string> = {
    verified: "bg-emerald-950/40 text-emerald-400 border-emerald-800/50",
    disproved: "bg-slate-800/50 text-slate-400 border-slate-700/50",
    needs_review: "bg-amber-950/40 text-amber-400 border-amber-800/50",
    unverified: "bg-slate-900 text-slate-400 border-slate-800",
  };

  const labels: Record<string, string> = {
    verified: "Verified",
    disproved: "Disproved",
    needs_review: "Needs Review",
    unverified: "Unverified",
  };

  const style = styles[normalized] || styles.unverified;
  const label = labels[normalized] || status;

  return (
    <span
      className={cn(
        "inline-flex items-center px-2 py-0.5 rounded text-xs font-medium border",
        style,
        className
      )}
    >
      {label}
    </span>
  );
}


import React from "react";

export type StatusType = "idle" | "running" | "completed" | "failed" | "passed";

interface StatusIndicatorProps {
  status: StatusType | string;
  className?: string;
  showText?: boolean;
}

export function StatusIndicator({
  status,
  className = "",
  showText = true,
}: StatusIndicatorProps) {
  const normalized = status.toLowerCase();

  const getStatusConfig = () => {
    switch (normalized) {
      case "running":
      case "in_progress":
        return {
          dotClass: "bg-er-warning animate-pulse",
          label: "Running",
          textClass: "text-er-text",
        };
      case "completed":
      case "passed":
      case "verified":
        return {
          dotClass: "bg-er-accent-dark",
          label: "Completed",
          textClass: "text-er-text",
        };
      case "failed":
      case "critical":
        return {
          dotClass: "bg-er-danger",
          label: "Failed",
          textClass: "text-er-danger",
        };
      default:
        return {
          dotClass: "bg-er-border-muted",
          label: status,
          textClass: "text-er-text-secondary",
        };
    }
  };

  const config = getStatusConfig();

  return (
    <div className={`inline-flex items-center gap-2 ${className}`}>
      <span className={`w-2.5 h-2.5 rounded-full border border-er-border ${config.dotClass}`} />
      {showText && (
        <span className={`text-xs font-mono font-medium capitalize ${config.textClass}`}>
          {config.label}
        </span>
      )}
    </div>
  );
}

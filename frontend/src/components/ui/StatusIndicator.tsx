import React from "react";
import { CheckCircle2, Clock, AlertTriangle, XCircle, Loader2 } from "lucide-react";
import { cn } from "@/lib/utils";
import type { AnalysisStatus } from "@/types";

interface StatusIndicatorProps {
  status: AnalysisStatus | string;
  className?: string;
  showText?: boolean;
}

export function StatusIndicator({
  status,
  className,
  showText = true,
}: StatusIndicatorProps) {
  const normalized = status.toLowerCase();

  const config: Record<
    string,
    { icon: React.ReactNode; label: string; textClass: string; bgClass: string }
  > = {
    completed: {
      icon: <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />,
      label: "Completed",
      textClass: "text-emerald-400",
      bgClass: "bg-emerald-950/30 border-emerald-800/40",
    },
    running: {
      icon: <Loader2 className="w-3.5 h-3.5 text-indigo-400 animate-spin" />,
      label: "Running",
      textClass: "text-indigo-400",
      bgClass: "bg-indigo-950/30 border-indigo-800/40",
    },
    pending: {
      icon: <Clock className="w-3.5 h-3.5 text-amber-400" />,
      label: "Pending",
      textClass: "text-amber-400",
      bgClass: "bg-amber-950/30 border-amber-800/40",
    },
    failed: {
      icon: <XCircle className="w-3.5 h-3.5 text-red-400" />,
      label: "Failed",
      textClass: "text-red-400",
      bgClass: "bg-red-950/30 border-red-800/40",
    },
  };

  const item = config[normalized] || {
    icon: <Clock className="w-3.5 h-3.5 text-slate-400" />,
    label: status,
    textClass: "text-slate-400",
    bgClass: "bg-slate-900 border-slate-800",
  };

  return (
    <div
      className={cn(
        "inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium border",
        item.bgClass,
        className
      )}
    >
      {item.icon}
      {showText && <span className={item.textClass}>{item.label}</span>}
    </div>
  );
}


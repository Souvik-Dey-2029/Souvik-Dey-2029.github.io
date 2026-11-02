import React from "react";

export type BadgeVariant =
  | "critical"
  | "high"
  | "medium"
  | "low"
  | "info"
  | "success"
  | "neutral";

interface BadgeProps {
  children: React.ReactNode;
  variant?: BadgeVariant;
  className?: string;
}

export function Badge({
  children,
  variant = "neutral",
  className = "",
}: BadgeProps) {
  const variantClasses: Record<BadgeVariant, string> = {
    critical: "bg-er-danger text-white border-er-danger",
    high: "bg-er-danger text-white border-er-danger",
    medium: "bg-er-warning text-er-text border-er-border",
    low: "bg-er-info text-white border-er-info",
    info: "bg-er-surface-alt text-er-text border-er-border",
    success: "bg-er-accent text-er-text border-er-border",
    neutral: "bg-er-surface text-er-text border-er-border-muted",
  };

  return (
    <span
      className={`inline-flex items-center px-2 py-0.5 rounded-er-sm text-[11px] font-mono uppercase font-bold border ${variantClasses[variant]} ${className}`}
    >
      {children}
    </span>
  );
}

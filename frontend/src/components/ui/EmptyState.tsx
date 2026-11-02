import React from "react";
import { LucideIcon } from "lucide-react";

interface EmptyStateProps {
  icon?: LucideIcon;
  title: string;
  description: string;
  actionLabel?: string;
  onAction?: () => void;
  className?: string;
}

export function EmptyState({
  icon: Icon,
  title,
  description,
  actionLabel,
  onAction,
  className = "",
}: EmptyStateProps) {
  return (
    <div
      className={`neo-card p-12 text-center flex flex-col items-center justify-center space-y-4 ${className}`}
    >
      {Icon && (
        <div className="w-12 h-12 rounded-er-md bg-er-surface-alt border-2 border-er-border flex items-center justify-center text-er-text-secondary">
          <Icon className="w-6 h-6" />
        </div>
      )}
      <div className="space-y-1 max-w-sm">
        <h3 className="font-display font-semibold text-lg text-er-text">
          {title}
        </h3>
        <p className="text-sm text-er-text-secondary leading-relaxed">
          {description}
        </p>
      </div>
      {actionLabel && onAction && (
        <button
          onClick={onAction}
          className="neo-btn bg-er-accent text-er-text text-sm px-4 py-2 mt-2"
        >
          {actionLabel}
        </button>
      )}
    </div>
  );
}

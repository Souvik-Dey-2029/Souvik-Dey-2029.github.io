import React from "react";

export interface ButtonProps
  extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: "primary" | "secondary" | "danger" | "ghost" | "outline";
  size?: "sm" | "md" | "lg";
  isLoading?: boolean;
}

export function Button({
  children,
  variant = "primary",
  size = "md",
  isLoading = false,
  className = "",
  disabled,
  ...props
}: ButtonProps) {
  const baseClasses = "neo-btn focus-ring font-sans font-semibold";

  const variantClasses = {
    primary: "bg-er-accent text-er-text hover:bg-er-accent-dark shadow-er-md active:shadow-er-sm",
    secondary: "bg-er-surface text-er-text hover:bg-er-surface-alt shadow-er-sm",
    danger: "bg-er-danger text-white hover:opacity-90 shadow-er-md",
    ghost: "bg-transparent text-er-text hover:bg-er-surface-alt border-transparent shadow-none",
    outline: "bg-transparent text-er-text hover:bg-er-surface border-2 border-er-border shadow-er-sm",
  };

  const sizeClasses = {
    sm: "px-2.5 py-1 text-xs",
    md: "px-4 py-2 text-sm",
    lg: "px-6 py-3 text-base",
  };

  return (
    <button
      className={`${baseClasses} ${variantClasses[variant]} ${sizeClasses[size]} ${className}`}
      disabled={disabled || isLoading}
      {...props}
    >
      {isLoading ? (
        <span className="flex items-center gap-2">
          <svg className="animate-spin h-4 w-4" viewBox="0 0 24 24">
            <circle
              className="opacity-25"
              cx="12"
              cy="12"
              r="10"
              stroke="currentColor"
              strokeWidth="4"
              fill="none"
            />
            <path
              className="opacity-75"
              fill="currentColor"
              d="M4 12a8 8 0 018-8v8H4z"
            />
          </svg>
          Loading...
        </span>
      ) : (
        children
      )}
    </button>
  );
}

"use client";

import React, { useState, useRef, useEffect } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useAuth } from "@/components/auth/AuthProvider";
import {
  CreditCard,
  Settings,
  LogOut,
  ExternalLink,
  Shield,
  Sparkles,
  ChevronDown
} from "lucide-react";

interface ProfileMenuProps {
  onOpenPricingModal?: () => void;
  activePlanName?: string;
}

export function ProfileMenu({ onOpenPricingModal, activePlanName = "Free" }: ProfileMenuProps) {
  const { user, userEmail, logout } = useAuth();
  const [isOpen, setIsOpen] = useState(false);
  const menuRef = useRef<HTMLDivElement>(null);
  const router = useRouter();

  const isDemo =
    user?.user_metadata?.role === "demo" ||
    userEmail?.includes("demo") ||
    process.env.NEXT_PUBLIC_DEMO_MODE !== "false";

  // Get user display name or fallback to email prefix
  const displayName = isDemo
    ? "Demo Evaluator"
    : user?.user_metadata?.full_name ||
      user?.user_metadata?.name ||
      (userEmail ? userEmail.split("@")[0] : "Security Auditor");

  // Get user initials
  const initials = displayName
    .split(" ")
    .map((part: string) => part[0])
    .join("")
    .slice(0, 2)
    .toUpperCase();

  // Close on outside click
  useEffect(() => {
    function handleClickOutside(event: MouseEvent) {
      if (menuRef.current && !menuRef.current.contains(event.target as Node)) {
        setIsOpen(false);
      }
    }
    if (isOpen) {
      document.addEventListener("mousedown", handleClickOutside);
    }
    return () => {
      document.removeEventListener("mousedown", handleClickOutside);
    };
  }, [isOpen]);

  // Close on Escape key
  useEffect(() => {
    function handleKeyDown(e: KeyboardEvent) {
      if (e.key === "Escape") {
        setIsOpen(false);
      }
    }
    if (isOpen) {
      document.addEventListener("keydown", handleKeyDown);
    }
    return () => {
      document.removeEventListener("keydown", handleKeyDown);
    };
  }, [isOpen]);

  const handleSignOut = async () => {
    setIsOpen(false);
    await logout();
    router.push("/");
  };

  const handleManagePlan = () => {
    setIsOpen(false);
    if (onOpenPricingModal) {
      onOpenPricingModal();
    } else {
      router.push("/pricing");
    }
  };

  // Badge styling based on plan
  const getBadgeStyle = () => {
    const p = activePlanName.toLowerCase();
    if (p.includes("validation")) {
      return "bg-purple-500/15 text-purple-400 border-purple-500/40";
    }
    if (p.includes("advanced")) {
      return "bg-er-accent/15 text-er-accent border-er-accent/40";
    }
    if (p.includes("basic")) {
      return "bg-blue-500/15 text-blue-400 border-blue-500/40";
    }
    return "bg-er-surface-alt text-er-text-secondary border-er-border";
  };

  return (
    <div className="relative" ref={menuRef}>
      {/* Profile Trigger Button */}
      <button
        onClick={() => setIsOpen(!isOpen)}
        aria-expanded={isOpen}
        aria-haspopup="true"
        aria-label="User account menu"
        className="flex items-center gap-2 p-1 pl-1.5 pr-2.5 rounded-full border-2 border-er-border bg-er-surface hover:border-er-accent transition-all shadow-er-sm hover:shadow-er-md focus:outline-none focus:ring-2 focus:ring-er-accent"
      >
        <div className="w-7 h-7 rounded-full bg-er-accent text-er-text font-mono font-bold text-xs flex items-center justify-center border border-er-border shrink-0">
          {initials || "U"}
        </div>
        <span className="hidden sm:inline-block text-xs font-bold text-er-text max-w-[120px] truncate">
          {displayName}
        </span>
        <ChevronDown
          className={`w-3.5 h-3.5 text-er-text-secondary transition-transform duration-200 ${
            isOpen ? "rotate-180 text-er-text" : ""
          }`}
        />
      </button>

      {/* Popover Dropdown Menu */}
      {isOpen && (
        <div className="absolute right-0 mt-2 w-72 rounded-er-lg border-2 border-er-border bg-er-surface shadow-er-lg p-2.5 z-50 animate-in fade-in zoom-in-95 duration-150">
          {/* Header Info */}
          <div className="p-2.5 border-b-2 border-er-border space-y-1.5">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold text-er-text truncate">{displayName}</span>
              <span
                className={`text-[10px] font-mono font-bold uppercase px-2 py-0.5 rounded border ${getBadgeStyle()}`}
              >
                {activePlanName}
              </span>
            </div>
            <div className="text-[11px] font-mono text-er-text-secondary truncate">
              {userEmail || "anonymous@exploitreplay.io"}
            </div>
          </div>

          {/* Quick Actions */}
          <div className="py-2 space-y-1">
            <button
              onClick={handleManagePlan}
              className="w-full flex items-center justify-between px-3 py-2 text-xs font-semibold rounded-er-md text-er-text hover:bg-er-surface-alt hover:text-er-accent transition-colors"
            >
              <div className="flex items-center gap-2.5">
                <CreditCard className="w-4 h-4 text-er-accent" />
                <span>Plans & Upgrade</span>
              </div>
              <Sparkles className="w-3.5 h-3.5 text-er-accent" />
            </button>

            <Link
              href="/settings"
              onClick={() => setIsOpen(false)}
              className="flex items-center gap-2.5 px-3 py-2 text-xs font-semibold rounded-er-md text-er-text hover:bg-er-surface-alt transition-colors"
            >
              <Settings className="w-4 h-4 text-er-text-secondary" />
              <span>Account Settings</span>
            </Link>

            <Link
              href="/dashboard"
              onClick={() => setIsOpen(false)}
              className="flex items-center gap-2.5 px-3 py-2 text-xs font-semibold rounded-er-md text-er-text hover:bg-er-surface-alt transition-colors"
            >
              <Shield className="w-4 h-4 text-er-text-secondary" />
              <span>Security Workspace</span>
            </Link>
          </div>

          {/* Footer: Exit to Home in Demo, Sign Out when logged in */}
          <div className="pt-2 border-t-2 border-er-border">
            {isDemo ? (
              <Link
                href="/"
                onClick={() => setIsOpen(false)}
                className="w-full flex items-center gap-2.5 px-3 py-2 text-xs font-bold text-er-text-secondary hover:bg-er-surface-alt rounded-er-md transition-colors"
              >
                <LogOut className="w-4 h-4 text-er-text-secondary" />
                <span>Exit to Landing Page</span>
              </Link>
            ) : (
              <button
                onClick={handleSignOut}
                className="w-full flex items-center gap-2.5 px-3 py-2 text-xs font-bold text-er-danger hover:bg-er-danger/10 rounded-er-md transition-colors"
              >
                <LogOut className="w-4 h-4 text-er-danger" />
                <span>Sign Out</span>
              </button>
            )}
          </div>
        </div>
      )}
    </div>
  );
}


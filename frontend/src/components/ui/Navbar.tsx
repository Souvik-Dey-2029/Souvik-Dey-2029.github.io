"use client";

import React from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  ShieldAlert,
  Search,
  Terminal,
  LogOut,
  CreditCard,
  Sparkles,
  ArrowLeft,
} from "lucide-react";
import { useAuth } from "@/components/auth/AuthProvider";
import { ProfileMenu } from "@/components/navigation/ProfileMenu";
import { PlansPopover } from "@/components/pricing/PlansPopover";

interface NavbarProps {
  onSearchClick?: () => void;
}

export function Navbar({ onSearchClick }: NavbarProps) {
  const pathname = usePathname();
  const { logout, userEmail, isAuthenticated } = useAuth();

  return (
    <header className="h-14 border-b-2 border-er-border bg-er-surface sticky top-0 z-40 px-4 md:px-6 flex items-center justify-between">
      {/* Brand & Back to Home */}
      <div className="flex items-center gap-3">
        <Link href="/dashboard" className="flex items-center gap-2.5 group">
          <div className="w-8 h-8 rounded-er-md bg-er-accent border-2 border-er-border flex items-center justify-center text-er-text shadow-er-sm">
            <ShieldAlert className="w-4 h-4 stroke-[2.5]" />
          </div>
          <div className="flex items-baseline gap-1.5">
            <span className="font-display font-bold text-lg text-er-text tracking-tight">
              ExploitReplay
            </span>
            <span className="text-[10px] font-mono font-bold uppercase bg-er-surface-alt border border-er-border text-er-text px-1.5 py-0.2 rounded-er-sm">
              BETA
            </span>
            <span className="hidden sm:inline-flex text-[10px] font-mono font-bold uppercase bg-er-accent/20 border border-er-accent text-er-text px-1.5 py-0.2 rounded-er-sm">
              PUBLIC DEMO
            </span>
          </div>
        </Link>

        {/* Prominent Back to Home link */}
        <Link
          href="/"
          title="Return to public landing page without signing out"
          className="hidden md:flex items-center gap-1.5 px-2.5 py-1 rounded-er-sm bg-er-surface-alt border border-er-border text-xs font-mono font-semibold text-er-text-secondary hover:text-er-text hover:border-er-accent transition-colors shadow-xs ml-2"
        >
          <ArrowLeft className="w-3.5 h-3.5" />
          <span>← Back to Home</span>
        </Link>
      </div>

      {/* Global Actions */}
      <div className="flex items-center gap-3">
        {/* Quick Search */}
        <button
          onClick={onSearchClick}
          className="hidden sm:flex items-center gap-2 px-3 py-1.5 rounded-er-md bg-er-surface-alt border-2 border-er-border text-xs text-er-text-secondary hover:text-er-text transition-colors shadow-er-sm"
        >
          <Search className="w-3.5 h-3.5" />
          <span className="font-mono">Quick Search...</span>
          <kbd className="text-[10px] bg-er-surface border border-er-border px-1 py-0.5 rounded font-mono">
            ⌘K
          </kbd>
        </button>

        {/* Dashboard Top-Navbar Plans Popover Interaction */}
        <PlansPopover />

        {/* Action: New Scan / Analysis */}
        <Link
          href="/analyses/new"
          className="neo-btn bg-er-accent text-er-text text-xs px-3 py-1.5 font-bold"
        >
          <Terminal className="w-3.5 h-3.5" />
          <span>New Analysis</span>
        </Link>

        {/* Profile Menu Dropdown */}
        <ProfileMenu />
      </div>
    </header>
  );
}

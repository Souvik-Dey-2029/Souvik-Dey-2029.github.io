"use client";

import React from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  ShieldAlert,
  Search,
  Terminal,
  LogOut,
} from "lucide-react";
import { useAuth } from "@/components/auth/AuthProvider";

interface NavbarProps {
  onSearchClick?: () => void;
}

export function Navbar({ onSearchClick }: NavbarProps) {
  const pathname = usePathname();
  const { logout, userEmail } = useAuth();

  return (
    <header className="h-14 border-b-2 border-er-border bg-er-surface sticky top-0 z-40 px-4 md:px-6 flex items-center justify-between">
      {/* Brand */}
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
          </div>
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

        {/* Action: New Scan / Analysis */}
        <Link
          href="/analyses/new"
          className="neo-btn bg-er-accent text-er-text text-xs px-3 py-1.5 font-bold"
        >
          <Terminal className="w-3.5 h-3.5" />
          <span>New Analysis</span>
        </Link>

        {/* Action: Logout */}
        <button
          onClick={() => logout()}
          title="Sign out of security terminal"
          className="p-1.5 rounded-er-sm border-2 border-er-border bg-er-surface hover:bg-er-danger-surface hover:text-er-danger transition-colors text-er-text-secondary shadow-er-sm"
        >
          <LogOut className="w-4 h-4" />
        </button>
      </div>
    </header>
  );
}

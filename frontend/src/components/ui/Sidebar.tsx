"use client";

import React from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  LayoutDashboard,
  FolderGit2,
  Activity,
  AlertTriangle,
  Code2,
  Database,
  Cpu,
  Settings,
  CreditCard,
  Zap,
} from "lucide-react";

const navigationItems = [
  { name: "Overview", href: "/dashboard", icon: LayoutDashboard },
  { name: "Projects", href: "/projects", icon: FolderGit2 },
  { name: "Analyses", href: "/analyses", icon: Activity },
  { name: "Findings", href: "/findings", icon: AlertTriangle, badge: "3" },
  { name: "Contract Workspace", href: "/workspace", icon: Code2 },
  { name: "Dynamic Replays", href: "/replays", icon: Cpu },
  { name: "Visual Explorer", href: "/visual-explorer", icon: Activity, badge: "NEW" },
  { name: "Exploit Corpus", href: "/knowledge-base", icon: Database },
  { name: "Plans & Pricing", href: "/pricing", icon: CreditCard },
  { name: "Settings", href: "/settings", icon: Settings },
];

export function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className="w-60 border-r-2 border-er-border bg-er-surface-alt flex flex-col justify-between shrink-0 min-h-[calc(100vh-3.5rem)]">
      <div className="p-3 space-y-1">
        <div className="px-3 py-2 text-[11px] font-mono font-bold uppercase tracking-wider text-er-text-secondary">
          Navigation
        </div>

        {navigationItems.map((item) => {
          const Icon = item.icon;
          const isActive =
            pathname === item.href ||
            (item.href !== "/dashboard" && pathname.startsWith(item.href));

          return (
            <Link
              key={item.name}
              href={item.href}
              className={`flex items-center justify-between px-3 py-2 rounded-er-md text-xs font-semibold border-2 transition-all ${
                isActive
                  ? "bg-er-accent text-er-text border-er-border shadow-er-sm"
                  : "bg-transparent text-er-text-secondary border-transparent hover:bg-er-surface hover:text-er-text hover:border-er-border/40"
              }`}
            >
              <div className="flex items-center gap-2.5">
                <Icon className={`w-4 h-4 ${isActive ? "text-er-text" : "text-er-text-secondary"}`} />
                <span>{item.name}</span>
              </div>
              {item.badge && (
                <span
                  className={`text-[10px] font-mono font-bold px-1.5 py-0.2 rounded-er-sm border ${
                    isActive
                      ? "bg-er-surface text-er-text border-er-border"
                      : "bg-er-danger text-white border-er-border"
                  }`}
                >
                  {item.badge}
                </span>
              )}
            </Link>
          );
        })}
      </div>

      {/* User / Plan Info Footer */}
      <div className="p-3 border-t-2 border-er-border bg-er-surface">
        <div className="p-2.5 rounded-er-md border-2 border-er-border bg-er-surface-alt flex items-center justify-between shadow-er-sm">
          <div className="flex items-center gap-2">
            <div className="w-7 h-7 rounded-er-sm bg-er-accent border border-er-border flex items-center justify-center text-er-text font-bold text-xs">
              <Zap className="w-3.5 h-3.5" />
            </div>
            <div>
              <div className="text-xs font-bold text-er-text">Exploit Dev</div>
              <div className="text-[10px] font-mono text-er-text-secondary">Pro Plan</div>
            </div>
          </div>
          <span className="w-2 h-2 rounded-full bg-er-accent-dark" />
        </div>
      </div>
    </aside>
  );
}

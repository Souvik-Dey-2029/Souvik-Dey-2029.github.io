"use client";

import React from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  LayoutDashboard,
  FolderGit2,
  Activity,
  AlertTriangle,
  Database,
  Settings,
  PlusCircle,
  FileCode2,
} from "lucide-react";
import { cn } from "@/lib/utils";

interface NavItem {
  name: string;
  href: string;
  icon: React.ComponentType<{ className?: string }>;
  isPlaceholder?: boolean;
}

const navItems: NavItem[] = [
  { name: "Overview", href: "/dashboard", icon: LayoutDashboard },
  { name: "Projects", href: "/projects", icon: FolderGit2 },
  { name: "Analyses", href: "/analyses", icon: Activity },
  { name: "Security Findings", href: "/findings", icon: AlertTriangle },
  { name: "Contract Workspace", href: "/workspace", icon: FileCode2 },
  { name: "Knowledge Base", href: "/knowledge-base", icon: Database, isPlaceholder: true },
  { name: "Settings", href: "/settings", icon: Settings },
];

export function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className="w-64 border-r border-[#232836] bg-[#0B0D12] flex flex-col justify-between p-4 shrink-0 h-[calc(100vh-3.5rem)] sticky top-14">
      <div className="space-y-6">
        <div>
          <Link
            href="/analyses/new"
            className="w-full flex items-center justify-center gap-2 bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-medium py-2 px-3 rounded-md transition-colors shadow-sm"
          >
            <PlusCircle className="w-4 h-4" />
            New Security Analysis
          </Link>
        </div>

        <nav className="space-y-1">
          <p className="text-[11px] font-mono uppercase text-[#929BAA] px-3 pb-2 tracking-wider">
            Investigation
          </p>
          {navItems.map((item) => {
            const Icon = item.icon;
            const isActive =
              pathname === item.href ||
              (item.href !== "/dashboard" && pathname?.startsWith(item.href));

            return (
              <Link
                key={item.name}
                href={item.href}
                className={cn(
                  "flex items-center justify-between px-3 py-2 rounded-md text-xs font-medium transition-colors group",
                  isActive
                    ? "bg-[#171B24] text-[#F4F6FA] border border-[#232836]"
                    : "text-[#929BAA] hover:bg-[#11141B] hover:text-[#F4F6FA]"
                )}
              >
                <div className="flex items-center gap-2.5">
                  <Icon
                    className={cn(
                      "w-4 h-4",
                      isActive
                        ? "text-indigo-400"
                        : "text-[#929BAA] group-hover:text-[#F4F6FA]"
                    )}
                  />
                  <span>{item.name}</span>
                </div>
                {item.isPlaceholder && (
                  <span className="text-[9px] font-mono uppercase bg-[#171B24] border border-[#232836] text-[#929BAA] px-1.5 py-0.2 rounded">
                    Soon
                  </span>
                )}
              </Link>
            );
          })}
        </nav>
      </div>

      <div className="p-3 bg-[#11141B] border border-[#232836] rounded-md text-xs">
        <p className="text-[#F4F6FA] font-medium text-xs">ExploitReplay Engine</p>
        <p className="text-[11px] text-[#929BAA] mt-0.5">
          v1.0.0-foundation
        </p>
      </div>
    </aside>
  );
}


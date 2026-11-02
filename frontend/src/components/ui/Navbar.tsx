"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { ShieldAlert, Terminal, CheckCircle2, AlertCircle, ArrowUpRight } from "lucide-react";
import { api } from "@/lib/api";

export function Navbar() {
  const [backendHealthy, setBackendHealthy] = useState<boolean | null>(null);

  useEffect(() => {
    api.checkHealth()
      .then((res) => setBackendHealthy(res.status === "healthy"))
      .catch(() => setBackendHealthy(false));
  }, []);

  return (
    <header className="h-14 border-b border-[#232836] bg-[#0B0D12]/90 backdrop-blur-md sticky top-0 z-40 px-6 flex items-center justify-between">
      <div className="flex items-center gap-6">
        <Link href="/" className="flex items-center gap-2.5 group">
          <div className="w-8 h-8 rounded bg-gradient-to-br from-indigo-500 to-indigo-700 flex items-center justify-center text-white shadow-md shadow-indigo-900/30">
            <ShieldAlert className="w-4 h-4" />
          </div>
          <div className="flex items-baseline gap-1.5">
            <span className="font-semibold text-base text-[#F4F6FA] tracking-tight group-hover:text-indigo-400 transition-colors">
              ExploitReplay
            </span>
            <span className="text-[10px] font-mono uppercase bg-[#171B24] border border-[#232836] text-[#929BAA] px-1.5 py-0.5 rounded">
              Beta
            </span>
          </div>
        </Link>

        {/* Backend health pill */}
        <div className="hidden sm:flex items-center gap-1.5 px-2.5 py-0.5 rounded text-[11px] font-mono border border-[#232836] bg-[#11141B] text-[#929BAA]">
          <span
            className={`w-2 h-2 rounded-full ${
              backendHealthy === true
                ? "bg-emerald-500 shadow-sm shadow-emerald-500/50"
                : backendHealthy === false
                ? "bg-red-500"
                : "bg-amber-500 animate-pulse"
            }`}
          />
          <span>Engine: {backendHealthy ? "Connected" : backendHealthy === false ? "Offline" : "Checking"}</span>
        </div>
      </div>

      <div className="flex items-center gap-3">
        <Link
          href="/dashboard"
          className="text-xs text-[#929BAA] hover:text-[#F4F6FA] px-3 py-1.5 rounded transition-colors"
        >
          Workspace
        </Link>
        <Link
          href="https://github.com"
          target="_blank"
          className="hidden md:flex items-center gap-1 text-xs text-[#929BAA] hover:text-[#F4F6FA] px-3 py-1.5 rounded transition-colors"
        >
          Docs <ArrowUpRight className="w-3 h-3" />
        </Link>
        <Link
          href="/analyses/new"
          className="text-xs font-medium bg-indigo-600 hover:bg-indigo-500 text-white px-3.5 py-1.5 rounded-md transition-colors shadow-sm flex items-center gap-1.5"
        >
          <Terminal className="w-3.5 h-3.5" />
          New Analysis
        </Link>
      </div>
    </header>
  );
}


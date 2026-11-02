"use client";

import React, { useState, useEffect } from "react";
import {
  Settings,
  ShieldCheck,
  Server,
  Database,
  HardDrive,
  Key,
  CheckCircle2,
  AlertTriangle,
  RefreshCw,
  LogOut,
} from "lucide-react";
import { Navbar } from "@/components/ui/Navbar";
import { Sidebar } from "@/components/ui/Sidebar";
import { Button } from "@/components/ui/Button";
import { api } from "@/lib/api";
import { isSupabaseConfigured, getSupabase } from "@/lib/supabase";

export default function SettingsPage() {
  const [healthStatus, setHealthStatus] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  const checkConnectivity = async () => {
    setLoading(true);
    try {
      const res = await api.checkHealth();
      setHealthStatus(res);
    } catch {
      setHealthStatus({ status: "offline", database: "disconnected" });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    checkConnectivity();
  }, []);

  const handleSignOut = async () => {
    localStorage.removeItem("exploitreplay_demo_token");
    const supabase = getSupabase();
    if (supabase) {
      await supabase.auth.signOut();
    }
    window.location.href = "/login";
  };

  return (
    <div className="min-h-screen bg-[#0B0D12] text-[#F4F6FA] flex flex-col">
      <Navbar />
      <div className="flex flex-1">
        <Sidebar />
        <main className="flex-1 p-6 sm:p-8 max-w-4xl overflow-y-auto">
          {/* Header */}
          <div className="pb-6 border-b border-[#232836]">
            <h1 className="text-xl font-bold text-[#F4F6FA] tracking-tight">
              Settings & Platform Telemetry
            </h1>
            <p className="text-xs text-[#929BAA] mt-1">
              Backend architecture health, credentials verification, and development environment.
            </p>
          </div>

          <div className="space-y-6 mt-6">
            {/* Backend & Database Health Status */}
            <div className="p-5 rounded-lg bg-[#11141B] border border-[#232836]">
              <div className="flex items-center justify-between pb-3 border-b border-[#232836] mb-4">
                <div className="flex items-center gap-2">
                  <Server className="w-4 h-4 text-indigo-400" />
                  <h2 className="text-xs font-semibold text-[#F4F6FA] uppercase font-mono tracking-wider">
                    FastAPI Security Engine Status
                  </h2>
                </div>
                <Button
                  size="sm"
                  variant="outline"
                  onClick={checkConnectivity}
                  disabled={loading}
                  className="text-xs"
                >
                  <RefreshCw className={`w-3.5 h-3.5 mr-1 ${loading ? "animate-spin" : ""}`} />
                  Recheck
                </Button>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
                <div className="p-3 rounded bg-[#171B24] border border-[#232836]">
                  <span className="text-[11px] text-[#929BAA] block mb-1">FastAPI Engine</span>
                  <div className="flex items-center gap-1.5 font-medium">
                    <span
                      className={`w-2 h-2 rounded-full ${
                        healthStatus?.status === "healthy" ? "bg-emerald-500" : "bg-red-500"
                      }`}
                    />
                    <span className="capitalize">{healthStatus?.status || "Checking..."}</span>
                  </div>
                </div>

                <div className="p-3 rounded bg-[#171B24] border border-[#232836]">
                  <span className="text-[11px] text-[#929BAA] block mb-1">PostgreSQL Database</span>
                  <div className="flex items-center gap-1.5 font-medium">
                    <span
                      className={`w-2 h-2 rounded-full ${
                        healthStatus?.database === "connected" ? "bg-emerald-500" : "bg-red-500"
                      }`}
                    />
                    <span className="capitalize">{healthStatus?.database || "Checking..."}</span>
                  </div>
                </div>

                <div className="p-3 rounded bg-[#171B24] border border-[#232836]">
                  <span className="text-[11px] text-[#929BAA] block mb-1">Environment</span>
                  <span className="font-mono text-indigo-300">
                    {healthStatus?.environment || "development"}
                  </span>
                </div>
              </div>
            </div>

            {/* Supabase Cloud Status */}
            <div className="p-5 rounded-lg bg-[#11141B] border border-[#232836]">
              <div className="flex items-center gap-2 pb-3 border-b border-[#232836] mb-4">
                <Database className="w-4 h-4 text-indigo-400" />
                <h2 className="text-xs font-semibold text-[#F4F6FA] uppercase font-mono tracking-wider">
                  Supabase Cloud Authentication & Private Storage
                </h2>
              </div>

              <div className="space-y-3 text-xs text-[#929BAA]">
                <div className="flex items-center justify-between p-3 rounded bg-[#171B24] border border-[#232836]">
                  <div>
                    <p className="font-medium text-[#F4F6FA]">Supabase Auth Client</p>
                    <p className="text-[11px]">User authentication & JWT session management</p>
                  </div>
                  <span
                    className={`px-2 py-0.5 rounded text-[11px] font-mono border ${
                      isSupabaseConfigured
                        ? "bg-emerald-950/40 text-emerald-400 border-emerald-800/40"
                        : "bg-amber-950/40 text-amber-400 border-amber-800/40"
                    }`}
                  >
                    {isSupabaseConfigured ? "Connected" : "Dev Fallback Mode"}
                  </span>
                </div>

                <div className="flex items-center justify-between p-3 rounded bg-[#171B24] border border-[#232836]">
                  <div>
                    <p className="font-medium text-[#F4F6FA]">Contracts Storage Bucket</p>
                    <p className="text-[11px]">Private encrypted bucket for user Solidity sources</p>
                  </div>
                  <span className="px-2 py-0.5 rounded text-[11px] font-mono border bg-emerald-950/40 text-emerald-400 border-emerald-800/40">
                    Active (Private)
                  </span>
                </div>
              </div>
            </div>

            {/* Account & Session */}
            <div className="p-5 rounded-lg bg-[#11141B] border border-[#232836] flex items-center justify-between">
              <div>
                <h3 className="text-sm font-semibold text-[#F4F6FA]">Account Session</h3>
                <p className="text-xs text-[#929BAA] mt-0.5">
                  End current session on this device.
                </p>
              </div>
              <Button
                variant="destructive"
                size="sm"
                onClick={handleSignOut}
                className="text-xs"
              >
                <LogOut className="w-3.5 h-3.5 mr-1.5" /> Sign Out
              </Button>
            </div>
          </div>
        </main>
      </div>
    </div>
  );
}


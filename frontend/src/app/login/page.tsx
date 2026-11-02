"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ShieldAlert, ArrowRight, Lock, Mail } from "lucide-react";
import InteractiveParticleField from "@/components/background/InteractiveParticleField";
import CursorGlow from "@/components/background/CursorGlow";

export default function LoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);

  const handleLogin = (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setTimeout(() => {
      setLoading(false);
      router.push("/dashboard");
    }, 800);
  };

  return (
    <div className="min-h-screen bg-er-bg text-er-text flex items-center justify-center p-4 relative selection:bg-er-accent">
      <InteractiveParticleField />
      <CursorGlow />

      <div className="w-full max-w-md space-y-6 relative z-10 animate-fade-in-up">
        {/* Logo */}
        <div className="text-center space-y-2">
          <Link href="/" className="inline-flex items-center gap-2 group">
            <div className="w-9 h-9 rounded-er-md bg-er-accent border-2 border-er-border flex items-center justify-center text-er-text shadow-er-sm">
              <ShieldAlert className="w-5 h-5 stroke-[2.5]" />
            </div>
            <span className="font-display font-black text-2xl text-er-text tracking-tight">
              ExploitReplay
            </span>
          </Link>
          <p className="text-xs font-mono font-bold text-er-text-secondary uppercase">
            // Smart Contract Security Platform
          </p>
        </div>

        {/* Card Form */}
        <form onSubmit={handleLogin} className="neo-card p-8 space-y-5 bg-er-surface">
          <h2 className="font-display font-bold text-xl text-er-text border-b-2 border-er-border pb-3">
            Sign In to Terminal
          </h2>

          <div className="space-y-1">
            <label className="text-xs font-mono font-bold uppercase text-er-text">
              Email Address
            </label>
            <div className="relative">
              <Mail className="absolute left-3 top-2.5 w-4 h-4 text-er-text-secondary" />
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="auditor@exploitreplay.io"
                className="w-full pl-9 pr-3 py-2 border-2 border-er-border rounded-er-md bg-er-surface text-xs font-mono focus-ring shadow-er-sm"
                required
              />
            </div>
          </div>

          <div className="space-y-1">
            <div className="flex justify-between items-center">
              <label className="text-xs font-mono font-bold uppercase text-er-text">
                Password
              </label>
              <Link
                href="/forgot-password"
                className="text-[11px] font-mono text-er-text-secondary hover:underline"
              >
                Forgot?
              </Link>
            </div>
            <div className="relative">
              <Lock className="absolute left-3 top-2.5 w-4 h-4 text-er-text-secondary" />
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••••••"
                className="w-full pl-9 pr-3 py-2 border-2 border-er-border rounded-er-md bg-er-surface text-xs font-mono focus-ring shadow-er-sm"
                required
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={loading}
            className="neo-btn w-full bg-er-accent text-er-text font-bold text-xs py-2.5 flex items-center justify-center gap-2 shadow-er-md hover:bg-er-accent-dark mt-2"
          >
            <span>{loading ? "Authenticating..." : "Access Dashboard"}</span>
            <ArrowRight className="w-4 h-4 stroke-[2.5]" />
          </button>

          <div className="text-center pt-2 border-t-2 border-er-border text-xs text-er-text-secondary font-medium">
            Don&apos;t have an account?{" "}
            <Link href="/register" className="font-bold text-er-text underline hover:text-er-accent-dark">
              Register now
            </Link>
          </div>
        </form>
      </div>
    </div>
  );
}

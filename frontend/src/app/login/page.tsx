"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ShieldAlert, ArrowRight, Lock, Mail, AlertCircle, Sparkles } from "lucide-react";
import SecurityDataField from "@/components/background/SecurityDataField";
import CustomCursor from "@/components/background/CustomCursor";
import { LoginDecorations } from "@/components/auth/LoginDecorations";
import { useAuth } from "@/components/auth/AuthProvider";
import { getSupabase } from "@/lib/supabase";

export default function LoginPage() {
  const router = useRouter();
  const { login } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const isDemo = process.env.NEXT_PUBLIC_DEMO_MODE !== "false";

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setErrorMessage(null);

    try {
      const supabase = getSupabase();
      if (supabase) {
        const { data, error } = await supabase.auth.signInWithPassword({
          email,
          password,
        });

        if (error) {
          throw new Error(error.message);
        }

        login(email, data.session || undefined);
      } else {
        login(email, "dev_authenticated_jwt_token");
      }
    } catch (err: unknown) {
      setErrorMessage(err instanceof Error ? err.message : "Authentication failed. Please verify credentials.");
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-er-bg text-er-text flex items-center justify-center p-4 relative selection:bg-er-accent overflow-hidden">
      <SecurityDataField />
      <CustomCursor />
      <LoginDecorations />

      <div className="w-full max-w-md space-y-6 relative z-10 animate-fade-in-up">
        {/* Brand Header */}
        <div className="text-center space-y-2">
          <Link href="/" className="inline-flex items-center gap-2.5 group">
            <div className="w-10 h-10 rounded-er-md bg-er-accent border-2 border-er-border flex items-center justify-center text-er-text shadow-er-sm group-hover:rotate-6 transition-transform">
              <ShieldAlert className="w-5 h-5 stroke-[2.5]" />
            </div>
            <span className="font-display font-black text-3xl text-er-text tracking-tight">
              ExploitReplay
            </span>
          </Link>
          <div className="inline-flex items-center gap-2 px-2.5 py-0.5 rounded-er-sm border border-er-border/60 bg-er-surface text-[11px] font-mono font-bold text-er-text-secondary">
            <span className="w-2 h-2 rounded-full bg-er-accent-dark animate-pulse" />
            <span>TERMINAL ACCESS // V1.0</span>
          </div>
        </div>

        {/* Demo Mode Quick Access Banner */}
        {isDemo && (
          <div className="p-4 bg-er-accent/15 border-2 border-er-border rounded-er-md shadow-er-sm space-y-3">
            <div className="flex items-center gap-2 text-xs font-mono font-bold text-er-text">
              <Sparkles className="w-4 h-4 text-er-accent-dark shrink-0" />
              <span>Public Demo Mode is Active</span>
            </div>
            <p className="text-xs text-er-text-secondary leading-relaxed">
              No account, password, or email verification is required for evaluators. You can access all features immediately.
            </p>
            <Link
              href="/dashboard"
              className="neo-btn w-full bg-er-accent text-er-text font-bold text-xs py-2.5 flex items-center justify-center gap-2 shadow-er-sm hover:bg-er-accent-dark transition-colors"
            >
              <span>Launch Demo Terminal Directly</span>
              <ArrowRight className="w-4 h-4 stroke-[2.5]" />
            </Link>
          </div>
        )}

        {/* Card Form */}
        <form onSubmit={handleLogin} className="neo-card p-8 space-y-5 bg-er-surface border-2 border-er-border shadow-er-lg">
          <div className="flex items-center justify-between border-b-2 border-er-border pb-3">
            <h2 className="font-display font-bold text-xl text-er-text">
              {isDemo ? "Auditor Sign In (Optional)" : "Sign In to Terminal"}
            </h2>
            <span className="text-[10px] font-mono font-bold uppercase bg-er-accent text-er-text border border-er-border px-2 py-0.5 rounded-er-sm">
              SECURE
            </span>
          </div>

          {errorMessage && (
            <div className="p-3 bg-er-danger-surface border-2 border-er-danger rounded-er-sm text-xs font-mono font-bold text-er-danger flex items-center gap-2">
              <AlertCircle className="w-4 h-4 shrink-0" />
              <span>{errorMessage}</span>
            </div>
          )}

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
            className="neo-btn w-full bg-er-surface text-er-text font-bold text-xs py-3 flex items-center justify-center gap-2 border-2 border-er-border shadow-er-md hover:bg-er-surface-alt mt-2 group"
          >
            <span>{loading ? "Authenticating Session..." : "Sign In With Password"}</span>
            <ArrowRight className="w-4 h-4 stroke-[2.5] group-hover:translate-x-1 transition-transform" />
          </button>

          <div className="text-center pt-2 border-t-2 border-er-border text-xs text-er-text-secondary font-medium">
            Don&apos;t have an account?{" "}
            <Link href="/register" className="font-bold text-er-text underline hover:text-er-accent-dark">
              Register new auditor
            </Link>
          </div>
        </form>

        <div className="text-center text-[11px] font-mono text-er-text-secondary/70">
          🔒 Public evaluation mode available without authentication.
        </div>
      </div>
    </div>
  );
}

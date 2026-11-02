"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ShieldAlert, ArrowRight, Lock, Mail, User } from "lucide-react";
import InteractiveParticleField from "@/components/background/InteractiveParticleField";
import CursorGlow from "@/components/background/CursorGlow";

export default function RegisterPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);

  const handleRegister = (e: React.FormEvent) => {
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

        <form onSubmit={handleRegister} className="neo-card p-8 space-y-5 bg-er-surface">
          <h2 className="font-display font-bold text-xl text-er-text border-b-2 border-er-border pb-3">
            Create Auditor Account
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
                placeholder="researcher@secops.eth"
                className="w-full pl-9 pr-3 py-2 border-2 border-er-border rounded-er-md bg-er-surface text-xs font-mono focus-ring shadow-er-sm"
                required
              />
            </div>
          </div>

          <div className="space-y-1">
            <label className="text-xs font-mono font-bold uppercase text-er-text">
              Password
            </label>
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
            <span>{loading ? "Registering..." : "Create Account"}</span>
            <ArrowRight className="w-4 h-4 stroke-[2.5]" />
          </button>

          <div className="text-center pt-2 border-t-2 border-er-border text-xs text-er-text-secondary font-medium">
            Already registered?{" "}
            <Link href="/login" className="font-bold text-er-text underline hover:text-er-accent-dark">
              Sign in
            </Link>
          </div>
        </form>
      </div>
    </div>
  );
}

"use client";

import React, { useState } from "react";
import Link from "next/link";
import { ShieldAlert, ArrowLeft, Mail } from "lucide-react";
import InteractiveParticleField from "@/components/background/InteractiveParticleField";
import CursorGlow from "@/components/background/CursorGlow";

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [sent, setSent] = useState(false);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setSent(true);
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
        </div>

        <form onSubmit={handleSubmit} className="neo-card p-8 space-y-5 bg-er-surface">
          <h2 className="font-display font-bold text-xl text-er-text border-b-2 border-er-border pb-3">
            Reset Password
          </h2>

          {sent ? (
            <div className="p-4 bg-er-accent/20 border-2 border-er-border rounded-er-md text-xs font-mono font-bold text-er-text">
              Password reset link sent to {email}. Check your inbox.
            </div>
          ) : (
            <>
              <p className="text-xs text-er-text-secondary font-medium">
                Enter your email address and we will dispatch a secure recovery token.
              </p>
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
                    placeholder="auditor@secops.io"
                    className="w-full pl-9 pr-3 py-2 border-2 border-er-border rounded-er-md bg-er-surface text-xs font-mono focus-ring shadow-er-sm"
                    required
                  />
                </div>
              </div>

              <button
                type="submit"
                className="neo-btn w-full bg-er-accent text-er-text font-bold text-xs py-2.5 shadow-er-md hover:bg-er-accent-dark mt-2"
              >
                Send Reset Link
              </button>
            </>
          )}

          <div className="text-center pt-2 border-t-2 border-er-border text-xs">
            <Link
              href="/login"
              className="inline-flex items-center gap-1.5 text-er-text-secondary hover:text-er-text font-bold"
            >
              <ArrowLeft className="w-3.5 h-3.5" />
              <span>Back to Sign In</span>
            </Link>
          </div>
        </form>
      </div>
    </div>
  );
}

"use client";

import React, { useState } from "react";
import Link from "next/link";
import { ShieldAlert, Mail, ArrowLeft } from "lucide-react";
import { getSupabase } from "@/lib/supabase";
import { Button } from "@/components/ui/Button";

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [loading, setLoading] = useState(false);
  const [submitted, setSubmitted] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleReset = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);

    const supabase = getSupabase();
    if (!supabase) {
      setSubmitted(true);
      setLoading(false);
      return;
    }

    const { error: resetError } = await supabase.auth.resetPasswordForEmail(email, {
      redirectTo: `${window.location.origin}/reset-password`,
    });

    if (resetError) {
      setError(resetError.message);
      setLoading(false);
    } else {
      setSubmitted(true);
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#0B0D12] text-[#F4F6FA] flex flex-col justify-center items-center px-4">
      <div className="w-full max-w-md bg-[#11141B] border border-[#232836] rounded-lg p-8 shadow-2xl">
        <div className="flex flex-col items-center text-center mb-8">
          <div className="w-10 h-10 rounded bg-gradient-to-br from-indigo-500 to-indigo-700 flex items-center justify-center text-white mb-3 shadow-md shadow-indigo-900/30">
            <ShieldAlert className="w-5 h-5" />
          </div>
          <h1 className="text-xl font-bold text-[#F4F6FA]">Reset Password</h1>
          <p className="text-xs text-[#929BAA] mt-1">
            We will send password reset instructions to your email
          </p>
        </div>

        {error && (
          <div className="mb-5 p-3 rounded bg-red-950/40 border border-red-800/50 text-red-400 text-xs">
            {error}
          </div>
        )}

        {submitted ? (
          <div className="p-4 rounded bg-indigo-950/30 border border-indigo-800/40 text-indigo-300 text-xs text-center space-y-3">
            <p className="font-medium">Password reset link sent!</p>
            <p className="text-[#929BAA]">
              If an account exists for {email}, you will receive a reset link shortly.
            </p>
            <Link
              href="/login"
              className="inline-flex items-center gap-1.5 text-xs text-indigo-400 hover:text-indigo-300 pt-2"
            >
              <ArrowLeft className="w-3.5 h-3.5" /> Back to Sign In
            </Link>
          </div>
        ) : (
          <form onSubmit={handleReset} className="space-y-4">
            <div>
              <label className="block text-xs font-medium text-[#929BAA] mb-1.5">
                Email Address
              </label>
              <div className="relative">
                <Mail className="w-4 h-4 text-[#929BAA] absolute left-3 top-2.5" />
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="developer@protocol.io"
                  className="w-full bg-[#171B24] border border-[#232836] rounded-md pl-9 pr-3 py-2 text-sm text-[#F4F6FA] placeholder-[#475266] focus:outline-none focus:border-indigo-500"
                />
              </div>
            </div>

            <Button
              type="submit"
              isLoading={loading}
              className="w-full py-2.5 text-sm"
            >
              Send Reset Link
            </Button>

            <div className="text-center pt-2">
              <Link
                href="/login"
                className="inline-flex items-center gap-1.5 text-xs text-[#929BAA] hover:text-[#F4F6FA]"
              >
                <ArrowLeft className="w-3.5 h-3.5" /> Back to Sign In
              </Link>
            </div>
          </form>
        )}
      </div>
    </div>
  );
}


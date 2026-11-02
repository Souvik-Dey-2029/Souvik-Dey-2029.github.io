"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ShieldAlert, KeyRound, Mail, User } from "lucide-react";
import { getSupabase } from "@/lib/supabase";
import { Button } from "@/components/ui/Button";

export default function RegisterPage() {
  const router = useRouter();
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState(false);

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);

    const supabase = getSupabase();
    if (!supabase) {
      // In dev mode without configured Supabase, use local demo auth token
      localStorage.setItem("exploitreplay_demo_token", "demo-token");
      router.push("/dashboard");
      return;
    }

    const { error: signUpError } = await supabase.auth.signUp({
      email,
      password,
      options: {
        data: {
          full_name: fullName,
        },
      },
    });

    if (signUpError) {
      setError(signUpError.message);
      setLoading(false);
    } else {
      setSuccess(true);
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
          <h1 className="text-xl font-bold text-[#F4F6FA]">Create your Account</h1>
          <p className="text-xs text-[#929BAA] mt-1">
            Join ExploitReplay smart contract security platform
          </p>
        </div>

        {error && (
          <div className="mb-5 p-3 rounded bg-red-950/40 border border-red-800/50 text-red-400 text-xs">
            {error}
          </div>
        )}

        {success ? (
          <div className="p-4 rounded bg-emerald-950/30 border border-emerald-800/40 text-emerald-400 text-xs text-center space-y-3">
            <p className="font-medium text-sm">Account created successfully!</p>
            <p className="text-slate-400">
              Check your email for the confirmation link, or proceed to sign in.
            </p>
            <Button
              variant="outline"
              onClick={() => router.push("/login")}
              className="mt-2 w-full text-xs"
            >
              Go to Sign In
            </Button>
          </div>
        ) : (
          <form onSubmit={handleRegister} className="space-y-4">
            <div>
              <label className="block text-xs font-medium text-[#929BAA] mb-1.5">
                Full Name
              </label>
              <div className="relative">
                <User className="w-4 h-4 text-[#929BAA] absolute left-3 top-2.5" />
                <input
                  type="text"
                  required
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="Satoshi Nakamoto"
                  className="w-full bg-[#171B24] border border-[#232836] rounded-md pl-9 pr-3 py-2 text-sm text-[#F4F6FA] placeholder-[#475266] focus:outline-none focus:border-indigo-500"
                />
              </div>
            </div>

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

            <div>
              <label className="block text-xs font-medium text-[#929BAA] mb-1.5">
                Password
              </label>
              <div className="relative">
                <KeyRound className="w-4 h-4 text-[#929BAA] absolute left-3 top-2.5" />
                <input
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                  minLength={6}
                  className="w-full bg-[#171B24] border border-[#232836] rounded-md pl-9 pr-3 py-2 text-sm text-[#F4F6FA] placeholder-[#475266] focus:outline-none focus:border-indigo-500"
                />
              </div>
            </div>

            <Button
              type="submit"
              isLoading={loading}
              className="w-full py-2.5 text-sm"
            >
              Create Account
            </Button>
          </form>
        )}

        <p className="text-center text-xs text-[#929BAA] mt-6">
          Already have an account?{" "}
          <Link href="/login" className="text-indigo-400 hover:text-indigo-300 font-medium">
            Sign In
          </Link>
        </p>
      </div>
    </div>
  );
}


"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ShieldAlert, ArrowRight, KeyRound, Mail } from "lucide-react";
import { getSupabase, isSupabaseConfigured } from "@/lib/supabase";
import { Button } from "@/components/ui/Button";

export default function LoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleLogin = async (e: React.FormEvent) => {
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

    const { error: authError } = await supabase.auth.signInWithPassword({
      email,
      password,
    });

    if (authError) {
      setError(authError.message);
      setLoading(false);
    } else {
      router.push("/dashboard");
    }
  };

  const handleDemoLogin = () => {
    localStorage.setItem("exploitreplay_demo_token", "demo-token");
    router.push("/dashboard");
  };

  return (
    <div className="min-h-screen bg-[#0B0D12] text-[#F4F6FA] flex flex-col justify-center items-center px-4">
      <div className="w-full max-w-md bg-[#11141B] border border-[#232836] rounded-lg p-8 shadow-2xl">
        <div className="flex flex-col items-center text-center mb-8">
          <div className="w-10 h-10 rounded bg-gradient-to-br from-indigo-500 to-indigo-700 flex items-center justify-center text-white mb-3 shadow-md shadow-indigo-900/30">
            <ShieldAlert className="w-5 h-5" />
          </div>
          <h1 className="text-xl font-bold text-[#F4F6FA]">Sign in to ExploitReplay</h1>
          <p className="text-xs text-[#929BAA] mt-1">
            Access your smart contract security workspaces
          </p>
        </div>

        {error && (
          <div className="mb-5 p-3 rounded bg-red-950/40 border border-red-800/50 text-red-400 text-xs">
            {error}
          </div>
        )}

        <form onSubmit={handleLogin} className="space-y-4">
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
            <div className="flex items-center justify-between mb-1.5">
              <label className="text-xs font-medium text-[#929BAA]">
                Password
              </label>
              <Link
                href="/forgot-password"
                className="text-xs text-indigo-400 hover:text-indigo-300"
              >
                Forgot password?
              </Link>
            </div>
            <div className="relative">
              <KeyRound className="w-4 h-4 text-[#929BAA] absolute left-3 top-2.5" />
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                className="w-full bg-[#171B24] border border-[#232836] rounded-md pl-9 pr-3 py-2 text-sm text-[#F4F6FA] placeholder-[#475266] focus:outline-none focus:border-indigo-500"
              />
            </div>
          </div>

          <Button
            type="submit"
            isLoading={loading}
            className="w-full py-2.5 text-sm"
          >
            Sign In with Email
          </Button>
        </form>

        <div className="relative my-6">
          <div className="absolute inset-0 flex items-center">
            <div className="w-full border-t border-[#232836]" />
          </div>
          <div className="relative flex justify-center text-xs uppercase font-mono">
            <span className="bg-[#11141B] px-2 text-[#929BAA]">Or</span>
          </div>
        </div>

        <Button
          type="button"
          variant="secondary"
          onClick={handleDemoLogin}
          className="w-full py-2.5 text-xs font-mono"
        >
          Continue in Development Mode
        </Button>

        <p className="text-center text-xs text-[#929BAA] mt-6">
          Don&apos;t have an account?{" "}
          <Link href="/register" className="text-indigo-400 hover:text-indigo-300 font-medium">
            Create account
          </Link>
        </p>
      </div>
    </div>
  );
}


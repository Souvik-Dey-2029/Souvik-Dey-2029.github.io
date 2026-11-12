"use client";

import React, { useState, useEffect } from "react";
import Link from "next/link";
import { ShieldAlert, Terminal, Sparkles, CreditCard } from "lucide-react";
import { useAuth } from "@/components/auth/AuthProvider";
import { ProfileMenu } from "@/components/navigation/ProfileMenu";
import { PricingModal } from "@/components/pricing/PricingModal";
import { MagneticButton } from "@/components/motion/MagneticButton";
import { getPlansCatalog, getMyPaymentProfile, getPaymentConfig } from "@/lib/api";
import type { PlanDetail } from "@/types";

export function LandingNavbar() {
  const { isAuthenticated, isLoading, userEmail } = useAuth();
  const [isPricingModalOpen, setIsPricingModalOpen] = useState(false);
  const [plans, setPlans] = useState<PlanDetail[]>([]);
  const [activePlans, setActivePlans] = useState<string[]>([]);
  const [currency, setCurrency] = useState<string>("USD");
  const [isDemoMode, setIsDemoMode] = useState<boolean>(false);

  // Fetch plans and profile when modal or navbar loads
  useEffect(() => {
    async function loadPaymentData() {
      try {
        const [plansRes, configRes] = await Promise.allSettled([
          getPlansCatalog(),
          getPaymentConfig(),
        ]);

        if (plansRes.status === "fulfilled") {
          setPlans(plansRes.value.plans.filter((p: any) => p.id !== "pay_per_verification"));
          setCurrency(plansRes.value.currency || "USD");
        }

        if (configRes.status === "fulfilled") {
          setIsDemoMode(Boolean(configRes.value.payment_demo_mode));
        }

        if (isAuthenticated) {
          const profileRes = await getMyPaymentProfile();
          if (profileRes?.active_plans) {
            setActivePlans(profileRes.active_plans);
          }
        }
      } catch (err) {
        console.warn("Failed loading navbar monetization data:", err);
      }
    }

    loadPaymentData();
  }, [isAuthenticated]);

  // Compute active plan title
  const getActivePlanName = () => {
    if (!isAuthenticated) return "Free";
    if (activePlans.includes("full_validation")) return "Full Validation";
    if (activePlans.includes("advanced_investigation")) return "Advanced";
    if (activePlans.includes("basic_scan")) return "Basic";
    return "Free Plan";
  };

  const handlePaymentSuccess = () => {
    // Refresh user profile after payment
    getMyPaymentProfile()
      .then((res) => {
        if (res?.active_plans) setActivePlans(res.active_plans);
      })
      .catch(() => {});
  };

  return (
    <>
      <header className="border-b-2 border-er-border bg-er-surface/90 backdrop-blur-md sticky top-0 z-40 px-6 py-3.5 flex items-center justify-between">
        {/* Brand */}
        <div className="flex items-center gap-3">
          <Link href="/" className="flex items-center gap-2.5 group">
            <div className="w-8 h-8 rounded-er-md bg-er-accent border-2 border-er-border flex items-center justify-center text-er-text shadow-er-sm group-hover:rotate-6 transition-transform">
              <ShieldAlert className="w-4 h-4 stroke-[2.5]" />
            </div>
            <div className="flex items-baseline gap-1.5">
              <span className="font-display font-bold text-lg text-er-text tracking-tight">
                ExploitReplay
              </span>
              <span className="text-[10px] font-mono font-bold uppercase bg-er-surface-alt border border-er-border text-er-text px-1.5 py-0.2 rounded-er-sm">
                Beta
              </span>
            </div>
          </Link>
        </div>

        {/* Center links: Strong visual hierarchy, comfortable click targets, subtle depth */}
        <nav className="hidden md:flex items-center gap-7 text-xs font-bold tracking-tight">
          <a
            href="#features"
            className="text-er-text-secondary hover:text-er-text hover:underline transition-colors py-1.5"
          >
            Features
          </a>
          <a
            href="#how-it-works"
            className="text-er-text-secondary hover:text-er-text hover:underline transition-colors py-1.5"
          >
            How It Works
          </a>
          <Link
            href="/knowledge-base"
            className="text-er-text-secondary hover:text-er-text hover:underline transition-colors py-1.5"
          >
            Exploit Corpus
          </Link>
          <Link
            href="/workspace"
            className="text-er-text-secondary hover:text-er-text hover:underline transition-colors py-1.5"
          >
            Workspace
          </Link>
          <Link
            href="/visual-explorer"
            className="text-er-text-secondary hover:text-er-text hover:underline transition-colors py-1.5"
          >
            Visual Explorer
          </Link>
          <button
            onClick={() => setIsPricingModalOpen(true)}
            className="flex items-center gap-1.5 px-2.5 py-1 rounded-er-sm bg-er-surface-alt border border-er-border text-er-text hover:border-er-accent hover:text-er-accent transition-all shadow-xs"
          >
            <span>Pricing</span>
            <Sparkles className="w-3.5 h-3.5 text-er-accent" />
          </button>
        </nav>

        {/* Right Actions: Authentication Aware with strong visual hierarchy */}
        <div className="flex items-center gap-3.5">
          {isLoading ? (
            // Subtle loading skeleton during session restoration to prevent navigation flash
            <div className="w-24 h-9 bg-er-surface-alt border-2 border-er-border/50 rounded-er-md animate-pulse" />
          ) : isAuthenticated ? (
            // Logged-in navigation state
            <>
              {/* Plans & Upgrade CTA button */}
              <button
                onClick={() => setIsPricingModalOpen(true)}
                className="hidden sm:inline-flex items-center gap-1.5 px-3.5 py-2 rounded-er-md bg-er-accent/15 border-2 border-er-accent text-er-text hover:bg-er-accent hover:text-er-text text-xs font-bold transition-all shadow-er-sm hover:shadow-er-md"
              >
                <Sparkles className="w-3.5 h-3.5 text-er-accent" />
                <span>Plans & Upgrade</span>
              </button>

              {/* Start Investigating CTA */}
              <MagneticButton>
                <Link
                  href="/dashboard"
                  className="neo-btn bg-er-accent text-er-text text-xs font-bold px-4 py-2 group shadow-er-sm hover:shadow-er-md flex items-center gap-1.5"
                >
                  <Terminal className="w-3.5 h-3.5 group-hover:rotate-12 transition-transform" />
                  <span>Workspace</span>
                </Link>
              </MagneticButton>

              {/* Compact User Profile Menu */}
              <ProfileMenu
                onOpenPricingModal={() => setIsPricingModalOpen(true)}
                activePlanName={getActivePlanName()}
              />
            </>
          ) : (
            // Public Demo navigation state: No login or signup required
            <>
              <Link
                href="/dashboard"
                className="hidden sm:inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-er-sm bg-er-surface-alt border border-er-border text-xs font-mono font-bold text-er-text hover:border-er-accent transition-colors"
                title="Public evaluation mode - no registration required"
              >
                <span className="w-2 h-2 rounded-full bg-er-accent animate-pulse" />
                <span>Public Demo</span>
              </Link>
              <MagneticButton>
                <Link
                  href="/dashboard"
                  className="neo-btn bg-er-surface text-er-text text-xs font-bold px-3.5 py-2 border-2 border-er-border shadow-er-sm hover:bg-er-surface-alt"
                >
                  <span>Dashboard</span>
                </Link>
              </MagneticButton>
              <MagneticButton>
                <Link
                  href="/analyses/new"
                  className="neo-btn bg-er-accent text-er-text text-xs font-bold px-4 py-2 group shadow-er-sm hover:shadow-er-md flex items-center gap-1.5"
                >
                  <Terminal className="w-3.5 h-3.5 group-hover:rotate-12 transition-transform" />
                  <span>Start Investigating</span>
                </Link>
              </MagneticButton>
            </>
          )}
        </div>
      </header>

      {/* Premium Animated Pricing Modal */}
      <PricingModal
        isOpen={isPricingModalOpen}
        onClose={() => setIsPricingModalOpen(false)}
        plans={plans}
        activePlans={activePlans}
        currency={currency}
        isDemoMode={isDemoMode}
        onPaymentSuccess={handlePaymentSuccess}
      />
    </>
  );
}


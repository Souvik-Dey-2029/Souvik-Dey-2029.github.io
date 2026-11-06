"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import {
  Check,
  ShieldCheck,
  Zap,
  ArrowRight,
  Sparkles,
  Loader2,
  Calendar,
  CreditCard,
  Layers,
  Activity,
  Code2
} from "lucide-react";
import {
  getPlansCatalog,
  getMyPaymentProfile,
  getPaymentConfig,
  getTransactions,
  executeDemoCheckout
} from "@/lib/api";
import { PayPalCheckoutButton } from "@/components/payments/PayPalCheckoutButton";
import type { PlanDetail, PaymentTransactionSummary } from "@/types";

// Reliable fallback plans to guarantee immediate rendering
const DEFAULT_PLANS: PlanDetail[] = [
  {
    id: "basic_scan",
    name: "Basic Scan",
    description: "Essential automated Solidity AST security analysis with source evidence and audit summary.",
    price: 19.0,
    currency: "USD",
    recommended: false,
    coming_soon: false,
    tier: 1,
    features: [
      { name: "Solidity Static Analysis", included: true, description: "Reentrancy and access-control vulnerability detection" },
      { name: "AST Code Evidence & Context", included: true, description: "Exact line ranges, function scope, and modifier checks" },
      { name: "Audit Report Generation", included: true, description: "JSON and Markdown security audit summaries" },
      { name: "Historical Exploit Intelligence", included: false, description: "Incident root-cause and precondition correlation" },
      { name: "Foundry Exploit Replay", included: false, description: "Automated EVM replay & verification" },
    ],
  },
  {
    id: "advanced_investigation",
    name: "Advanced Investigation",
    description: "Comprehensive security analysis paired with historical exploit correlation and attack precondition analysis.",
    price: 49.0,
    currency: "USD",
    recommended: true,
    coming_soon: false,
    tier: 2,
    features: [
      { name: "Solidity Static Analysis", included: true, description: "Reentrancy and access-control vulnerability detection" },
      { name: "AST Code Evidence & Context", included: true, description: "Exact line ranges, function scope, and modifier checks" },
      { name: "Audit Report Generation", included: true, description: "JSON and Markdown security audit summaries" },
      { name: "Historical Exploit Intelligence", included: true, description: "Incident root-cause and precondition correlation" },
      { name: "Remediation & Patch Guidance", included: true, description: "Actionable fixes and verified attack patterns" },
      { name: "Foundry Exploit Replay", included: false, description: "Automated EVM replay & verification" },
    ],
  },
  {
    id: "full_validation",
    name: "Full Validation",
    description: "All advanced investigation capabilities plus active Foundry EVM exploit replay & comparative patch verification.",
    price: 99.0,
    currency: "USD",
    recommended: false,
    coming_soon: true,
    tier: 3,
    features: [
      { name: "Solidity Static Analysis", included: true, description: "Reentrancy and access-control vulnerability detection" },
      { name: "AST Code Evidence & Context", included: true, description: "Exact line ranges, function scope, and modifier checks" },
      { name: "Audit Report Generation", included: true, description: "JSON and Markdown security audit summaries" },
      { name: "Historical Exploit Intelligence", included: true, description: "Incident root-cause and precondition correlation" },
      { name: "Remediation & Patch Guidance", included: true, description: "Actionable fixes and verified attack patterns" },
      { name: "Foundry Exploit Replay", included: true, description: "Isolated EVM replay reproducing live vulnerabilities (Beta / Coming Soon)" },
      { name: "Comparative Patch Verification", included: true, description: "Dual-test verification proving exploits blocked and invariants preserved (Beta / Coming Soon)" },
    ],
  },
];

export default function PricingPage() {
  const [plans, setPlans] = useState<PlanDetail[]>(DEFAULT_PLANS);
  const [profile, setProfile] = useState<any>(null);
  const [transactions, setTransactions] = useState<PaymentTransactionSummary[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [currency, setCurrency] = useState<string>("USD");
  const [isDemoMode, setIsDemoMode] = useState<boolean>(false);
  const [successBanner, setSuccessBanner] = useState<string | null>(null);
  const [demoExecutingPlanId, setDemoExecutingPlanId] = useState<string | null>(null);

  async function loadData() {
    try {
      setLoading(true);
      const [catalogRes, userProfileRes, configRes, txsRes] = await Promise.allSettled([
        getPlansCatalog(),
        getMyPaymentProfile(),
        getPaymentConfig(),
        getTransactions(),
      ]);

      if (catalogRes.status === "fulfilled" && catalogRes.value?.plans?.length > 0) {
        setPlans(catalogRes.value.plans.filter((p: any) => p.id !== "pay_per_verification"));
        setCurrency(catalogRes.value.currency || "USD");
      }

      if (userProfileRes.status === "fulfilled") {
        setProfile(userProfileRes.value);
      }

      if (configRes.status === "fulfilled") {
        setIsDemoMode(Boolean(configRes.value.payment_demo_mode));
      }

      if (txsRes.status === "fulfilled" && Array.isArray(txsRes.value)) {
        setTransactions(txsRes.value);
      }
    } catch (err) {
      console.error("Failed loading pricing data:", err);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadData();
  }, []);

  const handlePaymentSuccess = (captureDetails: any) => {
    setSuccessBanner(
      `Order ${captureDetails.paypal_order_id} captured successfully! Plan '${captureDetails.plan_id}' features unlocked.`
    );
    loadData();
  };

  const handleDemoCheckout = async (plan: PlanDetail) => {
    try {
      setDemoExecutingPlanId(plan.id);
      const res = await executeDemoCheckout(plan.id);
      setSuccessBanner(`Demo activation succeeded for '${plan.name}'! Account entitlements updated.`);
      await loadData();
    } catch (err: any) {
      console.error("Demo checkout failed:", err);
    } finally {
      setDemoExecutingPlanId(null);
    }
  };

  const activePlans = profile?.active_plans || [];
  const unlockedFeatures = profile?.unlocked_features || [];

  const getCurrentPlanName = () => {
    if (activePlans.includes("full_validation")) return "Full Validation";
    if (activePlans.includes("advanced_investigation")) return "Advanced Investigation";
    if (activePlans.includes("basic_scan")) return "Basic Scan";
    return "Free Plan";
  };

  return (
    <div className="max-w-7xl mx-auto px-4 py-8 space-y-8 animate-in fade-in duration-200">
      {/* 1. Header & Navigation Backlink */}
      <div className="flex flex-col md:flex-row md:items-end justify-between gap-4 border-b-2 border-er-border pb-6">
        <div className="space-y-1.5">
          <div className="flex items-center gap-2">
            <h1 className="font-display text-3xl sm:text-4xl font-black text-er-text tracking-tight">
              Plans & Pricing
            </h1>
            <span className="text-er-accent font-display font-black text-2xl">///</span>
          </div>
          <p className="text-xs sm:text-sm text-er-text-secondary font-medium">
            Manage your security capabilities and account plan.
          </p>
        </div>

        {/* Current Plan Summary Pill */}
        <div className="flex items-center gap-3 p-2.5 rounded-er-md border-2 border-er-border bg-er-surface-alt shadow-er-sm">
          <div className="text-right">
            <div className="text-[10px] font-mono uppercase text-er-text-secondary font-bold">Current Account Plan</div>
            <div className="text-xs font-bold text-er-text">{getCurrentPlanName()}</div>
          </div>
          <span className="w-2.5 h-2.5 rounded-full bg-er-accent shadow-xs" />
        </div>
      </div>

      {/* Demo Mode Alert Banner */}
      {isDemoMode && (
        <div className="p-3 bg-amber-500/10 border-2 border-amber-500/40 rounded-er-md flex items-center justify-between text-xs text-amber-300 font-mono shadow-er-sm">
          <div className="flex items-center gap-2">
            <Zap className="w-4 h-4 text-amber-400 shrink-0" />
            <span>PAYMENT_DEMO_MODE is Active: Test end-to-end plan upgrades without live PayPal credentials.</span>
          </div>
          <span className="px-2 py-0.5 rounded bg-amber-500/20 text-[10px] font-bold uppercase">Demo Active</span>
        </div>
      )}

      {/* Success Notification */}
      {successBanner && (
        <div className="p-4 bg-er-accent/15 border-2 border-er-accent text-er-text rounded-er-md flex items-center justify-between text-xs font-semibold shadow-er-sm">
          <div className="flex items-center gap-2.5">
            <ShieldCheck className="w-5 h-5 text-er-accent" />
            <span>{successBanner}</span>
          </div>
          <button
            onClick={() => setSuccessBanner(null)}
            className="text-er-text-secondary hover:text-er-text font-bold"
          >
            ×
          </button>
        </div>
      )}

      {/* 2. Side-by-Side 3-Column Plan Comparison Layout */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6 items-stretch">
        {plans.map((plan) => {
          const isPurchased = activePlans.includes(plan.id);
          const isRecommended = plan.recommended;
          const isComingSoon = plan.coming_soon;
          const isExecutingDemo = demoExecutingPlanId === plan.id;

          return (
            <div
              key={plan.id}
              className={`relative flex flex-col justify-between rounded-er-xl border-2 p-6 transition-all duration-200 ${
                isRecommended
                  ? "bg-er-surface border-er-accent shadow-er-lg ring-2 ring-er-accent/30 md:-translate-y-1.5"
                  : "bg-er-surface border-er-border shadow-er-md hover:border-er-border/80 hover:-translate-y-0.5"
              }`}
            >
              {isRecommended && (
                <div className="absolute -top-3.5 left-1/2 -translate-x-1/2 px-3 py-0.5 rounded-full bg-er-accent border-2 border-er-border text-er-text text-[11px] font-mono font-bold uppercase tracking-wider shadow-sm">
                  Recommended Tier
                </div>
              )}

              {isComingSoon && (
                <div className="absolute -top-3.5 right-4 px-2.5 py-0.5 rounded-full bg-er-surface-alt border border-er-border text-er-text-secondary text-[10px] font-mono font-bold uppercase tracking-wider">
                  Beta / Coming Soon
                </div>
              )}

              <div className="space-y-4">
                {/* Title & Description */}
                <div>
                  <h3 className="text-xl font-bold text-er-text tracking-tight">{plan.name}</h3>
                  <p className="text-xs text-er-text-secondary mt-1.5 min-h-[36px] leading-relaxed">
                    {plan.description}
                  </p>
                </div>

                {/* Price Display */}
                <div className="flex items-baseline gap-1 py-3 border-y-2 border-er-border">
                  <span className="text-4xl font-extrabold text-er-text font-display">${plan.price.toFixed(2)}</span>
                  <span className="text-xs font-mono text-er-text-secondary font-bold">/{currency}</span>
                </div>

                {/* Included Capabilities List */}
                <div className="space-y-3 pt-2">
                  <div className="text-[11px] font-mono font-bold uppercase text-er-text-secondary tracking-wider">
                    Included Capabilities
                  </div>
                  <ul className="space-y-2.5 text-xs">
                    {plan.features.map((feature, idx) => (
                      <li key={idx} className="flex items-start gap-2.5">
                        {feature.included ? (
                          <div className="w-4 h-4 rounded bg-er-accent/20 flex items-center justify-center shrink-0 mt-0.5">
                            <Check className="w-3.5 h-3.5 text-er-accent stroke-[3]" />
                          </div>
                        ) : (
                          <div className="w-4 h-4 rounded border border-er-border flex items-center justify-center text-[10px] text-er-text-secondary shrink-0 mt-0.5">
                            -
                          </div>
                        )}
                        <span
                          className={
                            feature.included
                              ? "text-er-text font-medium leading-tight"
                              : "text-er-text-secondary line-through opacity-50 leading-tight"
                          }
                        >
                          {feature.name}
                        </span>
                      </li>
                    ))}
                  </ul>
                </div>
              </div>

              {/* Action Button */}
              <div className="pt-6 mt-6 border-t-2 border-er-border">
                {isPurchased ? (
                  <div className="w-full py-2.5 text-center text-xs font-bold font-mono text-er-accent bg-er-accent/10 border-2 border-er-accent rounded-er-md">
                    CURRENT PLAN
                  </div>
                ) : isComingSoon ? (
                  <button
                    disabled
                    className="w-full py-2.5 text-center text-xs font-bold font-mono text-er-text-secondary bg-er-surface-alt border-2 border-er-border rounded-er-md cursor-not-allowed opacity-75"
                  >
                    Foundry Replay in Beta
                  </button>
                ) : isDemoMode ? (
                  <button
                    onClick={() => handleDemoCheckout(plan)}
                    disabled={isExecutingDemo}
                    className="w-full py-2.5 px-3 rounded-er-md bg-amber-500 hover:bg-amber-400 text-black font-bold font-mono text-xs flex items-center justify-center gap-2 shadow-er-sm transition-all"
                  >
                    {isExecutingDemo ? (
                      <>
                        <Loader2 className="w-4 h-4 animate-spin" />
                        <span>Simulating Checkout...</span>
                      </>
                    ) : (
                      <>
                        <Zap className="w-4 h-4" />
                        <span>Demo Upgrade (${plan.price.toFixed(2)})</span>
                      </>
                    )}
                  </button>
                ) : (
                  <PayPalCheckoutButton
                    planId={plan.id}
                    planName={plan.name}
                    amount={plan.price}
                    currency={currency}
                    onSuccess={handlePaymentSuccess}
                  />
                )}
              </div>
            </div>
          );
        })}
      </div>

      {/* 3. Payment Transactions History Section */}
      <div className="p-6 rounded-er-xl border-2 border-er-border bg-er-surface shadow-er-md space-y-4">
        <div className="flex items-center justify-between border-b-2 border-er-border pb-3">
          <div className="flex items-center gap-2">
            <CreditCard className="w-4 h-4 text-er-accent" />
            <h3 className="font-bold text-sm text-er-text">Payment Transactions History</h3>
          </div>
          <span className="text-xs font-mono text-er-text-secondary">Orders v2 Ledger</span>
        </div>

        {transactions.length > 0 ? (
          <div className="border-2 border-er-border rounded-er-md overflow-hidden text-xs">
            <table className="w-full text-left">
              <thead className="bg-er-surface-alt border-b-2 border-er-border text-[11px] font-mono uppercase text-er-text-secondary">
                <tr>
                  <th className="p-3">PayPal Order ID</th>
                  <th className="p-3">Plan Identifier</th>
                  <th className="p-3">Amount</th>
                  <th className="p-3">Status</th>
                  <th className="p-3">Timestamp</th>
                </tr>
              </thead>
              <tbody className="divide-y border-er-border font-mono">
                {transactions.map((tx) => (
                  <tr key={tx.id} className="hover:bg-er-surface-alt/50 transition-colors">
                    <td className="p-3 text-er-text font-bold">{tx.paypal_order_id}</td>
                    <td className="p-3 text-er-text-secondary">{tx.plan_id || "pay_per_verification"}</td>
                    <td className="p-3 text-er-text font-bold">${tx.amount} {tx.currency}</td>
                    <td className="p-3">
                      <span
                        className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                          tx.status === "COMPLETED"
                            ? "bg-er-accent/15 text-er-accent border border-er-accent/40"
                            : "bg-er-danger/15 text-er-danger border border-er-danger/40"
                        }`}
                      >
                        {tx.status}
                      </span>
                    </td>
                    <td className="p-3 text-er-text-secondary text-[11px]">
                      {new Date(tx.created_at).toLocaleString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="p-6 border-2 border-dashed border-er-border rounded-er-md text-center space-y-2">
            <div className="text-xs font-mono text-er-text-secondary">
              No recorded payment transactions found for this account.
            </div>
            <p className="text-[11px] text-er-text-secondary max-w-sm mx-auto">
              Choose an automated scan or historical investigation tier above to initialize checkout.
            </p>
          </div>
        )}
      </div>
    </div>
  );
}

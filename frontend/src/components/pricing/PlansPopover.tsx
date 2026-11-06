"use client";

import React, { useState, useRef, useEffect } from "react";
import Link from "next/link";
import {
  Sparkles,
  Check,
  Zap,
  ArrowRight,
  ShieldCheck,
  Loader2,
  ChevronRight,
  CreditCard,
  X
} from "lucide-react";
import { getPlansCatalog, getMyPaymentProfile, getPaymentConfig, executeDemoCheckout } from "@/lib/api";
import { PayPalCheckoutButton } from "@/components/payments/PayPalCheckoutButton";
import type { PlanDetail } from "@/types";

export function PlansPopover() {
  const [isOpen, setIsOpen] = useState(false);
  const [plans, setPlans] = useState<PlanDetail[]>([]);
  const [activePlans, setActivePlans] = useState<string[]>([]);
  const [selectedPlan, setSelectedPlan] = useState<PlanDetail | null>(null);
  const [currency, setCurrency] = useState("USD");
  const [isDemoMode, setIsDemoMode] = useState(false);
  const [loading, setLoading] = useState(false);
  const [demoExecuting, setDemoExecuting] = useState(false);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);

  const popoverRef = useRef<HTMLDivElement>(null);

  // Close on outside click
  useEffect(() => {
    function handleClickOutside(e: MouseEvent) {
      if (popoverRef.current && !popoverRef.current.contains(e.target as Node)) {
        setIsOpen(false);
      }
    }
    if (isOpen) {
      document.addEventListener("mousedown", handleClickOutside);
    }
    return () => {
      document.removeEventListener("mousedown", handleClickOutside);
    };
  }, [isOpen]);

  // Close on Escape
  useEffect(() => {
    function handleKeyDown(e: KeyboardEvent) {
      if (e.key === "Escape") {
        setIsOpen(false);
      }
    }
    if (isOpen) {
      document.addEventListener("keydown", handleKeyDown);
    }
    return () => {
      document.removeEventListener("keydown", handleKeyDown);
    };
  }, [isOpen]);

  // Load data when opening
  useEffect(() => {
    if (!isOpen) {
      setSelectedPlan(null);
      setSuccessMessage(null);
      return;
    }

    async function loadData() {
      try {
        setLoading(true);
        const [plansRes, profileRes, configRes] = await Promise.allSettled([
          getPlansCatalog(),
          getMyPaymentProfile(),
          getPaymentConfig(),
        ]);

        if (plansRes.status === "fulfilled" && plansRes.value?.plans) {
          setPlans(plansRes.value.plans.filter((p: any) => p.id !== "pay_per_verification"));
          setCurrency(plansRes.value.currency || "USD");
        }
        if (profileRes.status === "fulfilled" && profileRes.value?.active_plans) {
          setActivePlans(profileRes.value.active_plans);
        }
        if (configRes.status === "fulfilled") {
          setIsDemoMode(Boolean(configRes.value.payment_demo_mode));
        }
      } catch (err) {
        console.warn("Failed loading plans popover data:", err);
      } finally {
        setLoading(false);
      }
    }

    loadData();
  }, [isOpen]);

  const handleDemoCheckout = async (plan: PlanDetail) => {
    try {
      setDemoExecuting(true);
      const res = await executeDemoCheckout(plan.id);
      setActivePlans((prev) => [...prev, plan.id]);
      setSuccessMessage(`Activated ${plan.name} in Demo Mode!`);
      setTimeout(() => {
        setIsOpen(false);
      }, 1500);
    } catch (err: any) {
      console.error("Demo checkout failed:", err);
    } finally {
      setDemoExecuting(false);
    }
  };

  const handlePayPalSuccess = (details: any) => {
    setSuccessMessage(`Captured Order ${details.paypal_order_id}!`);
    setTimeout(() => {
      setIsOpen(false);
    }, 1500);
  };

  return (
    <div className="relative inline-block" ref={popoverRef}>
      {/* Trigger Button */}
      <button
        onClick={() => setIsOpen(!isOpen)}
        aria-expanded={isOpen}
        aria-haspopup="dialog"
        title="View security plans and monetization"
        className={`flex items-center gap-1.5 px-3 py-1.5 rounded-er-md border-2 text-xs font-bold transition-all shadow-er-sm ${
          isOpen
            ? "bg-er-accent text-er-text border-er-border shadow-er-md"
            : "bg-er-surface-alt border-er-border text-er-text hover:border-er-accent hover:text-er-accent"
        }`}
      >
        <Sparkles className="w-3.5 h-3.5 text-er-accent" />
        <span>Plans</span>
      </button>

      {/* Compact Popover Card */}
      {isOpen && (
        <div className="absolute right-0 mt-2 w-80 sm:w-96 rounded-er-xl border-2 border-er-border bg-er-surface shadow-er-xl z-50 p-4 animate-in fade-in zoom-in-95 duration-150 space-y-4">
          {/* Header */}
          <div className="flex items-center justify-between border-b-2 border-er-border pb-2.5">
            <div>
              <div className="flex items-center gap-1.5">
                <h3 className="text-sm font-black text-er-text tracking-tight">Choose Your Plan</h3>
                {isDemoMode && (
                  <span className="px-1.5 py-0.2 rounded bg-amber-500/20 text-amber-400 font-mono text-[9px] font-bold uppercase">
                    Demo
                  </span>
                )}
              </div>
              <p className="text-[11px] text-er-text-secondary">Instant capability upgrade</p>
            </div>
            <button
              onClick={() => setIsOpen(false)}
              className="p-1 rounded text-er-text-secondary hover:text-er-text"
            >
              <X className="w-4 h-4" />
            </button>
          </div>

          {/* Success Banner */}
          {successMessage && (
            <div className="p-2.5 bg-er-accent/15 border border-er-accent rounded-er-md text-xs font-bold text-er-accent flex items-center gap-2">
              <ShieldCheck className="w-4 h-4 shrink-0" />
              <span>{successMessage}</span>
            </div>
          )}

          {/* Content View A: Plan Options List */}
          {!selectedPlan && !successMessage && (
            <div className="space-y-2 max-h-72 overflow-y-auto pr-0.5">
              {loading ? (
                <div className="space-y-2 py-2">
                  {[1, 2, 3].map((i) => (
                    <div key={i} className="h-16 rounded-er-md bg-er-surface-alt border border-er-border animate-pulse" />
                  ))}
                </div>
              ) : (
                plans.map((plan) => {
                  const isCurrent = activePlans.includes(plan.id);
                  const isComingSoon = plan.coming_soon;
                  const isRecommended = plan.recommended;

                  return (
                    <div
                      key={plan.id}
                      className={`p-3 rounded-er-md border-2 transition-all flex items-center justify-between gap-2.5 ${
                        isCurrent
                          ? "bg-er-accent/10 border-er-accent/60"
                          : isRecommended
                          ? "bg-er-surface-alt border-er-accent/50 shadow-sm"
                          : "bg-er-surface-alt/70 border-er-border hover:border-er-border/80"
                      }`}
                    >
                      <div className="space-y-0.5 min-w-0">
                        <div className="flex items-center gap-1.5">
                          <span className="text-xs font-bold text-er-text truncate">{plan.name}</span>
                          {isRecommended && (
                            <span className="px-1.5 py-0.2 rounded bg-er-accent text-er-text text-[9px] font-mono font-bold uppercase">
                              Best
                            </span>
                          )}
                          {isComingSoon && (
                            <span className="px-1.5 py-0.2 rounded bg-er-surface border border-er-border text-er-text-secondary text-[9px] font-mono font-bold uppercase">
                              Beta
                            </span>
                          )}
                        </div>
                        <div className="text-[11px] text-er-text-secondary truncate">
                          {plan.id === "basic_scan"
                            ? "Static AST Analysis & Reports"
                            : plan.id === "advanced_investigation"
                            ? "Historical Intelligence & Correlation"
                            : "Foundry Replay & Patch Verification"}
                        </div>
                      </div>

                      <div className="text-right shrink-0">
                        <div className="text-xs font-black text-er-text mb-1">
                          ${plan.price.toFixed(0)} <span className="text-[10px] font-normal text-er-text-secondary">{currency}</span>
                        </div>
                        {isCurrent ? (
                          <span className="text-[10px] font-mono font-bold text-er-accent px-2 py-0.5 rounded bg-er-accent/20">
                            Active
                          </span>
                        ) : isComingSoon ? (
                          <span className="text-[10px] font-mono text-er-text-secondary">Soon</span>
                        ) : (
                          <button
                            onClick={() => setSelectedPlan(plan)}
                            className="px-2.5 py-1 text-[11px] font-bold font-mono bg-er-accent text-er-text rounded border border-er-border shadow-xs hover:bg-er-accent-hover transition-colors"
                          >
                            Select
                          </button>
                        )}
                      </div>
                    </div>
                  );
                })
              )}
            </div>
          )}

          {/* Content View B: Compact Checkout Inside Popover */}
          {selectedPlan && !successMessage && (
            <div className="space-y-3 animate-in fade-in duration-150">
              <div className="p-3 bg-er-surface-alt rounded-er-md border border-er-border space-y-2 text-xs">
                <div className="flex items-center justify-between font-bold text-er-text">
                  <span>{selectedPlan.name}</span>
                  <span className="font-mono text-sm">${selectedPlan.price.toFixed(2)} {currency}</span>
                </div>
                <div className="text-[11px] text-er-text-secondary">
                  One-time upgrade unlocking verified entitlements.
                </div>
              </div>

              {/* Checkout Actions */}
              {isDemoMode ? (
                <div className="space-y-2">
                  <button
                    onClick={() => handleDemoCheckout(selectedPlan)}
                    disabled={demoExecuting}
                    className="w-full py-2 px-3 rounded-er-md bg-amber-500 hover:bg-amber-400 text-black font-bold font-mono text-xs flex items-center justify-center gap-2 transition-all shadow-er-sm"
                  >
                    {demoExecuting ? (
                      <>
                        <Loader2 className="w-3.5 h-3.5 animate-spin" />
                        <span>Activating Demo...</span>
                      </>
                    ) : (
                      <>
                        <Zap className="w-3.5 h-3.5" />
                        <span>Confirm Demo Upgrade</span>
                      </>
                    )}
                  </button>
                </div>
              ) : (
                <div className="space-y-2">
                  <PayPalCheckoutButton
                    planId={selectedPlan.id}
                    planName={selectedPlan.name}
                    amount={selectedPlan.price}
                    currency={currency}
                    onSuccess={handlePayPalSuccess}
                  />
                </div>
              )}

              <button
                onClick={() => setSelectedPlan(null)}
                className="w-full text-center text-[11px] font-mono text-er-text-secondary hover:text-er-text underline"
              >
                Back to all plans
              </button>
            </div>
          )}

          {/* Popover Footer Link to Full Page */}
          <div className="pt-2.5 border-t border-er-border/80 flex items-center justify-between text-[11px] font-mono">
            <Link
              href="/pricing"
              onClick={() => setIsOpen(false)}
              className="text-er-accent hover:underline flex items-center gap-1 font-bold"
            >
              <span>Full Comparison Page</span>
              <ChevronRight className="w-3 h-3" />
            </Link>
            <span className="text-er-text-secondary">Zero-Trust Server Verified</span>
          </div>
        </div>
      )}
    </div>
  );
}


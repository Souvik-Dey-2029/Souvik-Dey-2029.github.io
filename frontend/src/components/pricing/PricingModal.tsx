"use client";

import React, { useState, useEffect } from "react";
import {
  X,
  Check,
  ShieldCheck,
  Zap,
  ArrowRight,
  ArrowLeft,
  Sparkles,
  Loader2,
  AlertCircle
} from "lucide-react";
import { PayPalCheckoutButton } from "@/components/payments/PayPalCheckoutButton";
import { executeDemoCheckout, getPlansCatalog } from "@/lib/api";
import type { PlanDetail } from "@/types";

// Static fallback plans to guarantee cards render immediately even if backend is delayed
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

interface PricingModalProps {
  isOpen: boolean;
  onClose: () => void;
  plans?: PlanDetail[];
  activePlans?: string[];
  currency?: string;
  isDemoMode?: boolean;
  onPaymentSuccess?: (details: any) => void;
}

export function PricingModal({
  isOpen,
  onClose,
  plans: initialPlans,
  activePlans = [],
  currency = "USD",
  isDemoMode = false,
  onPaymentSuccess,
}: PricingModalProps) {
  const [plans, setPlans] = useState<PlanDetail[]>(
    initialPlans && initialPlans.length > 0 ? initialPlans : DEFAULT_PLANS
  );
  const [selectedPlan, setSelectedPlan] = useState<PlanDetail | null>(null);
  const [demoStep, setDemoStep] = useState<
    "idle" | "init" | "verifying" | "processing" | "updating" | "success" | "error"
  >("idle");
  const [demoStatusMessage, setDemoStatusMessage] = useState<string>("");
  const [demoResult, setDemoResult] = useState<any>(null);

  // Sync plans when prop updates or fetch if empty
  useEffect(() => {
    if (initialPlans && initialPlans.length > 0) {
      setPlans(initialPlans.filter((p) => p.id !== "pay_per_verification"));
    } else {
      getPlansCatalog()
        .then((res) => {
          if (res?.plans && res.plans.length > 0) {
            setPlans(res.plans.filter((p: any) => p.id !== "pay_per_verification"));
          }
        })
        .catch(() => {
          setPlans(DEFAULT_PLANS);
        });
    }
  }, [initialPlans]);

  // Close on Escape key
  useEffect(() => {
    function handleKeyDown(e: KeyboardEvent) {
      if (e.key === "Escape" && isOpen && demoStep !== "processing" && demoStep !== "updating") {
        onClose();
      }
    }
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [isOpen, demoStep, onClose]);

  // Lock background scroll when modal open
  useEffect(() => {
    if (isOpen) {
      document.body.style.overflow = "hidden";
    } else {
      document.body.style.overflow = "unset";
      setSelectedPlan(null);
      setDemoStep("idle");
    }
    return () => {
      document.body.style.overflow = "unset";
    };
  }, [isOpen]);

  if (!isOpen) return null;

  // Handle Demo Checkout sequence with animated stages
  const handleStartDemoCheckout = async (plan: PlanDetail) => {
    try {
      setDemoStep("init");
      setDemoStatusMessage("Initializing sandbox demonstration environment...");
      await new Promise((r) => setTimeout(r, 500));

      setDemoStep("verifying");
      setDemoStatusMessage(`Validating plan specification for '${plan.name}'...`);
      await new Promise((r) => setTimeout(r, 600));

      setDemoStep("processing");
      setDemoStatusMessage("Processing simulated demonstration payment transaction...");
      await new Promise((r) => setTimeout(r, 700));

      setDemoStep("updating");
      setDemoStatusMessage("Unlocking and updating user security capabilities...");
      const result = await executeDemoCheckout(plan.id);
      await new Promise((r) => setTimeout(r, 500));

      setDemoResult(result);
      setDemoStep("success");
      setDemoStatusMessage("Demonstration transaction confirmed! Features activated.");
      if (onPaymentSuccess) {
        onPaymentSuccess(result);
      }
    } catch (err: any) {
      setDemoStep("error");
      setDemoStatusMessage(err.message || "Demonstration checkout failed.");
    }
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="pricing-modal-title"
      className="fixed inset-0 z-50 flex items-center justify-center p-3 sm:p-4 md:p-6 overflow-y-auto animate-in fade-in duration-200"
    >
      {/* Backdrop */}
      <div
        onClick={() => {
          if (demoStep !== "processing" && demoStep !== "updating") {
            onClose();
          }
        }}
        className="fixed inset-0 bg-er-bg/85 backdrop-blur-md transition-opacity"
      />

      {/* Modal Card */}
      <div className="relative w-full max-w-5xl bg-er-surface border-2 border-er-border rounded-er-xl shadow-er-xl z-10 overflow-hidden flex flex-col max-h-[92vh]">
        {/* Header */}
        <div className="p-5 sm:p-6 border-b-2 border-er-border bg-er-surface-alt flex items-center justify-between shrink-0">
          <div className="space-y-1">
            <div className="flex items-center gap-2">
              <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-er-accent/15 border border-er-accent text-er-accent font-mono text-[10px] font-bold uppercase tracking-wider">
                <Sparkles className="w-3 h-3" />
                Security Entitlements
              </span>
              {isDemoMode && (
                <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-amber-500/15 border border-amber-500 text-amber-400 font-mono text-[10px] font-bold uppercase tracking-wider">
                  Demonstration Mode
                </span>
              )}
            </div>
            <h2 id="pricing-modal-title" className="text-xl sm:text-2xl font-black text-er-text tracking-tight">
              {selectedPlan ? `Checkout: ${selectedPlan.name}` : "Choose Your Security Tier"}
            </h2>
            <p className="text-xs text-er-text-secondary">
              {selectedPlan
                ? "Review your plan features and complete checkout authorization."
                : "Select an automated inspection or active verification package to upgrade your capabilities."}
            </p>
          </div>

          <button
            onClick={onClose}
            aria-label="Close modal"
            className="p-2 rounded-er-md border-2 border-er-border bg-er-surface hover:bg-er-danger-surface hover:text-er-danger transition-colors text-er-text-secondary shadow-er-sm"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Body Content */}
        <div className="p-5 sm:p-6 overflow-y-auto space-y-6">
          {/* View A: Side-by-side Plan Cards Grid */}
          {!selectedPlan && (
            <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
              {plans.map((plan) => {
                const isCurrent = activePlans.includes(plan.id);
                const isRecommended = plan.recommended;
                const isComingSoon = plan.coming_soon;

                return (
                  <div
                    key={plan.id}
                    className={`relative flex flex-col justify-between rounded-er-lg border-2 p-5 transition-all ${
                      isRecommended
                        ? "bg-er-surface border-er-accent shadow-er-md ring-1 ring-er-accent/30"
                        : "bg-er-surface border-er-border shadow-er-sm hover:border-er-border/80"
                    }`}
                  >
                    {isRecommended && (
                      <div className="absolute -top-3 left-1/2 -translate-x-1/2 px-2.5 py-0.5 rounded-full bg-er-accent border border-er-border text-er-text text-[10px] font-mono font-bold uppercase tracking-wider shadow-sm">
                        Recommended
                      </div>
                    )}

                    {isComingSoon && (
                      <div className="absolute -top-3 right-3 px-2 py-0.5 rounded-full bg-er-surface-alt border border-er-border text-er-text-secondary text-[9px] font-mono font-bold uppercase">
                        Beta / Coming Soon
                      </div>
                    )}

                    <div className="space-y-3.5">
                      <div>
                        <h3 className="text-base font-bold text-er-text">{plan.name}</h3>
                        <p className="text-[11px] text-er-text-secondary mt-1 min-h-[30px]">
                          {plan.description}
                        </p>
                      </div>

                      <div className="flex items-baseline gap-1 py-1.5 border-y border-er-border/60">
                        <span className="text-2xl font-extrabold text-er-text">${plan.price.toFixed(2)}</span>
                        <span className="text-[11px] font-mono text-er-text-secondary">/{currency}</span>
                      </div>

                      <ul className="space-y-1.5 text-xs pt-1">
                        {plan.features.map((f, i) => (
                          <li key={i} className="flex items-start gap-2">
                            {f.included ? (
                              <Check className="w-3.5 h-3.5 text-er-accent shrink-0 mt-0.5" />
                            ) : (
                              <span className="w-3.5 h-3.5 rounded-full border border-er-border text-[9px] flex items-center justify-center text-er-text-secondary shrink-0 mt-0.5">
                                -
                              </span>
                            )}
                            <span
                              className={
                                f.included
                                  ? "text-er-text text-[11px]"
                                  : "text-er-text-secondary text-[11px] line-through opacity-50"
                              }
                            >
                              {f.name}
                            </span>
                          </li>
                        ))}
                      </ul>
                    </div>

                    <div className="pt-5 mt-5 border-t border-er-border">
                      {isCurrent ? (
                        <div className="w-full py-2 text-center text-xs font-bold font-mono text-er-accent bg-er-accent/10 border border-er-accent rounded-er-md">
                          CURRENT PLAN
                        </div>
                      ) : isComingSoon ? (
                        <button
                          disabled
                          className="w-full py-2 text-center text-xs font-bold font-mono text-er-text-secondary bg-er-surface-alt border border-er-border rounded-er-md cursor-not-allowed opacity-75"
                        >
                          Foundry Replay Beta
                        </button>
                      ) : (
                        <button
                          onClick={() => setSelectedPlan(plan)}
                          className={`w-full py-2 px-3 text-xs font-bold font-mono rounded-er-md border-2 border-er-border shadow-er-sm hover:shadow-er-md transition-all flex items-center justify-center gap-1.5 ${
                            isRecommended
                              ? "bg-er-accent text-er-text hover:bg-er-accent-hover"
                              : "bg-er-surface-alt text-er-text hover:bg-er-surface"
                          }`}
                        >
                          <span>Select {plan.name}</span>
                          <ArrowRight className="w-3.5 h-3.5" />
                        </button>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          )}

          {/* View B: Checkout Confirmation & Processing */}
          {selectedPlan && (
            <div className="max-w-xl mx-auto space-y-6 py-2">
              <button
                onClick={() => {
                  setSelectedPlan(null);
                  setDemoStep("idle");
                }}
                className="flex items-center gap-1.5 text-xs font-mono font-bold text-er-text-secondary hover:text-er-text transition-colors"
              >
                <ArrowLeft className="w-3.5 h-3.5" />
                <span>Return to Plan Selection</span>
              </button>

              {/* Order Summary Card */}
              <div className="p-5 rounded-er-lg border-2 border-er-border bg-er-surface-alt space-y-4">
                <div className="flex items-start justify-between border-b border-er-border pb-3">
                  <div>
                    <h3 className="text-base font-bold text-er-text">{selectedPlan.name}</h3>
                    <p className="text-xs text-er-text-secondary">{selectedPlan.description}</p>
                  </div>
                  <div className="text-right">
                    <span className="text-xl font-black text-er-text">${selectedPlan.price.toFixed(2)}</span>
                    <span className="text-xs font-mono text-er-text-secondary block">{currency}</span>
                  </div>
                </div>

                <div className="space-y-1.5">
                  <div className="text-[11px] font-mono font-bold uppercase text-er-text-secondary">
                    Included Capabilities
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    {selectedPlan.features
                      .filter((f) => f.included)
                      .map((f, i) => (
                        <span
                          key={i}
                          className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-er-surface border border-er-border text-[10px] font-mono text-er-text"
                        >
                          <Check className="w-3 h-3 text-er-accent" />
                          {f.name}
                        </span>
                      ))}
                  </div>
                </div>
              </div>

              {/* Payment Section: Mode Dependent */}
              {isDemoMode ? (
                /* Demo Checkout Flow */
                <div className="p-5 rounded-er-lg border-2 border-amber-500/40 bg-amber-500/5 space-y-4">
                  <div className="flex items-center gap-2 text-xs font-bold text-amber-400">
                    <Sparkles className="w-4 h-4" />
                    <span>Payment Demonstration Mode Active</span>
                  </div>
                  <p className="text-xs text-er-text-secondary">
                    This simulates an end-to-end checkout sequence and activates the entitlements for demonstration without contacting live payment processors.
                  </p>

                  {demoStep === "idle" && (
                    <button
                      onClick={() => handleStartDemoCheckout(selectedPlan)}
                      className="w-full py-2.5 px-4 rounded-er-md bg-amber-500 hover:bg-amber-400 text-black font-bold font-mono text-xs flex items-center justify-center gap-2 shadow-er-sm transition-all"
                    >
                      <Zap className="w-4 h-4" />
                      <span>Execute Demo Checkout (${selectedPlan.price.toFixed(2)})</span>
                    </button>
                  )}

                  {demoStep !== "idle" && demoStep !== "success" && demoStep !== "error" && (
                    <div className="p-4 rounded-er-md border border-er-border bg-er-surface space-y-3">
                      <div className="flex items-center gap-3">
                        <Loader2 className="w-5 h-5 animate-spin text-amber-400 shrink-0" />
                        <span className="text-xs font-mono font-bold text-er-text">{demoStatusMessage}</span>
                      </div>
                      <div className="w-full bg-er-surface-alt h-1.5 rounded-full overflow-hidden">
                        <div
                          className="bg-amber-400 h-full transition-all duration-300"
                          style={{
                            width:
                              demoStep === "init"
                                ? "25%"
                                : demoStep === "verifying"
                                ? "50%"
                                : demoStep === "processing"
                                ? "75%"
                                : "90%",
                          }}
                        />
                      </div>
                    </div>
                  )}

                  {demoStep === "success" && (
                    <div className="p-4 rounded-er-md border-2 border-er-accent bg-er-accent/15 space-y-3">
                      <div className="flex items-center gap-2 text-xs font-bold text-er-accent">
                        <ShieldCheck className="w-5 h-5" />
                        <span>Demonstration Payment Complete!</span>
                      </div>
                      <p className="text-xs text-er-text font-mono">
                        {demoResult?.message || "Entitlements provisioned."}
                      </p>
                      <button
                        onClick={onClose}
                        className="w-full py-2 bg-er-accent text-er-text font-bold text-xs rounded-er-md shadow-er-sm"
                      >
                        Close & View Unlocked Capabilities
                      </button>
                    </div>
                  )}

                  {demoStep === "error" && (
                    <div className="p-3 bg-er-danger/10 border border-er-danger rounded-er-md text-xs text-er-danger flex items-center gap-2">
                      <AlertCircle className="w-4 h-4 shrink-0" />
                      <span>{demoStatusMessage}</span>
                    </div>
                  )}
                </div>
              ) : (
                /* Genuine PayPal Checkout Button */
                <div className="space-y-3">
                  <div className="text-[11px] font-mono font-bold uppercase text-er-text-secondary">
                    Complete Authorization with PayPal
                  </div>
                  <PayPalCheckoutButton
                    planId={selectedPlan.id}
                    planName={selectedPlan.name}
                    amount={selectedPlan.price}
                    currency={currency}
                    onSuccess={(details) => {
                      if (onPaymentSuccess) onPaymentSuccess(details);
                      onClose();
                    }}
                  />
                </div>
              )}
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="p-4 border-t-2 border-er-border bg-er-surface-alt flex flex-col sm:flex-row items-center justify-between gap-3 text-[11px] text-er-text-secondary font-mono shrink-0">
          <div className="flex items-center gap-2">
            <ShieldCheck className="w-3.5 h-3.5 text-er-accent" />
            <span>Zero-Trust Server Verification • Strictly Enforced Entitlements</span>
          </div>
          <div>ExploitReplay Security Suite</div>
        </div>
      </div>
    </div>
  );
}

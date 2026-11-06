"use client";

import React, { useState, useEffect } from "react";
import Link from "next/link";
import { AppShell } from "@/components/layout/AppShell";
import { Settings as SettingsIcon, Save, Key, Bell, Shield, CreditCard, ExternalLink, CheckCircle2 } from "lucide-react";
import { getMyPaymentProfile } from "@/lib/api";

export default function SettingsPage() {
  const [apiKey, setApiKey] = useState("er_live_99a812b70fec4419");
  const [saved, setSaved] = useState(false);
  const [paymentProfile, setPaymentProfile] = useState<any>(null);
  const [loadingPayments, setLoadingPayments] = useState(true);

  useEffect(() => {
    async function fetchPaymentData() {
      try {
        const data = await getMyPaymentProfile();
        setPaymentProfile(data);
      } catch (err) {
        console.error("Failed fetching payment profile:", err);
      } finally {
        setLoadingPayments(false);
      }
    }
    fetchPaymentData();
  }, []);

  const handleSave = (e: React.FormEvent) => {
    e.preventDefault();
    setSaved(true);
    setTimeout(() => setSaved(false), 2000);
  };

  return (
    <AppShell>
      <div className="max-w-3xl mx-auto space-y-6 animate-fade-in-up">
        <div className="pb-4 border-b-2 border-er-border space-y-1">
          <div className="flex items-center gap-2">
            <h1 className="font-display text-2xl font-black text-er-text tracking-tight">
              Platform Settings
            </h1>
            <span className="text-er-danger font-display font-black text-xl">///</span>
          </div>
          <p className="text-xs text-er-text-secondary font-medium">
            Configure local Foundry paths, RPC nodes, API credentials, and payment plans.
          </p>
        </div>

        {/* Subscription & Entitlements Section */}
        <div className="neo-card p-6 space-y-5">
          <div className="flex items-center justify-between border-b-2 border-er-border pb-3">
            <h2 className="font-display font-bold text-base text-er-text flex items-center gap-2">
              <CreditCard className="w-4 h-4 text-er-accent" />
              <span>Subscription & Entitlements</span>
            </h2>
            <Link
              href="/pricing"
              className="text-xs font-mono font-bold text-er-accent hover:underline flex items-center gap-1"
            >
              <span>Manage Plans</span>
              <ExternalLink className="w-3 h-3" />
            </Link>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div className="p-3.5 rounded-er-md border border-er-border bg-er-surface space-y-1.5">
              <div className="text-[11px] font-mono uppercase text-er-text-secondary font-bold">
                Active Plans
              </div>
              <div className="text-xs font-bold text-er-text flex items-center gap-2">
                {paymentProfile?.active_plans?.length > 0 ? (
                  paymentProfile.active_plans.map((p: string) => (
                    <span key={p} className="px-2 py-0.5 rounded bg-er-accent/15 border border-er-accent text-er-text">
                      {p.replace("_", " ").toUpperCase()}
                    </span>
                  ))
                ) : (
                  <span className="text-er-text-secondary">Community Tier (Demo Mode Active)</span>
                )}
              </div>
            </div>

            <div className="p-3.5 rounded-er-md border border-er-border bg-er-surface space-y-1.5">
              <div className="text-[11px] font-mono uppercase text-er-text-secondary font-bold">
                Unlocked Capabilities
              </div>
              <div className="text-xs font-mono text-er-text-secondary flex flex-wrap gap-1">
                {paymentProfile?.unlocked_features?.length > 0 ? (
                  paymentProfile.unlocked_features.map((f: string) => (
                    <span key={f} className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded bg-er-surface-alt border border-er-border text-[10px] text-er-text">
                      <CheckCircle2 className="w-3 h-3 text-er-accent" />
                      {f}
                    </span>
                  ))
                ) : (
                  <span>Standard analysis enabled</span>
                )}
              </div>
            </div>
          </div>

          {/* Payment Transactions Table */}
          <div className="space-y-2 pt-2">
            <div className="text-[11px] font-mono font-bold uppercase text-er-text-secondary tracking-wider">
              Recent Transactions
            </div>
            {paymentProfile?.recent_transactions?.length > 0 ? (
              <div className="border border-er-border rounded-er-md overflow-hidden text-xs">
                <table className="w-full text-left">
                  <thead className="bg-er-surface-alt border-b border-er-border text-[11px] font-mono uppercase text-er-text-secondary">
                    <tr>
                      <th className="p-2.5">Order ID</th>
                      <th className="p-2.5">Plan</th>
                      <th className="p-2.5">Amount</th>
                      <th className="p-2.5">Status</th>
                      <th className="p-2.5">Date</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-er-border font-mono">
                    {paymentProfile.recent_transactions.map((tx: any) => (
                      <tr key={tx.id} className="hover:bg-er-surface">
                        <td className="p-2.5 text-er-text font-bold truncate max-w-[140px]">{tx.paypal_order_id}</td>
                        <td className="p-2.5 text-er-text-secondary">{tx.plan_id || "N/A"}</td>
                        <td className="p-2.5 text-er-text">${tx.amount} {tx.currency}</td>
                        <td className="p-2.5">
                          <span className={`px-1.5 py-0.5 rounded text-[10px] font-bold ${
                            tx.status === "COMPLETED" ? "bg-er-accent/15 text-er-accent" : "bg-er-danger/15 text-er-danger"
                          }`}>
                            {tx.status}
                          </span>
                        </td>
                        <td className="p-2.5 text-er-text-secondary text-[11px]">
                          {new Date(tx.created_at).toLocaleDateString()}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <div className="p-4 border border-dashed border-er-border/80 rounded-er-md text-center text-xs text-er-text-secondary">
                No recorded payment transactions. Choose a tier from <Link href="/pricing" className="text-er-accent underline">Plans & Pricing</Link>.
              </div>
            )}
          </div>
        </div>

        <form onSubmit={handleSave} className="neo-card p-6 space-y-6">
          <div className="space-y-4">
            <h2 className="font-display font-bold text-base text-er-text border-b-2 border-er-border pb-2 flex items-center gap-2">
              <Key className="w-4 h-4" />
              <span>API Credentials</span>
            </h2>

            <div className="space-y-1">
              <label className="text-xs font-mono font-bold uppercase text-er-text">
                Platform API Token
              </label>
              <input
                type="text"
                value={apiKey}
                onChange={(e) => setApiKey(e.target.value)}
                className="w-full px-3 py-2 border-2 border-er-border rounded-er-md bg-er-surface text-xs font-mono focus-ring shadow-er-sm"
              />
            </div>
          </div>

          <div className="space-y-4">
            <h2 className="font-display font-bold text-base text-er-text border-b-2 border-er-border pb-2 flex items-center gap-2">
              <Shield className="w-4 h-4" />
              <span>Security Engine Options</span>
            </h2>

            <div className="flex items-center justify-between text-xs font-mono font-bold">
              <span>Enable Automatic Historical Corpus Correlation</span>
              <input type="checkbox" defaultChecked className="w-4 h-4 accent-er-accent" />
            </div>

            <div className="flex items-center justify-between text-xs font-mono font-bold">
              <span>Foundry Sandbox Isolation Enforcement</span>
              <input type="checkbox" defaultChecked className="w-4 h-4 accent-er-accent" />
            </div>
          </div>

          <button
            type="submit"
            className="neo-btn bg-er-accent text-er-text font-bold text-xs px-5 py-2.5 flex items-center gap-2 shadow-er-md"
          >
            <Save className="w-4 h-4" />
            <span>{saved ? "Saved Settings!" : "Save Changes"}</span>
          </button>
        </form>
      </div>
    </AppShell>
  );
}


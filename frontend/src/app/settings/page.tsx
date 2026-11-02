"use client";

import React, { useState } from "react";
import { AppShell } from "@/components/layout/AppShell";
import { Settings as SettingsIcon, Save, Key, Bell, Shield } from "lucide-react";

export default function SettingsPage() {
  const [apiKey, setApiKey] = useState("er_live_99a812b70fec4419");
  const [saved, setSaved] = useState(false);

  const handleSave = (e: React.FormEvent) => {
    e.preventDefault();
    setSaved(true);
    setTimeout(() => setSaved(false), 2000);
  };

  return (
    <AppShell>
      <div className="max-w-2xl mx-auto space-y-6 animate-fade-in-up">
        <div className="pb-4 border-b-2 border-er-border space-y-1">
          <div className="flex items-center gap-2">
            <h1 className="font-display text-2xl font-black text-er-text tracking-tight">
              Platform Settings
            </h1>
            <span className="text-er-danger font-display font-black text-xl">///</span>
          </div>
          <p className="text-xs text-er-text-secondary font-medium">
            Configure local Foundry paths, RPC nodes, and API authentication.
          </p>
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

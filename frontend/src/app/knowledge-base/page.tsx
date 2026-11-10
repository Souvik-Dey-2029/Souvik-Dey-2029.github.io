"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { AppShell } from "@/components/layout/AppShell";
import { Badge } from "@/components/ui/Badge";
import { CardSkeleton } from "@/components/ui/Skeleton";
import {
  Search,
  Database,
  ExternalLink,
  Code2,
  Terminal,
  FileText,
  DollarSign,
  ChevronRight,
} from "lucide-react";
import { getIncidents } from "@/lib/api";
import { ExploitIncident } from "@/types";

const CATEGORIES = [
  "All",
  "Reentrancy",
  "Access Control",
  "Oracle Manipulation",
  "Flash Loan",
];

const FALLBACK_INCIDENTS: ExploitIncident[] = [
  {
    id: "EXP-2021-004-CREAM",
    incident_id: "EXP-2021-004-CREAM",
    name: "Cream Finance Flash Loan Exploit",
    vulnerability_category: "Oracle Manipulation",
    root_cause:
      "Manipulable price computation from pool reserves and price vulnerabilities during multi-borrow workflows.",
    loss_amount_usd: "$130,000,000",
    mitigation: "Use decentralized TWAP oracles and secure reentrancy guards on all pool borrow paths.",
    verification_status: "verified",
    created_at: new Date().toISOString(),
  },
  {
    id: "EXP-2017-003-PARITY",
    incident_id: "EXP-2017-003-PARITY",
    name: "Parity Multisig Wallet Freeze",
    vulnerability_category: "Access Control",
    root_cause:
      "Uninitialized library contract permitted an unauthenticated user to invoke initWallet() and subsequently kill the logic contract.",
    loss_amount_usd: "$150,000,000",
    mitigation: "Ensure library contracts are explicitly initialized in constructors and disable selfdestruct.",
    verification_status: "verified",
    created_at: new Date().toISOString(),
  },
  {
    id: "EXP-2016-001-THEDAO",
    incident_id: "EXP-2016-001-THEDAO",
    name: "The DAO Reentrancy Hack",
    vulnerability_category: "Reentrancy",
    root_cause:
      "Recursive splitDAO calls permitted repeated ether transfers before internal balance deduction.",
    loss_amount_usd: "$60,000,000",
    mitigation: "Follow Checks-Effects-Interactions pattern and use nonReentrant mutex guards.",
    verification_status: "verified",
    created_at: new Date().toISOString(),
  },
];

export default function KnowledgeBasePage() {
  const [incidents, setIncidents] = useState<ExploitIncident[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedCategory, setSelectedCategory] = useState("All");
  const [searchQuery, setSearchQuery] = useState("");

  useEffect(() => {
    async function fetchCorpus() {
      try {
        const data = await getIncidents();
        if (data && data.length > 0) {
          setIncidents(data);
        } else {
          setIncidents(FALLBACK_INCIDENTS);
        }
      } catch (err) {
        setIncidents(FALLBACK_INCIDENTS);
      } finally {
        setLoading(false);
      }
    }
    fetchCorpus();
  }, []);

  const filteredIncidents = incidents.filter((inc) => {
    const category = inc.vulnerability_category || "";
    const matchesCat =
      selectedCategory === "All" ||
      category.toLowerCase() === selectedCategory.toLowerCase();
    const matchesSearch =
      (inc.name || "").toLowerCase().includes(searchQuery.toLowerCase()) ||
      (inc.root_cause || "").toLowerCase().includes(searchQuery.toLowerCase());
    return matchesCat && matchesSearch;
  });

  return (
    <AppShell>
      <div className="space-y-6 animate-fade-in-up">
        {/* Header */}
        <div className="pb-4 border-b-2 border-er-border space-y-1">
          <div className="flex items-center gap-2">
            <h1 className="font-display text-2xl sm:text-3xl font-black text-er-text tracking-tight">
              Exploit Corpus
            </h1>
            <span className="text-er-danger font-display font-black text-2xl">{'///'}</span>
          </div>
          <p className="text-xs sm:text-sm text-er-text-secondary font-medium">
            Curated real-world exploits, root causes, and reproducible test cases.
          </p>
        </div>

        {/* Search Bar Input */}
        <div className="relative">
          <Search className="absolute left-4 top-3.5 w-4 h-4 text-er-text-secondary" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search incidents, protocols, or vulnerability types..."
            className="w-full pl-11 pr-4 py-2.5 rounded-er-md bg-er-surface border-2 border-er-border text-sm font-sans placeholder:text-er-text-secondary focus-ring shadow-er-sm"
          />
        </div>

        {/* Category Filters */}
        <div className="flex flex-wrap gap-2">
          {CATEGORIES.map((cat) => (
            <button
              key={cat}
              onClick={() => setSelectedCategory(cat)}
              className={`px-3.5 py-1.5 rounded-er-sm text-xs font-mono font-bold uppercase border-2 transition-all ${
                selectedCategory === cat
                  ? "bg-er-accent text-er-text border-er-border shadow-er-sm"
                  : "bg-er-surface text-er-text-secondary border-er-border hover:bg-er-surface-alt"
              }`}
            >
              {cat}
            </button>
          ))}
        </div>

        {/* Incident Cards Grid */}
        <div className="space-y-4">
          {loading ? (
            <>
              <CardSkeleton />
              <CardSkeleton />
            </>
          ) : (
            filteredIncidents.map((incident) => (
              <div
                key={incident.id}
                className="neo-card p-6 flex flex-col md:flex-row gap-6 justify-between items-start md:items-center"
              >
                <div className="space-y-2 max-w-2xl">
                  <div className="flex items-center gap-3">
                    <span className="text-xs font-mono font-bold text-er-text-secondary">
                      {incident.id}
                    </span>
                    <Badge variant="medium">{incident.vulnerability_category}</Badge>
                  </div>
                  <h3 className="font-display font-bold text-lg text-er-text">
                    {incident.name}
                  </h3>
                  <p className="text-xs text-er-text-secondary leading-relaxed font-medium">
                    {incident.root_cause}
                  </p>

                  <div className="pt-2 flex flex-wrap items-center gap-4 text-xs font-mono font-bold text-er-text">
                    <button className="flex items-center gap-1.5 hover:text-er-accent-dark transition-colors">
                      <Code2 className="w-3.5 h-3.5" />
                      <span>View Code</span>
                    </button>
                    <button className="flex items-center gap-1.5 hover:text-er-accent-dark transition-colors">
                      <Terminal className="w-3.5 h-3.5" />
                      <span>Foundry Harness</span>
                    </button>
                    <button className="flex items-center gap-1.5 hover:text-er-accent-dark transition-colors">
                      <FileText className="w-3.5 h-3.5" />
                      <span>Post-Mortem</span>
                    </button>
                  </div>
                </div>

                <div className="flex md:flex-col items-end justify-between w-full md:w-auto gap-4 shrink-0">
                  <div className="text-right">
                    <span className="text-[10px] font-mono font-bold uppercase text-er-danger block">
                      Loss Estimate
                    </span>
                    <span className="text-base font-display font-black text-er-danger">
                      {incident.loss_amount_usd || "$100M+"}
                    </span>
                  </div>

                  <Link
                    href={`/investigations/${incident.id}`}
                    className="neo-btn bg-er-surface-alt border-2 border-er-border p-2 rounded-er-sm hover:bg-er-accent transition-colors shadow-er-sm"
                  >
                    <ChevronRight className="w-4 h-4 text-er-text" />
                  </Link>
                </div>
              </div>
            ))
          )}
        </div>
      </div>
    </AppShell>
  );
}

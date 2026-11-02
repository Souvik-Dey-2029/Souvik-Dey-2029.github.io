"use client";

import React from "react";
import Link from "next/link";
import {
  Database,
  History,
  Terminal,
  ShieldAlert,
  Search,
  ExternalLink,
} from "lucide-react";
import { Navbar } from "@/components/ui/Navbar";
import { Sidebar } from "@/components/ui/Sidebar";
import { Button } from "@/components/ui/Button";

const INITIAL_CORPUS_PREVIEW = [
  {
    name: "The DAO Hack",
    year: 2016,
    vector: "Reentrancy",
    loss: "3.6M ETH",
    rootCause: "State deduction after call.value fallback transfer",
    status: "Indexed in Corpus",
  },
  {
    name: "Parity Multisig Wallet Freeze",
    year: 2017,
    vector: "Arbitrary Selfdestruct",
    loss: "513k ETH",
    rootCause: "Unprotected initWallet and selfdestruct in implementation library",
    status: "Indexed in Corpus",
  },
  {
    name: "Lendf.Me Protocol",
    year: 2020,
    vector: "ERC-777 Reentrancy",
    loss: "$25M",
    rootCause: "ImBTC tokensReceived hook invoked during supply accounting",
    status: "Indexed in Corpus",
  },
  {
    name: "Cream Finance Flash Loan",
    year: 2021,
    vector: "Price Oracle Manipulation",
    loss: "$130M",
    rootCause: "Collateral pricing manipulation across un-arbitraged AMM reserves",
    status: "Indexed in Corpus",
  },
];

export default function KnowledgeBasePage() {
  return (
    <div className="min-h-screen bg-[#0B0D12] text-[#F4F6FA] flex flex-col">
      <Navbar />
      <div className="flex flex-1">
        <Sidebar />
        <main className="flex-1 p-6 sm:p-8 max-w-5xl overflow-y-auto">
          {/* Header */}
          <div className="pb-6 border-b border-[#232836]">
            <div className="flex items-center gap-2">
              <h1 className="text-xl font-bold text-[#F4F6FA] tracking-tight">
                Historical Exploit Intelligence Corpus
              </h1>
              <span className="text-[10px] font-mono uppercase bg-indigo-950/40 border border-indigo-800/40 text-indigo-400 px-2 py-0.5 rounded">
                Knowledge Base (Foundation)
              </span>
            </div>
            <p className="text-xs text-[#929BAA] mt-1">
              Curated Web3 exploit corpus containing root causes, attack preconditions, Foundry replay harnesses, and mitigations.
            </p>
          </div>

          {/* Planned RAG Architecture Box */}
          <div className="my-6 p-5 rounded-lg bg-[#11141B] border border-[#232836]">
            <div className="flex items-center gap-2 mb-2">
              <Database className="w-4 h-4 text-indigo-400" />
              <h2 className="text-xs font-semibold text-[#F4F6FA] uppercase font-mono tracking-wider">
                Corpus Indexing & RAG Retrieval
              </h2>
            </div>
            <p className="text-xs text-[#929BAA] leading-relaxed">
              ExploitReplay indexes post-mortems and proof-of-concept attack scripts using hybrid search (BM25 keyword matching + Supabase pgvector semantic embeddings). This powers automatic correlation between your contracts and historical incidents.
            </p>
          </div>

          {/* Seed Corpus Table */}
          <div className="bg-[#11141B] border border-[#232836] rounded-lg overflow-hidden">
            <div className="px-4 py-3 bg-[#171B24] border-b border-[#232836] flex items-center justify-between text-xs">
              <span className="font-semibold text-[#F4F6FA]">
                Seed Corpus Incident Index
              </span>
              <span className="text-[#929BAA] font-mono text-[11px]">
                {INITIAL_CORPUS_PREVIEW.length} Verified Incidents
              </span>
            </div>

            <table className="w-full text-left text-xs">
              <thead className="border-b border-[#232836] text-[#929BAA] uppercase font-mono">
                <tr>
                  <th className="py-2.5 px-4 font-medium">Incident Name</th>
                  <th className="py-2.5 px-4 font-medium">Year</th>
                  <th className="py-2.5 px-4 font-medium">Attack Vector</th>
                  <th className="py-2.5 px-4 font-medium">Impact</th>
                  <th className="py-2.5 px-4 font-medium">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#232836]">
                {INITIAL_CORPUS_PREVIEW.map((inc) => (
                  <tr key={inc.name} className="hover:bg-[#171B24]/40 transition-colors">
                    <td className="py-3 px-4 font-medium text-[#F4F6FA]">
                      {inc.name}
                    </td>
                    <td className="py-3 px-4 font-mono text-[#929BAA]">
                      {inc.year}
                    </td>
                    <td className="py-3 px-4 text-indigo-400 font-mono">
                      {inc.vector}
                    </td>
                    <td className="py-3 px-4 text-[#929BAA] font-mono">
                      {inc.loss}
                    </td>
                    <td className="py-3 px-4">
                      <span className="text-[10px] font-mono text-emerald-400 bg-emerald-950/40 border border-emerald-800/40 px-2 py-0.5 rounded">
                        {inc.status}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </main>
      </div>
    </div>
  );
}


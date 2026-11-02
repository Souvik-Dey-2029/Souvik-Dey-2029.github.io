"use client";

import React from "react";
import { motion } from "framer-motion";
import { ShieldAlert, Terminal, Lock, Cpu, Activity, Database, CheckCircle2 } from "lucide-react";

export function LoginDecorations() {
  return (
    <div className="absolute inset-0 pointer-events-none overflow-hidden -z-5" aria-hidden="true">
      {/* 1. Top-Left Floating Wireframe Cube */}
      <motion.div
        animate={{
          rotate: [0, 360],
          y: [0, -15, 0],
        }}
        transition={{
          rotate: { duration: 45, repeat: Infinity, ease: "linear" },
          y: { duration: 6, repeat: Infinity, ease: "easeInOut" },
        }}
        className="absolute top-20 left-12 lg:left-24 w-28 h-28 border-2 border-er-border/40 rounded-lg hidden md:block"
        style={{ transform: "rotate(45deg)" }}
      >
        <div className="absolute inset-2 border border-dashed border-er-accent/60 rounded-sm" />
      </motion.div>

      {/* 2. Top-Right Technical Coordinates & Status Pill */}
      <motion.div
        initial={{ opacity: 0, x: 20 }}
        animate={{ opacity: 1, x: 0 }}
        transition={{ duration: 0.6, delay: 0.2 }}
        className="absolute top-16 right-8 lg:right-24 hidden sm:flex flex-col items-end space-y-2 select-none"
      >
        <div className="px-3 py-1.5 rounded-er-sm border-2 border-er-border bg-er-surface text-[11px] font-mono font-bold text-er-text shadow-er-sm flex items-center gap-2">
          <span className="w-2 h-2 rounded-full bg-er-accent-dark animate-pulse" />
          <span>TERMINAL GATEWAY // LIVE</span>
        </div>
        <div className="text-[10px] font-mono text-er-text-secondary/70 text-right">
          <div>AUTH_METHOD: SUPABASE_JWT</div>
          <div>SESSION_MAX: 14_DAYS</div>
        </div>
      </motion.div>

      {/* 3. Bottom-Left Security Shield Badge */}
      <motion.div
        animate={{
          y: [0, 10, 0],
          rotate: [-3, 3, -3],
        }}
        transition={{
          duration: 7,
          repeat: Infinity,
          ease: "easeInOut",
        }}
        className="absolute bottom-20 left-12 lg:left-28 hidden lg:flex items-center gap-3 p-3 rounded-er-md border-2 border-er-border bg-er-surface shadow-er-md select-none"
      >
        <div className="w-8 h-8 rounded-er-sm bg-er-accent border border-er-border flex items-center justify-center text-er-text font-bold">
          <ShieldAlert className="w-4 h-4 stroke-[2.5]" />
        </div>
        <div className="font-mono text-xs">
          <div className="font-bold text-er-text">Zero Fabricated Alerts</div>
          <div className="text-[10px] text-er-text-secondary">Corpus: 100+ Exploits</div>
        </div>
      </motion.div>

      {/* 4. Bottom-Right Floating Hexagon */}
      <motion.div
        animate={{
          rotate: [360, 0],
          y: [0, -10, 0],
        }}
        transition={{
          rotate: { duration: 50, repeat: Infinity, ease: "linear" },
          y: { duration: 8, repeat: Infinity, ease: "easeInOut" },
        }}
        className="absolute bottom-24 right-12 lg:right-32 w-24 h-24 border border-er-border-muted/60 rounded-full hidden md:block"
      >
        <div className="absolute inset-3 border border-dashed border-er-border/40 rounded-full" />
      </motion.div>

      {/* 5. Minimal Corner Crosshairs */}
      <div className="absolute top-8 left-8 text-xs font-mono font-bold text-er-text-secondary/40 select-none hidden lg:block">
        + [AUTH_GATEWAY]
      </div>
      <div className="absolute bottom-8 right-8 text-xs font-mono font-bold text-er-text-secondary/40 select-none hidden lg:block">
        [EVM_ISOLATED] +
      </div>
    </div>
  );
}


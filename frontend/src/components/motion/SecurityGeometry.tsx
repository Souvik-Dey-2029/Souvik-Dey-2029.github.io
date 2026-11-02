"use client";

import React from "react";
import { motion } from "framer-motion";

export function SecurityGeometry() {
  return (
    <div className="absolute inset-0 pointer-events-none overflow-hidden -z-5" aria-hidden="true">
      {/* 1. Rotating Wireframe Cube in Hero Right Background */}
      <motion.div
        animate={{
          rotate: [0, 360],
          y: [0, -12, 0],
        }}
        transition={{
          rotate: { duration: 40, repeat: Infinity, ease: "linear" },
          y: { duration: 6, repeat: Infinity, ease: "easeInOut" },
        }}
        className="absolute top-24 right-12 w-32 h-32 border border-er-border-muted/50 rounded-lg hidden lg:block"
        style={{ transform: "rotate(45deg)" }}
      >
        <div className="absolute inset-2 border border-dashed border-er-accent/40 rounded-sm" />
      </motion.div>

      {/* 2. Precision Hexagon Badge Wireframe */}
      <motion.div
        animate={{
          rotate: [360, 0],
          y: [0, 8, 0],
        }}
        transition={{
          rotate: { duration: 48, repeat: Infinity, ease: "linear" },
          y: { duration: 7, repeat: Infinity, ease: "easeInOut" },
        }}
        className="absolute bottom-16 left-8 w-24 h-24 border border-er-border-muted/40 rounded-full hidden md:block"
      >
        <div className="absolute inset-3 border border-er-border/30 rounded-full" />
      </motion.div>

      {/* 3. EVM Architecture Coordinate Corner Marks */}
      <div className="absolute top-12 left-8 text-[9px] font-mono font-bold text-er-text-secondary/40 select-none hidden sm:block">
        <div>SYS: EVM_HARNESS_V0.8</div>
        <div>NET: DETERMINISTIC_SANDBOX</div>
      </div>
    </div>
  );
}


"use client";

import React, { useRef, useState } from "react";
import { motion, useMotionValue, useSpring, useTransform } from "framer-motion";
import { Bug, Terminal, Activity, Layers, ShieldAlert, Cpu } from "lucide-react";

export function HeroTerminal3D() {
  const containerRef = useRef<HTMLDivElement>(null);
  const [isHovered, setIsHovered] = useState(false);

  // Mouse physics coordinates
  const rawX = useMotionValue(0);
  const rawY = useMotionValue(0);

  // Smooth rotational springs
  const springX = useSpring(rawX, { stiffness: 200, damping: 24 });
  const springY = useSpring(rawY, { stiffness: 200, damping: 24 });

  // Moderate natural perspective tilt
  const rotateX = useTransform(springY, [-0.5, 0.5], [8, -8]);
  const rotateY = useTransform(springX, [-0.5, 0.5], [-10, 10]);

  // Dynamic light glare layer
  const glareX = useTransform(springX, [-0.5, 0.5], ["0%", "100%"]);
  const glareY = useTransform(springY, [-0.5, 0.5], ["0%", "100%"]);

  const handleMouseMove = (e: React.MouseEvent<HTMLDivElement>) => {
    if (!containerRef.current) return;
    const rect = containerRef.current.getBoundingClientRect();
    const mouseCenterX = (e.clientX - rect.left) / rect.width - 0.5;
    const mouseCenterY = (e.clientY - rect.top) / rect.height - 0.5;
    rawX.set(mouseCenterX);
    rawY.set(mouseCenterY);
  };

  const handleMouseEnter = () => setIsHovered(true);
  const handleMouseLeave = () => {
    setIsHovered(false);
    rawX.set(0);
    rawY.set(0);
  };

  return (
    <div
      ref={containerRef}
      onMouseMove={handleMouseMove}
      onMouseEnter={handleMouseEnter}
      onMouseLeave={handleMouseLeave}
      style={{ perspective: "1200px" }}
      className="relative w-full select-none"
    >
      {/* ============================================================== */}
      {/* LAYER 1: Geometric Backing Structure & Technical Metadata      */}
      {/* ============================================================== */}
      <motion.div
        style={{
          transformStyle: "preserve-3d",
          rotateX,
          rotateY,
          translateZ: -30,
        }}
        className="absolute -inset-4 pointer-events-none rounded-er-lg border border-er-border-muted/60 bg-er-surface-alt/40 -z-10 shadow-er-sm hidden sm:block"
      >
        {/* Floating Technical Labels */}
        <div className="absolute -top-3 left-6 px-2 py-0.5 bg-er-surface border border-er-border text-[10px] font-mono font-bold text-er-text-secondary flex items-center gap-1.5 shadow-er-sm">
          <Activity className="w-3 h-3 text-er-accent-dark animate-pulse" />
          <span>EVM TRACE #04 • CALL DEPTH: 03</span>
        </div>
        <div className="absolute -bottom-3 right-6 px-2 py-0.5 bg-er-surface border border-er-border text-[10px] font-mono font-bold text-er-text-secondary flex items-center gap-1.5 shadow-er-sm">
          <span>SLOT: 0x02 • PC: 0x1A4</span>
        </div>
        {/* Subtle crosshair marks */}
        <span className="absolute -top-1.5 -left-1.5 text-xs font-mono font-bold text-er-text-secondary">+</span>
        <span className="absolute -top-1.5 -right-1.5 text-xs font-mono font-bold text-er-text-secondary">+</span>
        <span className="absolute -bottom-1.5 -left-1.5 text-xs font-mono font-bold text-er-text-secondary">+</span>
        <span className="absolute -bottom-1.5 -right-1.5 text-xs font-mono font-bold text-er-text-secondary">+</span>
      </motion.div>

      {/* ============================================================== */}
      {/* LAYER 2 & 3: Main Terminal Outer Chassis & Display Plane       */}
      {/* ============================================================== */}
      <motion.div
        style={{
          transformStyle: "preserve-3d",
          rotateX,
          rotateY,
        }}
        animate={{
          scale: isHovered ? 1.015 : 1,
          translateZ: isHovered ? 18 : 0,
        }}
        transition={{ duration: 0.2 }}
        className="relative border-2 border-er-border rounded-er-lg bg-er-code-bg shadow-er-lg overflow-hidden"
      >
        {/* Dynamic Glare Reflection Overlay */}
        {isHovered && (
          <motion.div
            className="pointer-events-none absolute inset-0 opacity-20 overflow-hidden z-30"
            style={{
              background: `radial-gradient(circle 350px at ${glareX} ${glareY}, rgba(183,243,74,0.45), transparent 75%)`,
            }}
          />
        )}

        {/* Chassis Title Bar */}
        <div className="bg-er-surface-alt border-b-2 border-er-border px-4 py-3 flex items-center justify-between text-xs relative z-10">
          <div className="flex items-center gap-2">
            <span className="w-3 h-3 rounded-full bg-er-danger border border-er-border inline-block" />
            <span className="w-3 h-3 rounded-full bg-er-warning border border-er-border inline-block" />
            <span className="w-3 h-3 rounded-full bg-er-accent border border-er-border inline-block" />
            <span className="ml-2 font-mono text-er-text font-bold text-[11px] flex items-center gap-1.5">
              <Terminal className="w-3.5 h-3.5 text-er-text-secondary" />
              <span>VaultRouter.sol — Security Engine</span>
            </span>
          </div>
          <span className="text-[10px] font-mono font-bold uppercase bg-er-accent text-er-text border border-er-border px-2 py-0.5 rounded-er-sm shadow-er-sm">
            ISOLATED EVM HARNESS
          </span>
        </div>

        {/* Terminal Screen Body */}
        <div className="p-5 font-mono text-xs space-y-4 text-er-code-text bg-er-code-bg relative z-10">
          {/* Analysis Milestones */}
          <div className="space-y-1.5 text-xs">
            <div className="flex items-center justify-between text-er-code-text">
              <span className="flex items-center gap-2">
                <span className="text-er-accent font-bold">✓</span>
                <span>AST & Control Flow Graph Generation</span>
              </span>
              <span className="text-[11px] font-mono text-er-accent-dark">100%</span>
            </div>
            <div className="flex items-center justify-between text-er-code-text">
              <span className="flex items-center gap-2">
                <span className="text-er-accent font-bold">✓</span>
                <span>Historical Incident Corpus Matching (BM25)</span>
              </span>
              <span className="text-[11px] font-mono text-er-accent-dark">100%</span>
            </div>
            <div className="flex items-center justify-between text-er-code-text">
              <span className="flex items-center gap-2">
                <span className="text-er-accent font-bold">✓</span>
                <span>Foundry Anvil Sandboxed Replay</span>
              </span>
              <span className="text-[11px] font-mono text-er-accent-dark">READY</span>
            </div>
            <div className="flex items-center justify-between text-er-code-text">
              <span className="flex items-center gap-2">
                <span className="text-er-accent font-bold">✓</span>
                <span>Regression Patch Verification Suite</span>
              </span>
              <span className="text-[11px] font-mono text-er-accent-dark">ACTIVE</span>
            </div>
          </div>

          {/* ============================================================== */}
          {/* LAYER 4: Elevated 3D Reentrancy Vulnerability Alert Panel      */}
          {/* ============================================================== */}
          <motion.div
            style={{
              transformStyle: "preserve-3d",
              translateZ: 28, // Floats distinctively in front of terminal screen
            }}
            whileHover={{ scale: 1.02, translateZ: 38 }}
            transition={{ type: "spring", stiffness: 300, damping: 20 }}
            className="p-4 rounded-er-md bg-er-danger text-white border-2 border-er-border shadow-er-md space-y-2.5 relative"
          >
            {/* Header */}
            <div className="flex items-center justify-between font-bold">
              <span className="text-xs uppercase tracking-wide flex items-center gap-1.5">
                <Bug className="w-4 h-4 fill-current" />
                <span>HIGH RISK: REENTRANCY (CEI PATTERN)</span>
              </span>
              <span className="text-[11px] font-mono bg-white text-er-text px-1.5 py-0.2 rounded-er-sm border border-er-border font-bold">
                LINE 23
              </span>
            </div>

            {/* Solidity Snippet */}
            <div className="p-2.5 rounded-er-sm bg-er-code-bg text-er-code-text text-[11px] border border-white/20 space-y-0.5">
              <p className="text-white/50">22 require(balances[msg.sender] &gt;= amount);</p>
              <p className="text-er-accent font-bold bg-er-accent/15 px-1 py-0.5 rounded">
                23 (bool success, ) = msg.sender.call&#123;value: amount&#125;("");
              </p>
              <p className="text-white/50">24 balances[msg.sender] -= amount; // State update after call</p>
            </div>

            {/* Match Metadata */}
            <div className="flex items-center justify-between text-[11px] font-mono pt-1 text-white/95 border-t border-white/20">
              <span className="font-bold">Similarity Score: 92%</span>
              <span>Corpus Match: The DAO (2016)</span>
            </div>
          </motion.div>
        </div>
      </motion.div>
    </div>
  );
}


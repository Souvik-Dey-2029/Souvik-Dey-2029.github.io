"use client";

import React, { useEffect, useRef } from "react";

// Expanded security, EVM, opcode, hex, assembly, and Solidity technical tokens
const SECURITY_TOKENS = [
  // Hexadecimal constants & memory addresses
  "0x7f4a", "0xdead", "0x1337", "0x0000", "0xff", "0xdeadbeef", "0xc0ffee", "0xba5e",
  "0x892a", "0x3f1c", "0xa04b", "0x55aa", "0xcafe", "0x01", "0x40", "0x20", "0x80",
  // EVM Opcodes
  "DELEGATECALL", "STATICCALL", "CALLVALUE", "SLOAD", "SSTORE", "REVERT", "JUMPI", "CALL",
  "SELFDESTRUCT", "ORIGIN", "GASLIMIT", "TIMESTAMP", "EXTCODESIZE", "LOG1", "LOG2", "MLOAD",
  "MSTORE", "MSTORE8", "SHA3", "CODESIZE", "CALLDATALOAD", "CALLDATASIZE", "RETURNDATACOPY",
  // Solidity runtime tokens & idioms
  "msg.sender", "tx.origin", "require()", "fallback()", "receive()", "nonReentrant", "onlyOwner",
  "balances[msg.sender]", "ecrecover", "keccak256", "abi.encodePacked", "type(uint256).max",
  "block.number", "block.timestamp", "selfdestruct()", "msg.value", "assembly { }",
  // Execution trace metadata & registers
  "BLOCK 18450", "GAS: 125k", "TRACE #04", "SLOT 0x02", "PC: 0x1A4", "CALL DEPTH 03",
  "STATE_DIFF", "RETURN_DATA", "MEM[0x40]", "REVERT_REASON", "STACK[0]", "STACK[1]",
  "ANVIL: FORK_BLOCK 19402120", "FORK_RPC: LOCAL", "TX_HASH: 0x9b3a...110e",
  // Binary bitstrings
  "01001010", "10110101", "00101101", "11000011", "00010111", "11101010", "10001101",
  "00111001", "11010010", "01101100", "11110000", "00001111",
  // Security rules & exploit tags
  "CEI_RULE", "REENTRANCY_GUARD", "OVERFLOW_CHECK", "AUTH_VERIFIED", "FLASH_LOAN_CHECK",
  "ORACLE_PRICE_LAG", "SANDBOX_EVM", "FOUNDRY_ASSERT", "AST_WALK_NODE",
];

interface DataGlyph {
  x: number;
  y: number;
  text: string;
  size: number;
  baseAlpha: number;
  alpha: number;
  revealedAlpha: number;
  isHexOrBinary: boolean;
  isOpcode: boolean;
  driftX: number;
  driftY: number;
  flickerCounter: number;
}

export default function SecurityDataField() {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const animFrameId = useRef<number>(0);
  const mouse = useRef({
    x: -2000,
    y: -2000,
    targetX: -2000,
    targetY: -2000,
    speed: 0,
    active: false,
    radius: 220, // Scanning aura radius
  });

  useEffect(() => {
    const prefersReducedMotion = window.matchMedia(
      "(prefers-reduced-motion: reduce)"
    ).matches;

    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d", { alpha: true });
    if (!ctx) return;

    let width = (canvas.width = window.innerWidth);
    let height = (canvas.height = window.innerHeight);

    let glyphs: DataGlyph[] = [];

    const initGlyphs = () => {
      glyphs = [];
      // Higher density grid: 95px x 45px (more text tokens across the background)
      const cellWidth = 95;
      const cellHeight = 45;
      const cols = Math.ceil(width / cellWidth);
      const rows = Math.ceil(height / cellHeight);

      let tokenIdx = 0;

      for (let r = 0; r < rows; r++) {
        for (let c = 0; c < cols; c++) {
          // 88% cell occupancy for a rich, continuous ambient texture
          if (Math.random() > 0.12) {
            const token = SECURITY_TOKENS[tokenIdx % SECURITY_TOKENS.length];
            tokenIdx++;

            const isHexOrBinary = token.startsWith("0x") || token.startsWith("01") || token.startsWith("10");
            const isOpcode = token === token.toUpperCase() && !isHexOrBinary && !token.includes(" ") && !token.includes(":");

            glyphs.push({
              x: c * cellWidth + (Math.random() - 0.5) * 25 + 10,
              y: r * cellHeight + (Math.random() - 0.5) * 18 + 15,
              text: token,
              size: isHexOrBinary ? 9.5 : isOpcode ? 10.5 : 10,
              // Subtle baseline visibility (warm ivory friendly: ~0.04 to 0.065)
              baseAlpha: 0.038 + Math.random() * 0.025,
              alpha: 0.04,
              revealedAlpha: 0,
              isHexOrBinary,
              isOpcode,
              driftX: (Math.random() - 0.5) * 0.14,
              driftY: -Math.random() * 0.16 - 0.06, // subtle upward drift
              flickerCounter: Math.floor(Math.random() * 120),
            });
          }
        }
      }
    };

    initGlyphs();

    const handleResize = () => {
      width = canvas.width = window.innerWidth;
      height = canvas.height = window.innerHeight;
      initGlyphs();
    };

    const handleMouseMove = (e: MouseEvent) => {
      mouse.current.targetX = e.clientX;
      mouse.current.targetY = e.clientY;
      mouse.current.active = true;
    };

    const handleMouseLeave = () => {
      mouse.current.active = false;
      mouse.current.targetX = -2000;
      mouse.current.targetY = -2000;
    };

    window.addEventListener("resize", handleResize);
    window.addEventListener("mousemove", handleMouseMove, { passive: true });
    document.addEventListener("mouseleave", handleMouseLeave);

    const auraRadius = mouse.current.radius;
    const auraRadiusSq = auraRadius * auraRadius;

    const render = () => {
      // Smooth cursor interpolation
      const m = mouse.current;
      const prevX = m.x;
      const prevY = m.y;
      m.x += (m.targetX - m.x) * 0.16;
      m.y += (m.targetY - m.y) * 0.16;
      m.speed = Math.sqrt((m.x - prevX) ** 2 + (m.y - prevY) ** 2);

      ctx.clearRect(0, 0, width, height);

      // 1. Draw background scanning aura when cursor is active
      if (m.active && m.x > -500) {
        // Soft outer lime-green radial gradient
        const auraGrad = ctx.createRadialGradient(
          m.x,
          m.y,
          0,
          m.x,
          m.y,
          auraRadius
        );
        auraGrad.addColorStop(0, "rgba(183, 243, 74, 0.16)");
        auraGrad.addColorStop(0.4, "rgba(183, 243, 74, 0.09)");
        auraGrad.addColorStop(0.75, "rgba(183, 243, 74, 0.03)");
        auraGrad.addColorStop(1, "rgba(183, 243, 74, 0)");

        ctx.fillStyle = auraGrad;
        ctx.beginPath();
        ctx.arc(m.x, m.y, auraRadius, 0, Math.PI * 2);
        ctx.fill();

        // Subtle scanning ring
        ctx.beginPath();
        ctx.arc(m.x, m.y, auraRadius * 0.68, 0, Math.PI * 2);
        ctx.strokeStyle = "rgba(134, 185, 45, 0.22)";
        ctx.lineWidth = 1;
        ctx.setLineDash([4, 6]);
        ctx.stroke();
        ctx.setLineDash([]);
      }

      // 2. Render Security Intelligence Glyphs
      ctx.textAlign = "left";
      ctx.textBaseline = "middle";

      for (let i = 0; i < glyphs.length; i++) {
        const g = glyphs[i];

        if (!prefersReducedMotion) {
          // Slow upward technical flow
          g.y += g.driftY;
          g.x += g.driftX;

          // Wrap boundaries
          if (g.y < -30) g.y = height + 20;
          if (g.x < -40) g.x = width + 30;
          if (g.x > width + 40) g.x = -30;

          // Subtle flicker on rare frames
          g.flickerCounter++;
          if (g.flickerCounter % 150 === 0 && Math.random() > 0.6) {
            g.alpha = Math.min(0.5, g.alpha + 0.14);
          }
        }

        // Distance to scanning aura center
        const dx = g.x - m.x;
        const dy = g.y - m.y;
        const distSq = dx * dx + dy * dy;

        let targetAlpha = g.baseAlpha;
        let isInsideAura = false;
        let intensity = 0;

        if (distSq < auraRadiusSq && m.active) {
          isInsideAura = true;
          const dist = Math.sqrt(distSq);
          intensity = 1 - dist / auraRadius; // 1 at center, 0 at border
          const easeIntensity = Math.pow(intensity, 1.35);
          targetAlpha = Math.min(0.92, g.baseAlpha + easeIntensity * 0.82);
        }

        // Smooth opacity transition
        g.alpha += (targetAlpha - g.alpha) * 0.15;

        // Skip drawing if completely transparent
        if (g.alpha < 0.015) continue;

        ctx.font = `${g.size}px var(--font-jetbrains-mono), "JetBrains Mono", monospace`;

        if (isInsideAura && intensity > 0.3) {
          // Highlighted state: Security Acid-Green / Charcoal contrast
          if (g.isOpcode) {
            ctx.fillStyle = `rgba(134, 185, 45, ${g.alpha})`; // Accent dark green
          } else if (g.text.includes("require") || g.text.includes("REVERT") || g.text.includes("0xdead") || g.text.includes("selfdestruct")) {
            ctx.fillStyle = `rgba(229, 72, 63, ${g.alpha * 0.95})`; // Danger red highlight
          } else {
            ctx.fillStyle = `rgba(23, 26, 23, ${g.alpha})`; // Deep charcoal
          }

          if (intensity > 0.55) {
            ctx.shadowColor = "rgba(183, 243, 74, 0.4)";
            ctx.shadowBlur = 5;
          } else {
            ctx.shadowColor = "transparent";
            ctx.shadowBlur = 0;
          }
        } else {
          // Ambient idle state: visible yet non-obtrusive technical background texture
          ctx.fillStyle = `rgba(98, 102, 94, ${g.alpha * 0.9})`;
          ctx.shadowColor = "transparent";
          ctx.shadowBlur = 0;
        }

        ctx.fillText(g.text, g.x, g.y);
      }

      animFrameId.current = requestAnimationFrame(render);
    };

    animFrameId.current = requestAnimationFrame(render);

    return () => {
      cancelAnimationFrame(animFrameId.current);
      window.removeEventListener("resize", handleResize);
      window.removeEventListener("mousemove", handleMouseMove);
      document.removeEventListener("mouseleave", handleMouseLeave);
    };
  }, []);

  return (
    <canvas
      ref={canvasRef}
      className="fixed inset-0 pointer-events-none z-0"
      aria-hidden="true"
    />
  );
}

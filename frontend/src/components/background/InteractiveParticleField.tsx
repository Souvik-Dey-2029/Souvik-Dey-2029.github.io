"use client";

import React, { useEffect, useRef } from "react";

interface Particle {
  baseX: number;
  baseY: number;
  x: number;
  y: number;
  vx: number;
  vy: number;
  size: number;
  baseSize: number;
  baseAlpha: number;
  alpha: number;
  glow: number; // 0 to 1
  phase: number;
  speed: number;
}

export default function InteractiveParticleField() {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const animFrameId = useRef<number>(0);
  const mouse = useRef({
    x: -2000,
    y: -2000,
    targetX: -2000,
    targetY: -2000,
    vx: 0,
    vy: 0,
    speed: 0,
    active: false,
    radius: 170, // Interaction radius around cursor
  });

  useEffect(() => {
    // Respect reduced motion
    const prefersReducedMotion = window.matchMedia(
      "(prefers-reduced-motion: reduce)"
    ).matches;

    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d", { alpha: true });
    if (!ctx) return;

    let width = (canvas.width = window.innerWidth);
    let height = (canvas.height = window.innerHeight);

    let particles: Particle[] = [];

    const initParticles = () => {
      particles = [];
      // Calculate responsive count: ~1 particle per 6000px^2 (~250-350 on desktop)
      const count = Math.min(
        Math.floor((width * height) / 5500),
        360
      );

      // Create a grid-influenced random distribution for uniform organic coverage
      for (let i = 0; i < count; i++) {
        const x = Math.random() * width;
        const y = Math.random() * height;
        const size = Math.random() * 2.2 + 1.2;
        const alpha = Math.random() * 0.35 + 0.2; // Base visibility on warm ivory background

        particles.push({
          baseX: x,
          baseY: y,
          x,
          y,
          vx: 0,
          vy: 0,
          size,
          baseSize: size,
          baseAlpha: alpha,
          alpha,
          glow: 0,
          phase: Math.random() * Math.PI * 2,
          speed: Math.random() * 0.008 + 0.004,
        });
      }
    };

    initParticles();

    const handleResize = () => {
      width = canvas.width = window.innerWidth;
      height = canvas.height = window.innerHeight;
      initParticles();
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

    let lastTime = performance.now();

    const render = (now: number) => {
      const dt = Math.min((now - lastTime) / 1000, 0.1);
      lastTime = now;

      // Smooth pointer interpolation (trailing physics)
      const m = mouse.current;
      const prevX = m.x;
      const prevY = m.y;
      m.x += (m.targetX - m.x) * 0.18;
      m.y += (m.targetY - m.y) * 0.18;
      m.vx = m.x - prevX;
      m.vy = m.y - prevY;
      m.speed = Math.sqrt(m.vx * m.vx + m.vy * m.vy);

      ctx.clearRect(0, 0, width, height);

      const radius = m.radius;
      const radiusSq = radius * radius;

      // Draw interactive connections & particles
      for (let i = 0; i < particles.length; i++) {
        const p = particles[i];

        if (!prefersReducedMotion) {
          // 1. Subtle ambient drifting wave (organic breathing)
          p.phase += p.speed;
          const ambientX = Math.sin(p.phase) * 6;
          const ambientY = Math.cos(p.phase * 0.8) * 6;

          // 2. Antigravity cursor wave physics
          const dx = p.x - m.x;
          const dy = p.y - m.y;
          const distSq = dx * dx + dy * dy;

          if (distSq < radiusSq && m.active) {
            const dist = Math.sqrt(distSq);
            const normX = dx / (dist || 1);
            const normY = dy / (dist || 1);

            // Force factor: Strongest at 40-70% radius creating a circular crest wave
            const relDist = dist / radius; // 0 to 1
            // Circular wave ripple profile: peak around 0.5
            const wave = Math.sin(relDist * Math.PI); 
            const force = (1 - relDist) * 32 + wave * 24;

            // Target displacement: push outward + tangential ripple from cursor movement
            const rippleX = normX * force + (m.vx * (1 - relDist) * 1.5);
            const rippleY = normY * force + (m.vy * (1 - relDist) * 1.5);

            // Accelerate particle toward ripple position
            p.vx += (p.baseX + rippleX - p.x) * 0.12;
            p.vy += (p.baseY + rippleY - p.y) * 0.12;

            // Energize particle: glow acid green & scale up
            p.glow = Math.min(p.glow + 0.15, 1);
            p.alpha = Math.min(0.95, p.baseAlpha + (1 - relDist) * 0.6);
            p.size = p.baseSize + (1 - relDist) * 2.5;
          } else {
            // Spring return to base position with damping
            const targetX = p.baseX + ambientX;
            const targetY = p.baseY + ambientY;

            p.vx += (targetX - p.x) * 0.05;
            p.vy += (targetY - p.y) * 0.05;

            // Decay glow back to idle state
            p.glow = Math.max(0, p.glow - 0.03);
            p.alpha += (p.baseAlpha - p.alpha) * 0.05;
            p.size += (p.baseSize - p.size) * 0.05;
          }

          // Apply damping physics
          p.vx *= 0.84;
          p.vy *= 0.84;

          p.x += p.vx;
          p.y += p.vy;
        }

        // 3. Render Particle
        const isGlowing = p.glow > 0.05;
        
        if (isGlowing) {
          // Acid green outer halo
          ctx.beginPath();
          ctx.arc(p.x, p.y, p.size * 3.5, 0, Math.PI * 2);
          ctx.fillStyle = `rgba(183, 243, 74, ${p.glow * 0.25})`;
          ctx.fill();

          // Acid green inner aura
          ctx.beginPath();
          ctx.arc(p.x, p.y, p.size * 1.8, 0, Math.PI * 2);
          ctx.fillStyle = `rgba(183, 243, 74, ${p.glow * 0.6})`;
          ctx.fill();

          // Core dot
          ctx.beginPath();
          ctx.arc(p.x, p.y, p.size, 0, Math.PI * 2);
          ctx.fillStyle = `rgba(34, 37, 31, ${p.alpha})`; // Charcoal core with green rim
          ctx.fill();
        } else {
          // Idle state: crisp charcoal/olive particles matching Neo-Brutalist palette
          ctx.beginPath();
          ctx.arc(p.x, p.y, p.size, 0, Math.PI * 2);
          ctx.fillStyle = `rgba(98, 102, 94, ${p.alpha * 0.8})`;
          ctx.fill();
        }

        // 4. Subtle proximity web lines (only between highly energized or close particles)
        if (isGlowing) {
          for (let j = i + 1; j < particles.length; j++) {
            const p2 = particles[j];
            if (p2.glow > 0.1) {
              const ndx = p.x - p2.x;
              const ndy = p.y - p2.y;
              const nDist = Math.sqrt(ndx * ndx + ndy * ndy);
              if (nDist < 85) {
                ctx.beginPath();
                ctx.moveTo(p.x, p.y);
                ctx.lineTo(p2.x, p2.y);
                const lineAlpha = (1 - nDist / 85) * Math.min(p.glow, p2.glow) * 0.45;
                ctx.strokeStyle = `rgba(134, 185, 45, ${lineAlpha})`;
                ctx.lineWidth = 1;
                ctx.stroke();
              }
            }
          }
        }
      }

      // 5. Draw cursor-focused magnetic ripple aura
      if (m.active && m.speed > 0.5) {
        ctx.beginPath();
        ctx.arc(m.x, m.y, radius * 0.85, 0, Math.PI * 2);
        ctx.strokeStyle = `rgba(183, 243, 74, ${Math.min(0.2, m.speed * 0.01)})`;
        ctx.lineWidth = 1.5;
        ctx.setLineDash([4, 6]);
        ctx.stroke();
        ctx.setLineDash([]);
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

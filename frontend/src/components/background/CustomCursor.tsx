"use client";

import React, { useEffect, useState, useRef } from "react";
import { motion, useSpring, useMotionValue } from "framer-motion";

export default function CustomCursor() {
  const [isVisible, setIsVisible] = useState(false);
  const [cursorType, setCursorType] = useState<"default" | "button" | "card" | "link" | "text">("default");
  const [isTouch, setIsTouch] = useState(false);

  // Raw mouse coordinates
  const mouseX = useMotionValue(-100);
  const mouseY = useMotionValue(-100);

  // Smooth lagging spring for outer ring
  const springConfig = { damping: 26, stiffness: 280, mass: 0.5 };
  const smoothX = useSpring(mouseX, springConfig);
  const smoothY = useSpring(mouseY, springConfig);

  useEffect(() => {
    // Check touch device or reduced motion
    if (
      window.matchMedia("(pointer: coarse)").matches ||
      window.matchMedia("(prefers-reduced-motion: reduce)").matches
    ) {
      setIsTouch(true);
      return;
    }

    const handleMouseMove = (e: MouseEvent) => {
      mouseX.set(e.clientX);
      mouseY.set(e.clientY);
      if (!isVisible) setIsVisible(true);

      // Inspect target element for contextual cursor morphing
      const target = e.target as HTMLElement | null;
      if (!target) return;

      const interactive = target.closest("button, .neo-btn, a, input, textarea, .neo-card, [role='button']");
      if (interactive) {
        if (interactive.tagName === "INPUT" || interactive.tagName === "TEXTAREA" || interactive.closest(".monaco-editor")) {
          setCursorType("text");
        } else if (interactive.classList.contains("neo-btn") || interactive.tagName === "BUTTON") {
          setCursorType("button");
        } else if (interactive.classList.contains("neo-card")) {
          setCursorType("card");
        } else {
          setCursorType("link");
        }
      } else {
        setCursorType("default");
      }
    };

    const handleMouseLeave = () => {
      setIsVisible(false);
    };

    window.addEventListener("mousemove", handleMouseMove, { passive: true });
    document.addEventListener("mouseleave", handleMouseLeave);

    return () => {
      window.removeEventListener("mousemove", handleMouseMove);
      document.removeEventListener("mouseleave", handleMouseLeave);
    };
  }, [isVisible, mouseX, mouseY]);

  if (isTouch || !isVisible) return null;

  // Render cursor states
  const getOuterStyles = () => {
    switch (cursorType) {
      case "button":
        return {
          scale: 1.6,
          backgroundColor: "rgba(183, 243, 74, 0.25)",
          borderColor: "#22251F",
          borderWidth: 2,
        };
      case "card":
        return {
          scale: 1.25,
          backgroundColor: "rgba(183, 243, 74, 0.12)",
          borderColor: "#B7F34A",
          borderWidth: 1.5,
        };
      case "link":
        return {
          scale: 1.4,
          backgroundColor: "rgba(229, 72, 63, 0.15)",
          borderColor: "#E5483F",
          borderWidth: 1.5,
        };
      case "text":
        return {
          scale: 0.4,
          opacity: 0.3,
          backgroundColor: "transparent",
          borderColor: "#22251F",
          borderWidth: 1,
        };
      default:
        return {
          scale: 1,
          backgroundColor: "rgba(183, 243, 74, 0.1)",
          borderColor: "#22251F",
          borderWidth: 1.5,
        };
    }
  };

  return (
    <div className="pointer-events-none fixed inset-0 z-50 overflow-hidden" aria-hidden="true">
      {/* 1. Trailing Spring Outer Ring */}
      <motion.div
        className="absolute top-0 left-0 w-8 h-8 -ml-4 -mt-4 rounded-full border border-er-border flex items-center justify-center transition-colors duration-150"
        style={{
          x: smoothX,
          y: smoothY,
        }}
        animate={getOuterStyles()}
        transition={{ type: "spring", damping: 20, stiffness: 300 }}
      />

      {/* 2. Direct Centered Acid-Green Dot */}
      <motion.div
        className="absolute top-0 left-0 w-2 h-2 -ml-1 -mt-1 rounded-full bg-er-accent border border-er-border shadow-[0_0_8px_#B7F34A]"
        style={{
          x: mouseX,
          y: mouseY,
        }}
        animate={{
          scale: cursorType === "button" ? 1.4 : cursorType === "text" ? 0.5 : 1,
          backgroundColor: cursorType === "link" ? "#E5483F" : "#B7F34A",
        }}
        transition={{ duration: 0.1 }}
      />
    </div>
  );
}


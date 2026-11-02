"use client";

import React, { useRef, useState, useEffect } from "react";
import { motion, useMotionValue, useSpring, useTransform } from "framer-motion";

interface TiltCardProps {
  children: React.ReactNode;
  className?: string;
  maxTilt?: number;
  perspective?: number;
}

export function TiltCard({
  children,
  className = "",
  maxTilt = 12,
  perspective = 1000,
}: TiltCardProps) {
  const cardRef = useRef<HTMLDivElement>(null);
  const [isHovered, setIsHovered] = useState(false);

  const x = useMotionValue(0);
  const y = useMotionValue(0);

  // Smooth springs for rotational inertia
  const mouseX = useSpring(x, { stiffness: 220, damping: 25 });
  const mouseY = useSpring(y, { stiffness: 220, damping: 25 });

  // Map mouse offsets (-1 to 1) to tilt degrees
  const rotateX = useTransform(mouseY, [-0.5, 0.5], [maxTilt, -maxTilt]);
  const rotateY = useTransform(mouseX, [-0.5, 0.5], [-maxTilt, maxTilt]);

  // Dynamic light glare layer
  const glareX = useTransform(mouseX, [-0.5, 0.5], ["0%", "100%"]);
  const glareY = useTransform(mouseY, [-0.5, 0.5], ["0%", "100%"]);

  const handleMouseMove = (e: React.MouseEvent<HTMLDivElement>) => {
    if (!cardRef.current) return;
    const rect = cardRef.current.getBoundingClientRect();
    const width = rect.width;
    const height = rect.height;

    const mouseFromCenterX = (e.clientX - rect.left) / width - 0.5;
    const mouseFromCenterY = (e.clientY - rect.top) / height - 0.5;

    x.set(mouseFromCenterX);
    y.set(mouseFromCenterY);
  };

  const handleMouseEnter = () => {
    setIsHovered(true);
  };

  const handleMouseLeave = () => {
    setIsHovered(false);
    x.set(0);
    y.set(0);
  };

  return (
    <div
      style={{ perspective: `${perspective}px` }}
      className="relative w-full"
    >
      <motion.div
        ref={cardRef}
        onMouseMove={handleMouseMove}
        onMouseEnter={handleMouseEnter}
        onMouseLeave={handleMouseLeave}
        style={{
          rotateX,
          rotateY,
          transformStyle: "preserve-3d",
        }}
        animate={{
          scale: isHovered ? 1.02 : 1,
          translateZ: isHovered ? 20 : 0,
        }}
        transition={{ duration: 0.2 }}
        className={`relative ${className}`}
      >
        {children}

        {/* Dynamic Glare Reflection Overlay */}
        {isHovered && (
          <motion.div
            className="pointer-events-none absolute inset-0 rounded-er-lg opacity-25 overflow-hidden z-20"
            style={{
              background: `radial-gradient(circle 300px at ${glareX} ${glareY}, rgba(183,243,74,0.4), transparent 80%)`,
            }}
          />
        )}
      </motion.div>
    </div>
  );
}


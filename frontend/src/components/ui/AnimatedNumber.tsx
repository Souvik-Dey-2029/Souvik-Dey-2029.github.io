"use client";

import React, { useEffect, useRef, useState } from "react";
import { motion, useInView } from "framer-motion";

interface AnimatedNumberProps {
  value: number;
  prefix?: string;
  suffix?: string;
  className?: string;
  decimals?: number;
}

// Single rolling column representing digits 0 to 9
function OdometerDigit({ digit }: { digit: number }) {
  return (
    <div className="relative inline-block h-[1.15em] w-[0.62em] overflow-hidden align-baseline">
      <motion.div
        initial={{ y: 0 }}
        animate={{ y: `-${digit * 10}%` }}
        transition={{
          duration: 1.2,
          ease: [0.16, 1, 0.3, 1], // Smooth natural mechanical deceleration
        }}
        className="absolute top-0 left-0 w-full flex flex-col items-center"
      >
        {[0, 1, 2, 3, 4, 5, 6, 7, 8, 9].map((n) => (
          <span
            key={n}
            className="h-[1.15em] flex items-center justify-center leading-none"
          >
            {n}
          </span>
        ))}
      </motion.div>
    </div>
  );
}

export default function AnimatedNumber({
  value,
  prefix = "",
  suffix = "",
  className = "",
  decimals = 0,
}: AnimatedNumberProps) {
  const containerRef = useRef<HTMLSpanElement>(null);
  const isInView = useInView(containerRef, { once: true, margin: "-10%" });
  const [hasAnimated, setHasAnimated] = useState(false);

  useEffect(() => {
    if (isInView && !hasAnimated) {
      setHasAnimated(true);
    }
  }, [isInView, hasAnimated]);

  // Format number into string chars
  const formattedString = hasAnimated
    ? decimals > 0
      ? value.toFixed(decimals)
      : Math.round(value).toString()
    : "0";

  return (
    <span
      ref={containerRef}
      className={`inline-flex items-baseline font-mono tracking-tight ${className}`}
      aria-label={`${prefix}${value}${suffix}`}
    >
      {prefix && <span>{prefix}</span>}
      {formattedString.split("").map((char, index) => {
        const isDigit = !isNaN(parseInt(char, 10));
        if (isDigit) {
          return <OdometerDigit key={index} digit={parseInt(char, 10)} />;
        }
        return (
          <span key={index} className="inline-block">
            {char}
          </span>
        );
      })}
      {suffix && <span>{suffix}</span>}
    </span>
  );
}

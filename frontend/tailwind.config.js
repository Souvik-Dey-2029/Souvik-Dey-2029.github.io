/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        er: {
          bg: "#F3F0E7",
          surface: "#FAF8F1",
          "surface-alt": "#E9E6DC",
          text: "#171A17",
          "text-secondary": "#62665E",
          accent: "#B7F34A",
          "accent-dark": "#86B92D",
          "accent-glow": "rgba(183,243,74,0.15)",
          danger: "#E5483F",
          "danger-surface": "#FCE4E0",
          warning: "#E8A317",
          "warning-surface": "#FEF3D5",
          info: "#3B82F6",
          "info-surface": "#DBEAFE",
          border: "#22251F",
          "border-muted": "#D5D1C5",
          "code-bg": "#1A1D15",
          "code-text": "#E8E5D8",
        },
      },
      fontFamily: {
        display: ["ui-sans-serif", "system-ui", "Segoe UI", "Arial", "sans-serif"],
        sans: ["ui-sans-serif", "system-ui", "Segoe UI", "Arial", "sans-serif"],
        mono: ["ui-monospace", "Cascadia Code", "Consolas", "Liberation Mono", "monospace"],
      },
      fontSize: {
        "display-xl": ["3.5rem", { lineHeight: "1.05", fontWeight: "700" }],
        "display-lg": ["2.5rem", { lineHeight: "1.1", fontWeight: "700" }],
        "heading-lg": ["1.75rem", { lineHeight: "1.2", fontWeight: "600" }],
        "heading-md": ["1.25rem", { lineHeight: "1.3", fontWeight: "600" }],
        "heading-sm": ["1rem", { lineHeight: "1.4", fontWeight: "600" }],
        "body-lg": ["1rem", { lineHeight: "1.6", fontWeight: "400" }],
        "body-md": ["0.875rem", { lineHeight: "1.5", fontWeight: "400" }],
        "body-sm": ["0.75rem", { lineHeight: "1.5", fontWeight: "400" }],
        "label": ["0.6875rem", { lineHeight: "1.2", fontWeight: "500" }],
        "mono-md": ["0.8125rem", { lineHeight: "1.5", fontWeight: "400" }],
        "mono-sm": ["0.6875rem", { lineHeight: "1.5", fontWeight: "400" }],
      },
      borderWidth: {
        "er-thin": "1px",
        "er-medium": "2px",
        "er-thick": "3px",
      },
      borderRadius: {
        "er-sm": "4px",
        "er-md": "6px",
        "er-lg": "8px",
        "er-pill": "999px",
      },
      boxShadow: {
        "er-sm": "3px 3px 0 #22251F",
        "er-md": "4px 4px 0 #22251F",
        "er-lg": "6px 6px 0 #22251F",
        "er-hover": "6px 6px 0 #22251F",
        "er-accent": "4px 4px 0 #86B92D",
        "er-none": "none",
      },
      keyframes: {
        "fade-in-up": {
          "0%": { opacity: "0", transform: "translateY(16px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
        "fade-in": {
          "0%": { opacity: "0" },
          "100%": { opacity: "1" },
        },
        "slide-in-left": {
          "0%": { opacity: "0", transform: "translateX(-16px)" },
          "100%": { opacity: "1", transform: "translateX(0)" },
        },
        "slide-in-right": {
          "0%": { opacity: "0", transform: "translateX(16px)" },
          "100%": { opacity: "1", transform: "translateX(0)" },
        },
        "shimmer": {
          "0%": { backgroundPosition: "-200% 0" },
          "100%": { backgroundPosition: "200% 0" },
        },
        "pulse-glow": {
          "0%, 100%": { opacity: "0.4" },
          "50%": { opacity: "1" },
        },
        "count-up": {
          "0%": { transform: "translateY(100%)", opacity: "0" },
          "100%": { transform: "translateY(0)", opacity: "1" },
        },
      },
      animation: {
        "fade-in-up": "fade-in-up 0.4s ease-out forwards",
        "fade-in": "fade-in 0.3s ease-out forwards",
        "slide-in-left": "slide-in-left 0.4s ease-out forwards",
        "slide-in-right": "slide-in-right 0.4s ease-out forwards",
        "shimmer": "shimmer 1.5s ease-in-out infinite",
        "pulse-glow": "pulse-glow 2s ease-in-out infinite",
        "count-up": "count-up 0.3s ease-out forwards",
      },
      spacing: {
        "18": "4.5rem",
        "88": "22rem",
        "sidebar": "240px",
      },
    },
  },
  plugins: [],
};

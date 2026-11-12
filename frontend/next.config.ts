import type { NextConfig } from "next";
import path from "path";
import fs from "fs";

// Load canonical root-level .env into process.env if present
const rootEnvPath = path.resolve(__dirname, "../.env");
if (fs.existsSync(rootEnvPath)) {
  try {
    const dotenv = require("dotenv");
    dotenv.config({ path: rootEnvPath, override: false });
  } catch {
    // If dotenv is unavailable at config evaluation, Next.js standard loader applies
  }
}

const nextConfig: NextConfig = {
  turbopack: {
    root: __dirname,
  },
  // Vercel routes same-origin API requests to the FastAPI service through root vercel.json.
  // Outside Vercel (both `next dev` and `next start`), proxy them to the local FastAPI process.
  async rewrites() {
    const backendUrl = process.env.BACKEND_API_URL || (
      process.env.VERCEL ? undefined : "http://127.0.0.1:8000"
    );
    if (backendUrl) {
      return [
        {
          source: "/api/v1/:path*",
          destination: `${backendUrl}/api/v1/:path*`,
        },
      ];
    }
    return [];
  },
};

export default nextConfig;

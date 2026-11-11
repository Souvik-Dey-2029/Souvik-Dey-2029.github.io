import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // This repository has a root lockfile for backend tooling and a frontend lockfile.
  // Pin Turbopack to the frontend package so it does not infer the parent as its root.
  turbopack: {
    root: __dirname,
  },
  // Vercel routes same-origin API requests to the FastAPI service through the
  // root vercel.json. Outside Vercel (both `next dev` and `next start`), proxy
  // them to the local FastAPI process so the production server can be verified.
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

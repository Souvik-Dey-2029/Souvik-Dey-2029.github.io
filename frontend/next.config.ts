import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Rewrites backend API calls during local development when running Next.js independently
  async rewrites() {
    // If NEXT_PUBLIC_API_URL points to a distinct host/port (e.g. http://localhost:8000),
    // Next.js can proxy /api/v1/:path* directly
    const backendUrl = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";
    
    // Only configure local proxy if backendUrl is not root/same-origin
    if (backendUrl.startsWith("http://") || backendUrl.startsWith("https://")) {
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

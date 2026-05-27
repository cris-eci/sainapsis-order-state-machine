import type { NextConfig } from "next";

const apiUrl = process.env.NEXT_PUBLIC_API_URL;

// Comma-separated list of LAN IPs/hostnames allowed to reach the dev server
// (e.g. NEXT_DEV_ORIGINS="192.168.1.104,192.168.1.50"). Used when testing the
// UI from a phone on the same WiFi.
const allowedDevOrigins = process.env.NEXT_DEV_ORIGINS
  ? process.env.NEXT_DEV_ORIGINS.split(",").map((s) => s.trim()).filter(Boolean)
  : undefined;

const nextConfig: NextConfig = {
  allowedDevOrigins,
  async rewrites() {
    if (!apiUrl) {
      throw new Error("NEXT_PUBLIC_API_URL is not set. Check web/.env.local");
    }

    return [
      {
        source: "/api/:path*",
        destination: `${apiUrl}/:path*`,
      },
    ];
  },
};

export default nextConfig;

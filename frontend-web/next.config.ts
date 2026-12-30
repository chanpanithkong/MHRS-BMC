import type { NextConfig } from "next";

const BACKEND_INTERNAL_URL = process.env.BACKEND_INTERNAL_URL || "http://backend:8000";

const nextConfig: NextConfig = {
  output: "standalone",
  async rewrites() {
    return [
      {
        source: "/api/v1/:path*",
        destination: `${BACKEND_INTERNAL_URL}/api/v1/:path*`,
      },
      {
        source: "/health/:path*",
        destination: `${BACKEND_INTERNAL_URL}/health/:path*`,
      },
    ];
  },
};

export default nextConfig;

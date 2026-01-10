import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  reactStrictMode: true,
  images: {
    remotePatterns: [
      // Allow all HTTPS image hosts for product images
      {
        protocol: 'https',
        hostname: '**',
      },
    ],
  },
};

export default nextConfig;

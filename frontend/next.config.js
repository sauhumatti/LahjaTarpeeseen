/** @type {import('next').NextConfig} */
const nextConfig = {
  images: {
    remotePatterns: [
      // Affiliate product image hosts
      {
        protocol: 'https',
        hostname: 'cdn.cocopanda.fi',
      },
      {
        protocol: 'https',
        hostname: 'images.matas.dk',
      },
      {
        protocol: 'https',
        hostname: '**.kicks.fi',
      },
      {
        protocol: 'https',
        hostname: '*.adtraction.com',
      },
      // Catch-all for any other image hosts
      {
        protocol: 'https',
        hostname: '**',
      },
    ],
  },
};

module.exports = nextConfig;

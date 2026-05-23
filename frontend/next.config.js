/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  // ESLint is not part of the Phase 1 toolchain; don't block builds on it.
  eslint: {
    ignoreDuringBuilds: true,
  },
};

module.exports = nextConfig;

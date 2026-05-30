/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  transpilePackages: ['@sbp/workflow-schema'],
  experimental: {
    typedRoutes: true,
  },
};

export default nextConfig;

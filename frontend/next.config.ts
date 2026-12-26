import type { NextConfig } from 'next';

// Dirección del backend. El navegador nunca la usa: pasa siempre por el rewrite de /api.
const API_URL = process.env.API_URL ?? 'http://localhost:8000';

const nextConfig: NextConfig = {
  cacheComponents: true,
  partialPrefetching: true,
  reactCompiler: true,
  turbopack: {
    rules: {
      '*.css': {
        loaders: ['@tailwindcss/turbopack'],
        as: '*.css',
      },
    },
  },
  async rewrites() {
    return [{ source: '/api/:path*', destination: `${API_URL}/api/:path*` }];
  },
};

export default nextConfig;

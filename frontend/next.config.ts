import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  experimental: {
    outputFileTracingIgnores: [
      '**/.next/**',
      '**/*.cache/**',
      '**/node_modules/**',
      '**/public/**',
      '**/app/**'
    ],
    outputFileTracingIncludes: {}
  }
};

export default nextConfig;

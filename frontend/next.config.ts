import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  outputFileTracingIgnores: [
    '**/.next/**',
    '**/*.cache/**',
    '**/node_modules/**',
    '**/public/**',
    '**/app/**'
  ],
  outputFileTracingIncludes: {},
};

export default nextConfig;

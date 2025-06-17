import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  output: 'standalone', 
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

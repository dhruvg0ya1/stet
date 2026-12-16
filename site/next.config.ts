import type { NextConfig } from "next";

const base = process.env.SITE_BASE ?? "";

const config: NextConfig = {
  output: "export",
  basePath: base,
  trailingSlash: true,
  reactStrictMode: true,
  env: { NEXT_PUBLIC_BASE: base },
  turbopack: {
    root: import.meta.dirname,
    rules: { "*.css": { loaders: ["@tailwindcss/turbopack"], as: "*.css" } },
  },
};

export default config;

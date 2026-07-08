import type { NextConfig } from "next";
import path from "path";

const nextConfig: NextConfig = {
  output: "standalone", // Enable standalone mode for Docker deployment
  turbopack: {
    root: path.resolve(__dirname),
  },
};

export default nextConfig;

import type { NextConfig } from "next";

const config: NextConfig = { output: "standalone", turbopack: { root: import.meta.dirname } };
export default config;

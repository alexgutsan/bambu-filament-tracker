import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Turbopack es el empaquetador de Next. Esta regla hace que los archivos
  // CSS pasen por Tailwind, que genera solo las clases que usamos.
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;

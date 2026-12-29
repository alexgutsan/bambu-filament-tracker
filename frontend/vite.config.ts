import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  // React permite usar componentes; Tailwind genera los estilos que usamos.
  plugins: [react(), tailwindcss()],
  server: {
    port: 3000,
    strictPort: true, // Si el puerto está ocupado, avisa en vez de usar otro.
    // Las peticiones a /api se envían al servidor de Python.
    proxy: { "/api": "http://127.0.0.1:8000" },
  },
});

import { defineConfig, loadEnv } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

// Dev: /api is proxied to the FastAPI backend so the UI works from any host.
// Production (GitHub Pages): set VITE_API_BASE_URL to the backend origin
// and VITE_BASE=/sonam-ai/ for a project-pages site.
export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, ".", "");
  return {
    plugins: [react(), tailwindcss()],
    base: env.VITE_BASE || "/",
    server: {
      host: "0.0.0.0",
      port: 5173,
      allowedHosts: true,
      proxy: {
        "/api": { target: "http://127.0.0.1:8000", changeOrigin: true },
      },
    },
    preview: { host: "0.0.0.0", port: 5173, allowedHosts: true },
  };
});

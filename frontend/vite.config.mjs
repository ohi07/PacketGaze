import { defineConfig } from "vite";
const target = process.env.API || "http://127.0.0.1:8000";
export default defineConfig({
  server: {
    proxy: {
      "/ws": { target, ws: true },
      "/threshold": { target, changeOrigin: false },
      "/health": target,
      "/timeline": target,
      "/profiles": target,
      "/report/": target,
      "/alerts": target,
      "/analytics": target,
      "/session": target,
    },
  },
});

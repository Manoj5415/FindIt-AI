import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [react()],
  base: '/FindIt-AI/',
  server: { port: 5173, host: true },
});

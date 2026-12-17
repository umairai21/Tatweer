import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  // Inlined files become data: addresses, which the security policy in vercel.json blocks.
  build: { assetsInlineLimit: 0 },
});

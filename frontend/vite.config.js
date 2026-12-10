import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  // Load VITE_* variables from the project root .env file
  envDir: "..",
  server: {
    port: 5173,
  },
});

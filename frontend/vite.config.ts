import path from "node:path"
import tailwindcss from "@tailwindcss/vite"
import react from "@vitejs/plugin-react"
import { defineConfig } from "vite"

// `npm run dev` serves the UI on :5173 and proxies /api to the FastAPI server on :8000.
// `npm run build` writes to ../cryptobot/web/dist, which `python -m cryptobot serve` serves.
// `npm run build:vercel` writes the copy for Vercel to dist/: the same pages, fed by what the bots sent last (src/lib/snapshot.ts).
export default defineConfig(({ mode }) => ({
  plugins: [react(), tailwindcss()],
  resolve: { alias: { "@": path.resolve(__dirname, "./src") } },
  server: { proxy: { "/api": "http://127.0.0.1:8000" } },
  build: { outDir: mode === "vercel" ? "dist" : "../cryptobot/web/dist", emptyOutDir: true },
}))

import fs from "node:fs"
import path from "node:path"
import tailwindcss from "@tailwindcss/vite"
import react from "@vitejs/plugin-react"
import { defineConfig, type Plugin } from "vite"

import { memory } from "./server/store.ts"
import { votes } from "./server/votes.ts"

// `npm run dev` serves the UI on :5173 and proxies /api to the FastAPI server on :8000.
// `npm run build` writes to ../cryptobot/web/dist, which `python -m cryptobot serve` serves.
// `npm run dev -- --mode vercel` serves the copy for Vercel with the live data of the site and votes kept in .votes.json.
// `npm run build:vercel` writes the copy for Vercel to dist/: the same pages, fed by what the bots sent last (src/lib/snapshot.ts).
function localVotes(): Plugin {
  return {
    name: "local-votes",
    configureServer(server) {
      const file = path.resolve(__dirname, ".votes.json")
      const data = fs.existsSync(file) ? JSON.parse(fs.readFileSync(file, "utf8")) : {}
      const store = memory(data, () => fs.writeFileSync(file, JSON.stringify(data)))
      server.middlewares.use("/api/tahmin", async (req, res) => {
        const chunks: Buffer[] = []
        for await (const c of req) chunks.push(c)
        const headers = { "x-player": String(req.headers["x-player"] ?? ""), "x-real-ip": req.socket.remoteAddress ?? "" }
        const body = req.method === "POST" ? Buffer.concat(chunks) : undefined
        const r = await votes(new Request("http://local/api/tahmin" + (req.url ?? "").replace(/^\//, ""), { method: req.method, headers, body }), store, "local")
        res.writeHead(r.status, Object.fromEntries(r.headers)).end(await r.text())
      })
    },
  }
}

export default defineConfig(({ mode, command }) => ({
  // the chart of the day is shown only where its votes can be kept: with a Redis connected to the Vercel project, and here during work on it
  define: { __VOTES__: mode === "vercel" && (command === "serve" || !!(process.env.KV_REST_API_URL ?? process.env.UPSTASH_REDIS_REST_URL)) },
  plugins: [react(), tailwindcss(), ...(mode === "vercel" ? [localVotes()] : [])],
  resolve: { alias: { "@": path.resolve(__dirname, "./src") } },
  server: { proxy: { [mode === "vercel" ? "/veri" : "/api"]: { target: mode === "vercel" ? "https://kriptosinyal.vercel.app" : "http://127.0.0.1:8000", changeOrigin: mode === "vercel" } } },
  build: { outDir: mode === "vercel" ? "dist" : "../cryptobot/web/dist", emptyOutDir: true },
}))

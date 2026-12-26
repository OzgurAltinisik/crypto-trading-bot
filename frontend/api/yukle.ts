// The only server code of the copy on Vercel: the bots hand in what the pages show (cryptobot/publish.py). Nobody else may write.
import { timingSafeEqual } from "node:crypto"
import { gunzipSync } from "node:zlib"

import { put } from "@vercel/blob"

const FILES = ["durum", "grafik"]
const answer = (status: number, detail: string) => Response.json({ detail }, { status, headers: { "cache-control": "no-store" } })

export async function POST(req: Request): Promise<Response> {
  const key = Buffer.from(process.env.SITE_KEY ?? "")
  const given = Buffer.from(req.headers.get("x-anahtar") ?? "")
  if (key.length < 32) return answer(503, "SITE_KEY ayarlanmamış")
  if (given.length !== key.length || !timingSafeEqual(given, key)) return answer(401, "Yetkisiz")
  const file = new URL(req.url).searchParams.get("dosya") ?? ""
  if (!FILES.includes(file)) return answer(404, "Böyle bir dosya yok")
  let text: string
  try {
    text = gunzipSync(Buffer.from(await req.arrayBuffer()), { maxOutputLength: 10_000_000 }).toString("utf8")
    if (typeof JSON.parse(text).saved !== "string") throw new Error("saved")
  } catch {
    return answer(422, "Dosya okunamadı")
  }
  await put(`veri/${file}.json`, text, { access: "public", contentType: "application/json", addRandomSuffix: false, allowOverwrite: true, cacheControlMaxAge: 60 })
  return answer(200, "tamam")
}

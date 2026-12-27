import { upstash } from "../server/store.js"
import { votes } from "../server/votes.js"

const { store, secret } = upstash(process.env)
const space = process.env.VERCEL_ENV === "production" ? "t" : "preview"
export const GET = (req: Request) => votes(req, store, secret, Date.now(), space)
export const POST = GET

import { upstash } from "../server/store.js"
import { votes } from "../server/votes.js"

const { store, secret } = upstash(process.env)
export const GET = (req: Request) => votes(req, store, secret)
export const POST = GET

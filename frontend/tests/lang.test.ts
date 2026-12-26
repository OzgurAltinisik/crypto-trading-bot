import assert from "node:assert/strict"
import { test } from "node:test"

// the module looks at the page once when it loads
Object.assign(globalThis, { location: new URL("https://site.test/?lang=xx"), localStorage: { getItem: () => null, setItem: () => {} } })
const { pickLang } = await import("../src/lib/lang.ts")

test("Turkish browsers get Turkish, all others English", () => {
  assert.equal(pickLang(null, null, ["tr-TR", "en-US"]), "tr")
  assert.equal(pickLang(null, null, ["tr"]), "tr")
  assert.equal(pickLang(null, null, ["en-US", "tr-TR"]), "en")
  assert.equal(pickLang(null, null, ["de-DE"]), "en")
  assert.equal(pickLang(null, null, []), "en")
})

test("the visitor's choice beats the browser in both directions, a link beats both", () => {
  assert.equal(pickLang(null, "en", ["tr-TR"]), "en")
  assert.equal(pickLang(null, "tr", ["en-US"]), "tr")
  assert.equal(pickLang("en", "tr", ["tr-TR"]), "en")
  assert.equal(pickLang("xx", "yy", ["tr-TR"]), "tr") // nonsense is ignored
})

/** Which language the site speaks: the link's (?lang=en), else the visitor's own choice, else Turkish for Turkish browsers and English for all others. */
export type Lang = "tr" | "en"

const KEY = "lang"
const known = (v: string | null | undefined): Lang | null => (v === "tr" || v === "en" ? v : null)

export function pickLang(link: string | null, saved: string | null, browser: readonly string[]): Lang {
  return known(link) ?? known(saved) ?? (/^tr\b/i.test(browser[0] ?? "") ? "tr" : "en")
}

// storage can be blocked by the browser; the site then simply forgets the choice
function saved(): string | null {
  try {
    return localStorage.getItem(KEY)
  } catch {
    return null
  }
}
function save(l: Lang) {
  try {
    localStorage.setItem(KEY, l)
  } catch {
    /* see above */
  }
}

const fromLink = known(new URLSearchParams(location.search).get("lang"))
export const lang: Lang = pickLang(fromLink, saved(), navigator.languages?.length ? navigator.languages : [navigator.language])
if (fromLink) save(fromLink) // the other pages follow the link's language

/** All texts are chosen once at the start, so a switch loads the page again, at the same bot. */
export function switchLang(to: Lang) {
  save(to)
  const url = new URL(location.href)
  url.searchParams.delete("lang")
  if (url.href === location.href) location.reload()
  else location.replace(url)
}

export const locale = lang === "tr" ? "tr-TR" : "en-GB"

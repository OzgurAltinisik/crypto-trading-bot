import React from "react"
import ReactDOM from "react-dom/client"

import App from "@/App"
import { ExamsPage } from "@/exams"
import "@/index.css"
import { lang } from "@/lib/lang"
import { t } from "@/lib/text"
import { ManagePage, PrivacyPage } from "@/pages"

// tiny router: the server returns index.html for these paths
const path = location.pathname.replace(/\/+$/, "")
const Page = path === "/abonelik" ? ManagePage : path === "/gizlilik" ? PrivacyPage : path === "/sinav" ? ExamsPage : App

document.documentElement.lang = lang
document.title = t.title

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <Page />
  </React.StrictMode>,
)

import React from "react"
import ReactDOM from "react-dom/client"

import App from "@/App"
import { ExamsPage } from "@/exams"
import { ForecastPage } from "@/forecast"
import "@/index.css"
import { DAILY } from "@/lib/api"
import { lang } from "@/lib/lang"
import { t } from "@/lib/text"
import { ManagePage, PrivacyPage } from "@/pages"

const PracticePage = React.lazy(() => import("@/practice").then((m) => ({ default: m.PracticePage }))) // brings its own chart library

// tiny router: the server returns index.html for these paths
const path = location.pathname.replace(/\/+$/, "")
const Page = path === "/abonelik" ? ManagePage : path === "/gizlilik" ? PrivacyPage : path === "/sinav" ? ExamsPage : path === "/alistirma" ? PracticePage : DAILY && path === "/tahmin" ? ForecastPage : App

document.documentElement.lang = lang
document.title = t.title

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <React.Suspense fallback={null}>
      <Page />
    </React.Suspense>
  </React.StrictMode>,
)

import { createContext, useContext } from "react"

import en from "../../messages/en.json"
import vi from "../../messages/vi.json"
import { inVietnamese } from "@/i18n/log"

type Language = "en" | "vi"
type Messages = typeof en

const same = (text: string) => text

export function textFor(chosen: string) {
  const language: Language =
    chosen === "en" || chosen === "vi"
      ? chosen
      : navigator.language.startsWith("vi")
        ? "vi"
        : "en"
  const messages: Messages = { en, vi }[language]
  return {
    language,
    locale: { en: "en-GB", vi: "vi-VN" }[language],
    log: language === "vi" ? inVietnamese : same,
    t: (key: keyof Messages, values: Record<string, string | number> = {}) =>
      messages[key].replace(/\{(\w+)\}/g, (_, name) => String(values[name])),
  }
}

export const TextContext = createContext(textFor("en"))

export const useText = () => useContext(TextContext)

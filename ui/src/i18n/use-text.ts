import { createContext, useContext } from "react"

import { en, vi, type Messages } from "@/i18n/messages"
import { inVietnamese } from "@/i18n/log"

export type Language = "en" | "vi"

const same = (text: string) => text

export function textFor(chosen: string) {
  const language: Language =
    chosen === "en" || chosen === "vi"
      ? chosen
      : navigator.language.startsWith("vi")
        ? "vi"
        : "en"
  const messages = { en, vi }[language]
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

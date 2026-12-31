import { hasLocale } from "use-intl"

import en from "../../messages/en.json"
import vi from "../../messages/vi.json"

const LOCALES = ["en", "vi"] as const

export type Locale = (typeof LOCALES)[number]

export const MESSAGES: Record<Locale, typeof en> = { en, vi }

export function resolveLocale(chosen: string): Locale {
  if (hasLocale(LOCALES, chosen)) return chosen
  return navigator.language.startsWith("vi") ? "vi" : "en"
}

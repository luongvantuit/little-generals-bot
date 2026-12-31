import { useTranslations } from "use-intl"

import type { Message, Value } from "@/lib/bridge"

export function useSay() {
  const t = useTranslations()
  type Key = Parameters<typeof t>[0]

  const spell = (value: Value): string => {
    if (Array.isArray(value)) return value.map(spell).join(", ")
    return typeof value === "object" ? say(value) : String(value)
  }
  const say = ({ code, values }: Message): string => {
    if (!t.has(code as Key)) return code
    const spelled = Object.entries(values).map(([k, v]) => [k, spell(v)])
    return t(code as Key, Object.fromEntries(spelled))
  }
  return say
}

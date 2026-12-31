import { useEffect } from "react"
import { IntlProvider } from "use-intl"

import { AppSkeleton } from "@/components/feedback/app-skeleton"
import { BotLayout } from "@/components/layout/bot-layout"
import { useBot } from "@/hooks/use-bot"
import { FORMATS } from "@/i18n/formats"
import { MESSAGES, resolveLocale } from "@/i18n/locale"
import { ask } from "@/lib/bridge"

const { timeZone } = Intl.DateTimeFormat().resolvedOptions()

function App() {
  const { state, ...bot } = useBot()
  const locale = resolveLocale(state?.settings.language ?? "")
  const ready = state !== undefined

  useEffect(() => {
    if (!ready) return
    document.documentElement.lang = locale
    void ask((bridge) => bridge.speak(locale))
  }, [ready, locale])

  return (
    <IntlProvider
      locale={locale}
      messages={MESSAGES[locale]}
      formats={FORMATS}
      timeZone={timeZone}
    >
      {state ? (
        <BotLayout state={state} {...bot} />
      ) : (
        <AppSkeleton problem={bot.problem} />
      )}
    </IntlProvider>
  )
}

export { App }

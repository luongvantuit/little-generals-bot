import { RollingText } from "@/components/general/rolling-text"
import { useNow } from "@/hooks/use-now"
import { useText } from "@/i18n/use-text"

function countdown(milliseconds: number) {
  const seconds = Math.max(0, Math.floor(milliseconds / 1000))
  const days = Math.floor(seconds / 86400)
  const clock = [
    Math.floor(seconds / 3600) % 24,
    Math.floor(seconds / 60) % 60,
    seconds % 60,
  ]
    .map((value) => String(value).padStart(2, "0"))
    .join(":")
  return { days, clock }
}

function Opening({ title, at }: { title: string; at?: string }) {
  const now = useNow()
  const { t, locale } = useText()
  const left = at ? countdown(new Date(at).getTime() - now) : undefined
  const when = new Intl.DateTimeFormat(locale, {
    weekday: "long",
    day: "numeric",
    month: "long",
    hour: "2-digit",
    minute: "2-digit",
  })

  return (
    <div data-slot="opening" className="flex items-start justify-between gap-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">{title}</h1>
        {at && (
          <p className="mt-1 text-sm text-muted-foreground first-letter:uppercase">
            {when.format(new Date(at))}
          </p>
        )}
      </div>
      {left && (
        <p className="text-2xl font-semibold tracking-tight tabular-nums">
          <RollingText
            text={
              left.days
                ? `${t("days", { n: left.days })} ${left.clock}`
                : left.clock
            }
          />
        </p>
      )}
    </div>
  )
}

export { Opening }

import { useNow, useTranslations } from "use-intl"

const MINUTE = 60
const HOUR = 60 * MINUTE
const DAY = 24 * HOUR

function Countdown({ to }: { to: string }) {
  const t = useTranslations("mode")
  const now = useNow({ updateInterval: 1000 })
  const left = Math.max(
    0,
    Math.floor((new Date(to).getTime() - now.getTime()) / 1000)
  )
  const parts = [
    { unit: t("days"), value: Math.floor(left / DAY) },
    { unit: t("hours"), value: Math.floor((left % DAY) / HOUR) },
    { unit: t("minutes"), value: Math.floor((left % HOUR) / MINUTE) },
    { unit: t("seconds"), value: left % MINUTE },
  ]
  const shown = parts[0].value ? parts : parts.slice(1)

  return (
    <div
      data-slot="countdown"
      role="timer"
      aria-label={shown.map(({ unit, value }) => `${value} ${unit}`).join(" ")}
      className="flex gap-1.5"
    >
      {shown.map(({ unit, value }) => (
        <span
          key={unit}
          data-slot="countdown-part"
          aria-hidden
          className="grid w-13 justify-items-center overflow-hidden rounded-lg bg-sea/75 py-1.5 ring-1 ring-foreground/15"
        >
          <span
            key={value}
            className="animate-rise text-xl leading-6 font-extrabold tabular-nums motion-reduce:animate-none"
          >
            {String(value).padStart(2, "0")}
          </span>
          <span className="text-[11px] leading-4 text-muted-foreground">
            {unit}
          </span>
        </span>
      ))}
    </div>
  )
}

export { Countdown }

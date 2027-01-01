import { useNow, useTranslations } from "use-intl"

import { RollingText } from "@/components/general/rolling-text"

const MINUTE = 60
const HOUR = 60 * MINUTE
const DAY = 24 * HOUR

const padded = (value: number) => String(value).padStart(2, "0")

function Countdown({ to }: { to: string }) {
  const t = useTranslations("mode")
  const now = useNow({ updateInterval: 1000 })
  const left = Math.max(
    0,
    Math.floor((new Date(to).getTime() - now.getTime()) / 1000)
  )
  const days = Math.floor(left / DAY)
  const clock = [
    Math.floor((left % DAY) / HOUR),
    Math.floor((left % HOUR) / MINUTE),
    left % MINUTE,
  ]
    .map(padded)
    .join(":")

  return (
    <p
      data-slot="countdown"
      className="text-2xl font-semibold tracking-tight tabular-nums"
    >
      <RollingText text={days ? `${t("days", { n: days })} ${clock}` : clock} />
    </p>
  )
}

export { Countdown }

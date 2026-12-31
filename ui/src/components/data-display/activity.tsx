import { useEffect, useRef } from "react"

import { useText } from "@/i18n/use-text"
import type { Entry } from "@/lib/activity"
import { cn } from "@/lib/utils"

function Activity({ entries }: { entries: Entry[] }) {
  const { t, log } = useText()
  const box = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const { current } = box
    if (current) current.scrollTop = current.scrollHeight
  }, [entries.length])

  return (
    <div
      data-slot="activity"
      ref={box}
      role="log"
      aria-label={t("activity")}
      className="min-h-0 flex-1 overflow-y-auto px-6 select-text"
    >
      {entries.length === 0 && (
        <p className="py-4 text-sm text-muted-foreground">{t("empty")}</p>
      )}
      {entries.map(({ day, time, text, failed }, index) => (
        <p
          key={`${day} ${time} ${index}`}
          className="grid animate-rise grid-cols-[4.5rem_minmax(0,1fr)] border-b py-2.5 text-sm last:border-b-0 motion-reduce:animate-none"
        >
          <time
            title={day}
            className="text-xs leading-5 text-muted-foreground tabular-nums"
          >
            {time}
          </time>
          <span className={cn("wrap-anywhere", failed && "text-destructive")}>
            {log(text)}
          </span>
        </p>
      ))}
    </div>
  )
}

export { Activity }

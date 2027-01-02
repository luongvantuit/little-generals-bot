import { useEffect, useRef } from "react"
import { useTranslations } from "use-intl"

import { ScrollArea } from "@/components/ui/scroll-area"
import { useSay } from "@/hooks/use-say"
import { isFailure } from "@/lib/activity"
import type { Entry } from "@/lib/bridge"
import { cn } from "@/lib/utils"

function Activity({ entries }: { entries: Entry[] }) {
  const t = useTranslations("activity")
  const say = useSay()
  const box = useRef<HTMLDivElement>(null)

  useEffect(() => {
    box.current?.scrollIntoView({ block: "end" })
  }, [entries.length])

  return (
    <ScrollArea
      data-slot="activity"
      role="log"
      aria-label={t("title")}
      className="min-h-0 flex-1 select-text"
    >
      <div ref={box} className="px-6">
        {entries.length === 0 && (
          <p className="py-4 text-sm text-muted-foreground">{t("empty")}</p>
        )}
        {entries.map((entry, index) => (
          <p
            key={`${entry.day} ${entry.time} ${index}`}
            className="grid animate-rise grid-cols-[4.5rem_minmax(0,1fr)] border-b py-2.5 text-sm last:border-b-0 motion-reduce:animate-none"
          >
            <time
              title={entry.day}
              className="text-xs leading-5 text-muted-foreground tabular-nums"
            >
              {entry.time}
            </time>
            <span
              className={cn(
                "wrap-anywhere",
                isFailure(entry) && "text-destructive"
              )}
            >
              {say(entry.message)}
            </span>
          </p>
        ))}
      </div>
    </ScrollArea>
  )
}

export { Activity }

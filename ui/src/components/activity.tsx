import { motion } from "motion/react"
import { useEffect, useRef } from "react"

import { useText } from "@/i18n/use-text"
import type { Entry } from "@/lib/activity"
import { cn } from "@/lib/utils"

export function Activity({ entries }: { entries: Entry[] }) {
  const { t, log } = useText()
  const box = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const { current } = box
    if (current) current.scrollTop = current.scrollHeight
  }, [entries.length])

  return (
    <div
      ref={box}
      role="log"
      aria-label={t("activity")}
      className="min-h-0 flex-1 overflow-y-auto px-6 select-text"
    >
      {entries.length === 0 && (
        <p className="py-4 text-sm text-muted-foreground">{t("empty")}</p>
      )}
      {entries.map(({ day, time, text, failed }, index) => (
        <motion.p
          key={`${day} ${time} ${index}`}
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{
            duration: 0.35,
            delay: Math.max(0, 8 - (entries.length - index)) * 0.03,
            ease: [0.2, 0.8, 0.1, 1],
          }}
          className="grid grid-cols-[4.5rem_minmax(0,1fr)] border-b py-2.5 text-sm last:border-b-0"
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
        </motion.p>
      ))}
    </div>
  )
}

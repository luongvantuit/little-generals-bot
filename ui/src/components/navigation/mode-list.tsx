import { AnimatePresence, motion } from "motion/react"

import { Checkbox } from "@/components/ui/checkbox"
import { useText } from "@/i18n/use-text"
import type { Mode, State } from "@/lib/bridge"
import { cn } from "@/lib/utils"

type Props = {
  state: State
  mode: Mode
  next?: number
  onMode: (mode: Mode) => void
  onChapters: (chapters: number[]) => void
}

function ModeList({ state, mode, next, onMode, onChapters }: Props) {
  const { t, locale } = useText()
  const { chapters } = state.settings
  const day = new Intl.DateTimeFormat(locale, {
    day: "2-digit",
    month: "2-digit",
  })
  const toggle = (chapter: number, chosen: boolean) =>
    onChapters(
      chosen
        ? [...chapters, chapter]
        : chapters.filter((other) => other !== chapter)
    )

  return (
    <nav
      data-slot="mode-list"
      aria-label={t("modes")}
      className="border-b border-sidebar-border py-2"
    >
      {(["sea", "hero"] as const).map((item) => (
        <div key={item}>
          <button
            type="button"
            aria-current={item === mode ? "page" : undefined}
            onClick={() => onMode(item)}
            className="relative flex h-10 w-full items-center px-4 text-left text-sm outline-none hover:bg-accent focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-inset"
          >
            {item === mode && (
              <motion.span
                layoutId="mode"
                className="absolute inset-0 border-l-2 border-brand bg-wash"
                transition={{ duration: 0.3, ease: [0.2, 0.8, 0.1, 1] }}
              />
            )}
            <span className={cn("relative", item === mode && "font-semibold")}>
              {t(item)}
            </span>
          </button>
          <AnimatePresence initial={false}>
            {item === "sea" && mode === "sea" && (
              <motion.ul
                initial={{ height: 0, opacity: 0 }}
                animate={{ height: "auto", opacity: 1 }}
                exit={{ height: 0, opacity: 0 }}
                transition={{ duration: 0.3, ease: [0.2, 0.8, 0.1, 1] }}
                className="overflow-hidden"
              >
                {state.openings.map(({ chapter, at }) => (
                  <li key={chapter}>
                    <label
                      className={cn(
                        "flex h-9 cursor-pointer items-center gap-3 pr-4 pl-6 text-sm text-muted-foreground hover:text-foreground",
                        chapter === next && "text-foreground"
                      )}
                    >
                      <Checkbox
                        className="bg-background dark:bg-transparent"
                        checked={chapters.includes(chapter)}
                        onCheckedChange={(chosen) =>
                          toggle(chapter, chosen === true)
                        }
                      />
                      {t("chapter", { n: chapter })}
                      <span className="ml-auto text-xs tabular-nums">
                        {day.format(new Date(at))}
                      </span>
                    </label>
                  </li>
                ))}
              </motion.ul>
            )}
          </AnimatePresence>
        </div>
      ))}
    </nav>
  )
}

export { ModeList }

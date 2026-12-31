import { MotionConfig } from "motion/react"
import { useEffect, useMemo, useState } from "react"

import { Activity } from "@/components/data-display/activity"
import { AppSkeleton } from "@/components/feedback/app-skeleton"
import { CurrentField } from "@/components/general/current-field"
import { EmulatorPicker } from "@/components/data-entry/emulator-picker"
import { ModeList } from "@/components/navigation/mode-list"
import { Opening } from "@/components/data-display/opening"
import { PillButton } from "@/components/general/pill-button"
import { RunControls } from "@/components/data-entry/run-controls"
import {
  Section,
  SectionHeader,
  SectionTitle,
} from "@/components/layout/section"
import { SettingsDialog } from "@/components/data-entry/settings-dialog"
import { WorkBar } from "@/components/feedback/work-bar"
import { Button } from "@/components/ui/button"
import { RefreshCWIcon } from "@/components/ui/refresh-cw"
import { useBot } from "@/hooks/use-bot"
import { useIconMotion } from "@/hooks/use-icon-motion"
import { TextContext, textFor } from "@/i18n/use-text"
import { readLog } from "@/lib/activity"
import { ask, type Emulator, type Mode, type Settings } from "@/lib/bridge"

const WAITS = ["start", "stop", "automatic", "move"]
const STARTS = { sea: "07:50", hero: "09:55" }

function App() {
  const { state, problem, busy, act, dismiss } = useBot()
  const [emulators, setEmulators] = useState<Emulator[]>([])
  const [mode, setMode] = useState<Mode>("sea")
  const [refreshIcon, refreshControl] = useIconMotion()
  const chosen = state?.settings.language ?? ""
  const text = useMemo(() => textFor(chosen), [chosen])
  const { t, log, language } = text
  const ready = state !== undefined

  useEffect(() => {
    if (!ready) return
    document.documentElement.lang = language
    void ask((bridge) => bridge.speak(language))
  }, [ready, language])

  if (!state) return <AppSkeleton problem={problem} />

  const save = (changes: Partial<Settings>) =>
    act("save", () => ask((bridge) => bridge.save(changes)))
  const next = state.openings
    .filter(({ chapter }) => state.settings.chapters.includes(chapter))
    .sort((a, b) => a.at.localeCompare(b.at))[0]
  const chapterTitle = next ? t("chapter", { n: next.chapter }) : t("noChapter")
  const { entries, step } = readLog(state.log)

  return (
    <TextContext value={text}>
      <MotionConfig reducedMotion="user">
        <div className="flex h-svh select-none">
          <aside
            aria-label={t("controls")}
            className="flex w-64 shrink-0 flex-col overflow-y-auto border-r border-sidebar-border bg-sidebar"
          >
            <div className="flex h-14 shrink-0 items-center gap-2.5 border-b border-sidebar-border px-4">
              <img src="./icon.png" alt="" className="size-7 rounded-md" />
              <span className="text-sm font-semibold">{t("name")}</span>
            </div>
            <ModeList
              state={state}
              mode={mode}
              next={next?.chapter}
              onMode={setMode}
              onChapters={(chapters) => save({ chapters })}
            />
            <Section>
              <SectionHeader>
                <SectionTitle>{t("emulator")}</SectionTitle>
                <Button
                  variant="ghost"
                  size="icon"
                  className="rounded-[6px] text-muted-foreground hover:bg-accent"
                  aria-label={t("detect")}
                  title={t("detect")}
                  disabled={busy === "detect"}
                  onClick={() =>
                    act("detect", async () =>
                      setEmulators(await ask((bridge) => bridge.detect()))
                    )
                  }
                  {...refreshControl}
                >
                  <RefreshCWIcon ref={refreshIcon} size={16} />
                </Button>
              </SectionHeader>
              <EmulatorPicker
                state={state}
                mode={mode}
                emulators={emulators}
                detecting={busy === "detect"}
                onChoose={(serial) => save({ serial })}
              />
            </Section>
            <div className="mt-auto border-t border-sidebar-border">
              <SettingsDialog
                state={state}
                problem={problem}
                onSave={save}
                onMove={(folder) =>
                  act("move", () => ask((bridge) => bridge.move(folder)))
                }
                onUninstall={(data) =>
                  act("uninstall", () =>
                    ask((bridge) => bridge.uninstall(data))
                  )
                }
              />
            </div>
          </aside>
          <main className="flex min-w-0 flex-1 flex-col">
            <header className="relative overflow-hidden border-b">
              <CurrentField active={state.running} />
              <WorkBar active={state.running || WAITS.includes(busy)} />
              <div className="relative grid gap-6 px-6 pt-5 pb-4">
                <Opening
                  title={mode === "sea" ? chapterTitle : t("hero")}
                  at={mode === "sea" ? next?.at : state.hero_at}
                />
                <RunControls
                  running={state.running}
                  busy={busy}
                  step={step}
                  automatic={state.automatic.includes(mode)}
                  time={STARTS[mode]}
                  onStart={() =>
                    act("start", () => ask((bridge) => bridge.start(mode)))
                  }
                  onStop={() =>
                    act("stop", () => ask((bridge) => bridge.stop()))
                  }
                  onAutomatic={(enabled) =>
                    act("automatic", () =>
                      ask((bridge) => bridge.automatic(mode, enabled))
                    )
                  }
                />
              </div>
            </header>
            {(problem || state.data_folder_lost) && (
              <div
                role="alert"
                className="flex items-center justify-between gap-4 border-b bg-held-mark/15 px-6 py-2 text-sm text-held"
              >
                <span className="wrap-anywhere select-text">
                  {problem
                    ? log(problem)
                    : t("folderLost", { folder: state.data_folder_lost })}
                </span>
                {problem && (
                  <PillButton look="line" small onClick={dismiss}>
                    {t("dismiss")}
                  </PillButton>
                )}
              </div>
            )}
            <Activity entries={entries} />
          </main>
        </div>
      </MotionConfig>
    </TextContext>
  )
}

export { App }

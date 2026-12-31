import { MotionConfig } from "motion/react"
import { useEffect, useMemo, useState } from "react"

import { Activity } from "@/components/activity"
import { CurrentField } from "@/components/current-field"
import { EmulatorPicker } from "@/components/emulator-picker"
import { ModeList } from "@/components/mode-list"
import { Opening } from "@/components/opening"
import { RunControls } from "@/components/run-controls"
import { Section } from "@/components/section"
import { SettingsDialog } from "@/components/settings-dialog"
import { Button } from "@/components/ui/button"
import { RefreshCWIcon } from "@/components/ui/refresh-cw"
import { Spinner } from "@/components/ui/spinner"
import { useBot } from "@/hooks/use-bot"
import { useIconMotion } from "@/hooks/use-icon-motion"
import { TextContext, textFor } from "@/i18n/use-text"
import { readLog } from "@/lib/activity"
import { ask, type Emulator, type Mode, type Settings } from "@/lib/bridge"

const STARTS = { sea: "07:50", hero: "09:55" }

export function App() {
  const { state, problem, busy, act, dismiss } = useBot()
  const [emulators, setEmulators] = useState<Emulator[]>([])
  const [mode, setMode] = useState<Mode>("sea")
  const [refreshIcon, refreshControl] = useIconMotion()
  const chosen = state?.settings.language ?? ""
  const text = useMemo(() => textFor(chosen), [chosen])
  const { t, log, language } = text

  useEffect(() => {
    document.documentElement.lang = language
  }, [language])

  if (!state) {
    return (
      <main className="grid h-svh place-content-center text-sm">
        {problem || <Spinner />}
      </main>
    )
  }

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
          <aside className="flex w-64 shrink-0 flex-col overflow-y-auto border-r border-sidebar-border bg-sidebar">
            <div className="flex h-14 shrink-0 items-center gap-2.5 border-b border-sidebar-border px-4">
              <img src="./icon.png" alt="" className="size-7 rounded-md" />
              <span className="text-sm font-semibold">Little Generals Bot</span>
            </div>
            <ModeList
              state={state}
              mode={mode}
              next={next?.chapter}
              onMode={setMode}
              onChapters={(chapters) => save({ chapters })}
            />
            <Section
              title={t("emulator")}
              action={
                <Button
                  variant="ghost"
                  size="icon-sm"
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
                  {busy === "detect" ? (
                    <Spinner />
                  ) : (
                    <RefreshCWIcon ref={refreshIcon} size={14} />
                  )}
                </Button>
              }
            >
              <EmulatorPicker
                state={state}
                mode={mode}
                emulators={emulators}
                onChoose={(serial) => save({ serial })}
              />
            </Section>
            <div className="mt-auto p-2">
              <SettingsDialog
                state={state}
                problem={problem}
                onSave={save}
                onMove={(folder) =>
                  act("move", () => ask((bridge) => bridge.move(folder)))
                }
              />
            </div>
          </aside>
          <main className="flex min-w-0 flex-1 flex-col">
            <header className="relative overflow-hidden border-b">
              <CurrentField active={state.running} />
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
                  onStart={(task) =>
                    act("start", () =>
                      ask((bridge) => bridge.start(task, mode))
                    )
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
                className="flex items-center justify-between gap-4 border-b border-l-2 border-l-destructive px-6 py-2 text-sm"
              >
                <span className="wrap-anywhere select-text">
                  {problem
                    ? log(problem)
                    : t("folderLost", { folder: state.data_folder_lost })}
                </span>
                {problem && (
                  <Button variant="ghost" size="sm" onClick={dismiss}>
                    {t("dismiss")}
                  </Button>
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

export default App

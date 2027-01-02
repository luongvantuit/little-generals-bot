import { MotionConfig } from "motion/react"
import { useState } from "react"
import { useTranslations } from "use-intl"

import { Activity } from "@/components/data-display/activity"
import { SeaField } from "@/components/general/sea-field"
import { EmulatorPicker } from "@/components/data-entry/emulator-picker"
import { ErrandList } from "@/components/data-entry/errand-list"
import { TowerList } from "@/components/data-entry/tower-list"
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
import { AdbAlert } from "@/components/feedback/adb-alert"
import { UpdateAlert } from "@/components/feedback/update-alert"
import { PhoneGuide } from "@/components/data-display/phone-guide"
import { WorkBar } from "@/components/feedback/work-bar"
import { Button } from "@/components/ui/button"
import { ScrollArea } from "@/components/ui/scroll-area"
import { RefreshCWIcon } from "@/components/ui/refresh-cw"
import type { useBot } from "@/hooks/use-bot"
import { useIconMotion } from "@/hooks/use-icon-motion"
import { useSay } from "@/hooks/use-say"
import { readLog } from "@/lib/activity"
import {
  ask,
  type Emulator,
  type Mode,
  type Settings,
  type State,
  CLIMBS,
  ERRANDS,
} from "@/lib/bridge"
import { costOfAll } from "@/lib/turns"

const WAITS = ["start", "stop", "automatic", "move", "adb", "wireless"]
const STARTS = {
  sea: "07:50",
  hero: "09:55",
  daily: undefined,
  towers: undefined,
}

type Props = Omit<ReturnType<typeof useBot>, "state"> & { state: State }

function BotLayout({ state, problem, busy, act, dismiss }: Props) {
  const t = useTranslations()
  const say = useSay()
  const [emulators, setEmulators] = useState<Emulator[]>([])
  const [mode, setMode] = useState<Mode>("sea")
  const [refreshIcon, refreshControl] = useIconMotion()

  const detect = () =>
    act("detect", async () =>
      setEmulators(await ask((bridge) => bridge.detect()))
    )
  const save = (changes: Partial<Settings>) =>
    act("save", () => ask((bridge) => bridge.save(changes)))
  const next = state.openings
    .filter(({ chapter }) => state.settings.chapters.includes(chapter))
    .sort((a, b) => a.at.localeCompare(b.at))[0]
  const chapterTitle = next
    ? t("mode.chapter", { n: next.chapter })
    : t("mode.noChapter")
  const goal = {
    chosen: state.settings.errands.length,
    all: ERRANDS.length,
    cost: costOfAll(state),
  }
  const buysDungeons =
    state.settings.buy_dungeons && state.settings.errands.includes("dungeon")
  const headers = {
    sea: { title: chapterTitle, at: next?.at, action: t("run.fight") },
    hero: {
      title: t("mode.hero"),
      at: state.hero_at,
      action: t("run.fight"),
    },
    daily: {
      title: t("mode.daily"),
      note: buysDungeons ? t("daily.goalMore", goal) : t("daily.goal", goal),
      action: t("daily.start"),
    },
    towers: {
      title: t("mode.towers"),
      note: t("towers.goal", {
        chosen: state.settings.climbs.length,
        all: CLIMBS.length,
      }),
      action: t("towers.start"),
    },
  }
  const { action, ...header } = headers[mode]
  const chosen = {
    daily: state.settings.errands,
    towers: state.settings.climbs,
  }
  const startable = mode === "sea" || mode === "hero" || chosen[mode].length > 0
  const startsAt = STARTS[mode]
  const { entries, step } = readLog(state.log)

  return (
    <MotionConfig reducedMotion="user">
      <div className="flex h-svh select-none">
        <aside
          aria-label={t("app.controls")}
          className="flex w-64 shrink-0 flex-col border-r border-sidebar-border bg-sidebar"
        >
          <div className="flex h-14 shrink-0 items-center gap-2.5 border-b border-sidebar-border px-4">
            <img src="./icon.png" alt="" className="size-7 rounded-md" />
            <span className="text-sm font-semibold">{t("app.name")}</span>
          </div>
          <ScrollArea className="min-h-0 flex-1">
            <ModeList
              state={state}
              mode={mode}
              next={next?.chapter}
              onMode={setMode}
              onChapters={(chapters) => save({ chapters })}
            />
            <Section>
              <SectionHeader>
                <SectionTitle>{t("emulator.title")}</SectionTitle>
                <Button
                  variant="ghost"
                  size="icon"
                  className="rounded-[6px] text-muted-foreground hover:bg-accent"
                  aria-label={t("emulator.detect")}
                  title={t("emulator.detect")}
                  disabled={busy === "detect"}
                  onClick={detect}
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
                switching={busy === "wireless"}
                onChoose={(serial) => save({ serial })}
                onWireless={() =>
                  act("wireless", () => ask((bridge) => bridge.go_wireless()))
                }
              />
              <PhoneGuide onDetect={detect} />
            </Section>
          </ScrollArea>
          <div className="shrink-0 border-t border-sidebar-border">
            <SettingsDialog
              state={state}
              problem={problem}
              onSave={save}
              onMove={(folder) =>
                act("move", () => ask((bridge) => bridge.move(folder)))
              }
              onUninstall={(data) =>
                act("uninstall", () => ask((bridge) => bridge.uninstall(data)))
              }
            />
          </div>
        </aside>
        <main className="flex min-w-0 flex-1 flex-col">
          <header className="relative overflow-hidden border-b">
            <SeaField active={state.running} />
            <WorkBar active={state.running || WAITS.includes(busy)} />
            <div className="relative grid gap-6 px-6 pt-5 pb-4">
              <Opening {...header} />
              <RunControls
                running={state.running}
                busy={busy}
                step={step}
                action={action}
                startable={startable}
                automatic={
                  startsAt
                    ? {
                        on: state.automatic.includes(mode),
                        time: startsAt,
                      }
                    : undefined
                }
                onStart={() =>
                  act("start", () => ask((bridge) => bridge.start(mode)))
                }
                onStop={() => act("stop", () => ask((bridge) => bridge.stop()))}
                onAutomatic={(enabled) =>
                  act("automatic", () =>
                    ask((bridge) => bridge.automatic(mode, enabled))
                  )
                }
              />
            </div>
          </header>
          {state.update.phase && (
            <UpdateAlert
              update={state.update}
              running={state.running}
              updating={busy === "update"}
              onUpdate={() =>
                act("update", () => ask((bridge) => bridge.update()))
              }
            />
          )}
          {!state.has_adb && (
            <AdbAlert
              installing={busy === "adb"}
              onInstall={() =>
                act("adb", () => ask((bridge) => bridge.install_adb()))
              }
            />
          )}
          {(problem || state.data_folder_lost) && (
            <div
              role="alert"
              className="flex items-center justify-between gap-4 border-b bg-held-mark/12 px-6 py-2 text-sm text-held"
            >
              <span className="wrap-anywhere select-text">
                {problem
                  ? say(problem)
                  : t("app.folderLost", { folder: state.data_folder_lost })}
              </span>
              {problem && (
                <PillButton look="line" small onClick={dismiss}>
                  {t("app.dismiss")}
                </PillButton>
              )}
            </div>
          )}
          {mode === "daily" && (
            <ErrandList
              settings={state.settings}
              turns={state.turns}
              disabled={state.running}
              onSave={save}
              onStart={(only) =>
                act("start", () => ask((bridge) => bridge.start(mode, only)))
              }
            />
          )}
          {mode === "towers" && (
            <TowerList
              settings={state.settings}
              disabled={state.running}
              onSave={save}
            />
          )}
          <Activity entries={entries} />
        </main>
      </div>
    </MotionConfig>
  )
}

export { BotLayout }

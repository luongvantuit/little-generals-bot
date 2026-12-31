import { GraduationCap, Square, Swords, TriangleAlert, X } from "lucide-react"
import { useState } from "react"

import { ActivityLog } from "@/components/activity-log"
import { EmulatorCard } from "@/components/emulator-card"
import { LastPhoto } from "@/components/last-photo"
import { ScheduleCard } from "@/components/schedule-card"
import { SettingsDialog } from "@/components/settings-dialog"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Spinner } from "@/components/ui/spinner"
import { useBot } from "@/hooks/use-bot"
import { ask, type Emulator, type Settings } from "@/lib/bridge"

export function App() {
  const { state, problem, busy, act, dismiss } = useBot()
  const [emulators, setEmulators] = useState<Emulator[]>()

  if (!state) {
    return (
      <main className="grid h-svh place-content-center">
        {problem || <Spinner />}
      </main>
    )
  }

  const save = (changes: Partial<Settings>) =>
    act("save", () => ask((bridge) => bridge.save(changes)))
  const warning =
    problem ||
    (state.data_folder_lost &&
      `The data folder ${state.data_folder_lost} is not reachable. The default folder is used until it is back.`)

  return (
    <main className="flex h-svh flex-col gap-4 p-5 select-none">
      <header className="flex items-center gap-3">
        <img src="./icon.png" alt="" className="size-10" />
        <h1 className="text-lg font-semibold">Little Generals Bot</h1>
        <Badge variant={state.running ? "default" : "secondary"}>
          {state.running ? "Running" : "Idle"}
        </Badge>
        <div className="ml-auto flex items-center gap-2">
          {state.running ? (
            <Button
              variant="destructive"
              disabled={busy === "stop"}
              onClick={() => act("stop", () => ask((bridge) => bridge.stop()))}
            >
              <Square />
              Stop
            </Button>
          ) : (
            <>
              <Button
                variant="outline"
                disabled={busy === "start"}
                onClick={() =>
                  act("start", () => ask((bridge) => bridge.start("learn")))
                }
              >
                <GraduationCap />
                Learn buttons
              </Button>
              <Button
                disabled={busy === "start"}
                onClick={() =>
                  act("start", () => ask((bridge) => bridge.start("run")))
                }
              >
                <Swords />
                Fight now
              </Button>
            </>
          )}
          <SettingsDialog
            state={state}
            problem={problem}
            onSave={save}
            onMove={(folder) =>
              act("move", () => ask((bridge) => bridge.move(folder)))
            }
          />
        </div>
      </header>
      {warning && (
        <div
          role="alert"
          className="flex items-center gap-2 rounded-lg border border-destructive/40 bg-destructive/10 px-3 py-2 text-sm"
        >
          <TriangleAlert className="size-4 shrink-0 text-destructive" />
          <span className="flex-1 select-text">{warning}</span>
          {problem && (
            <Button
              variant="ghost"
              size="icon-sm"
              aria-label="Dismiss"
              onClick={dismiss}
            >
              <X />
            </Button>
          )}
        </div>
      )}
      <div className="grid min-h-0 flex-1 grid-cols-[20.5rem_minmax(0,1fr)_17.5rem] grid-rows-[minmax(0,1fr)] gap-4">
        <div className="flex min-h-0 flex-col gap-4 overflow-y-auto p-px">
          <ScheduleCard
            state={state}
            scheduling={busy === "schedule"}
            onChapters={(chapters) => save({ chapters })}
            onSchedule={(enabled) =>
              act("schedule", () => ask((bridge) => bridge.schedule(enabled)))
            }
          />
          <EmulatorCard
            state={state}
            emulators={emulators}
            detecting={busy === "detect"}
            onDetect={() =>
              act("detect", async () =>
                setEmulators(await ask((bridge) => bridge.detect()))
              )
            }
            onChoose={(serial) => save({ serial })}
          />
        </div>
        <ActivityLog lines={state.log} />
        <LastPhoto name={state.photo} />
      </div>
    </main>
  )
}

export default App

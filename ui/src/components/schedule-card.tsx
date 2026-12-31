import { useEffect, useState } from "react"

import { Badge } from "@/components/ui/badge"
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import { Label } from "@/components/ui/label"
import { Spinner } from "@/components/ui/spinner"
import { Switch } from "@/components/ui/switch"
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group"
import type { State } from "@/lib/bridge"

const DAY = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short" })
const FULL = new Intl.DateTimeFormat("en-GB", {
  weekday: "long",
  day: "numeric",
  month: "long",
  hour: "2-digit",
  minute: "2-digit",
})

function useNow() {
  const [now, setNow] = useState(() => Date.now())
  useEffect(() => {
    const timer = window.setInterval(() => setNow(Date.now()), 1000)
    return () => window.clearInterval(timer)
  }, [])
  return now
}

function countdown(seconds: number) {
  const two = (value: number) => String(value).padStart(2, "0")
  const days = Math.floor(seconds / 86400)
  const clock = [
    Math.floor(seconds / 3600) % 24,
    Math.floor(seconds / 60) % 60,
    seconds % 60,
  ]
    .map(two)
    .join(":")
  return days ? `${days}d ${clock}` : clock
}

type Props = {
  state: State
  scheduling: boolean
  onChapters: (chapters: number[]) => void
  onSchedule: (enabled: boolean) => void
}

export function ScheduleCard({
  state,
  scheduling,
  onChapters,
  onSchedule,
}: Props) {
  const now = useNow()
  const [next, ...later] = state.openings
  const left = next
    ? Math.max(0, Math.floor((new Date(next.at).getTime() - now) / 1000))
    : 0

  return (
    <Card>
      <CardHeader>
        <CardDescription>Next opening</CardDescription>
        <CardTitle className="flex items-baseline justify-between gap-4 text-2xl font-semibold">
          {next ? `Chapter ${next.chapter}` : "No chapter chosen"}
          {next && (
            <span className="font-mono text-xl text-primary tabular-nums">
              {countdown(left)}
            </span>
          )}
        </CardTitle>
        {next && (
          <CardDescription>{FULL.format(new Date(next.at))}</CardDescription>
        )}
      </CardHeader>
      <CardContent className="grid gap-4">
        <div className="flex flex-wrap gap-1.5">
          {later.map((opening) => (
            <Badge key={opening.at} variant="outline">
              Ch. {opening.chapter} · {DAY.format(new Date(opening.at))}
            </Badge>
          ))}
        </div>
        <div className="flex items-center justify-between gap-4">
          <Label id="chapters">Play chapters</Label>
          <ToggleGroup
            type="multiple"
            variant="outline"
            size="sm"
            aria-labelledby="chapters"
            value={state.settings.chapters.map(String)}
            onValueChange={(values) => onChapters(values.map(Number))}
          >
            {["1", "2", "3", "4"].map((chapter) => (
              <ToggleGroupItem
                key={chapter}
                value={chapter}
                aria-label={`Chapter ${chapter}`}
                className="w-9 data-[state=on]:bg-primary data-[state=on]:text-primary-foreground"
              >
                {chapter}
              </ToggleGroupItem>
            ))}
          </ToggleGroup>
        </div>
        <div className="flex items-center justify-between gap-4">
          <div className="grid gap-1">
            <Label htmlFor="schedule">Play by itself</Label>
            <p className="text-xs text-muted-foreground">
              {scheduling
                ? "Testing the schedule, up to four minutes"
                : "Starts at 07:50 on opening days"}
            </p>
          </div>
          {scheduling ? (
            <Spinner />
          ) : (
            <Switch
              id="schedule"
              checked={state.scheduled}
              onCheckedChange={onSchedule}
            />
          )}
        </div>
      </CardContent>
    </Card>
  )
}

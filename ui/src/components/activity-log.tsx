import { useEffect, useRef } from "react"

import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"

const LINE = /^(\S+) (\d\d:\d\d:\d\d)\S* (.*)$/
const RESULT = /^([a-z ]+): (\d+) fights, (\d+) losses, (\d+) seconds/

function lastResult(lines: string[]) {
  for (const line of [...lines].reverse()) {
    const found = RESULT.exec(LINE.exec(line)?.[3] ?? "")
    if (found) return found
  }
  return undefined
}

export function ActivityLog({ lines }: { lines: string[] }) {
  const box = useRef<HTMLDivElement>(null)
  const last = lines.at(-1)
  const [, , fights, losses, seconds] = lastResult(lines) ?? []

  useEffect(() => {
    const { current } = box
    if (current) current.scrollTop = current.scrollHeight
  }, [last])

  return (
    <Card className="min-h-0 min-w-0">
      <CardHeader>
        <CardTitle>Activity</CardTitle>
        <CardDescription>What the bot did, newest last</CardDescription>
      </CardHeader>
      <CardContent className="flex min-h-0 flex-1 flex-col gap-4">
        <dl className="grid grid-cols-3 gap-2">
          {[
            ["Fights", fights],
            ["Losses", losses],
            ["Seconds", seconds],
          ].map(([label, value]) => (
            <div key={label} className="rounded-lg bg-muted px-3 py-2">
              <dt className="text-xs text-muted-foreground">{label}</dt>
              <dd className="text-lg font-semibold tabular-nums">
                {value ?? "-"}
              </dd>
            </div>
          ))}
        </dl>
        <div
          ref={box}
          role="log"
          aria-label="Activity"
          className="min-h-0 flex-1 overflow-y-auto text-xs leading-relaxed select-text"
        >
          {lines.length === 0 && (
            <p className="text-sm text-muted-foreground">
              Nothing yet. Press Learn buttons to teach the bot this emulator.
            </p>
          )}
          {lines.map((line, index) => {
            const [, , time, text] = LINE.exec(line) ?? []
            const failed = /^(failed|unexpected)/.test(text ?? "")
            return (
              <p
                key={index}
                className="grid grid-cols-[4.25rem_minmax(0,1fr)] py-0.5"
              >
                <span className="text-muted-foreground tabular-nums">
                  {time}
                </span>
                <span
                  className={
                    failed ? "wrap-anywhere text-destructive" : "wrap-anywhere"
                  }
                >
                  {text ?? line}
                </span>
              </p>
            )
          })}
        </div>
      </CardContent>
    </Card>
  )
}

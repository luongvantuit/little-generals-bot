import { RefreshCw } from "lucide-react"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import {
  Card,
  CardAction,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import { Progress } from "@/components/ui/progress"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import { Spinner } from "@/components/ui/spinner"
import type { Emulator, State } from "@/lib/bridge"

const AUTOMATIC = "automatic"

const NAMES: Record<string, string> = {
  battle: "Skip battle",
  next: "Next stage",
  lineup: "Line-up",
  loss: "Defeat",
  stage: "Challenge",
  login: "Log in",
  realm: "Realm",
  adventure: "Adventure",
  city: "City",
  entry: "Sea entry",
}

type Props = {
  state: State
  emulators?: Emulator[]
  detecting: boolean
  onDetect: () => void
  onChoose: (serial: string) => void
}

export function EmulatorCard({
  state,
  emulators,
  detecting,
  onDetect,
  onChoose,
}: Props) {
  const { serial } = state.settings
  const { learned, missing } = state.profile
  const total = learned.length + missing.length
  const listed = emulators ?? []
  const known = listed.some((emulator) => emulator.serial === serial)

  return (
    <Card className="flex-1">
      <CardHeader>
        <CardTitle>Emulator</CardTitle>
        <CardDescription>
          {emulators === undefined
            ? "Found automatically"
            : `${listed.length} running on this computer`}
        </CardDescription>
        <CardAction>
          <Button
            variant="outline"
            size="sm"
            disabled={detecting}
            onClick={onDetect}
          >
            {detecting ? <Spinner /> : <RefreshCw />}
            Detect
          </Button>
        </CardAction>
      </CardHeader>
      <CardContent className="grid gap-4">
        <Select
          value={serial || AUTOMATIC}
          onValueChange={(value) => onChoose(value === AUTOMATIC ? "" : value)}
        >
          <SelectTrigger className="w-full" aria-label="Emulator">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value={AUTOMATIC}>Automatic</SelectItem>
            {serial && !known && (
              <SelectItem value={serial}>{serial}</SelectItem>
            )}
            {listed.map((emulator) => (
              <SelectItem key={emulator.serial} value={emulator.serial}>
                {emulator.name} · {emulator.serial}
                {!emulator.has_game && " · game not installed"}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
        <div className="grid gap-2">
          <div className="flex justify-between text-sm">
            <span>Buttons learned</span>
            <span className="text-muted-foreground tabular-nums">
              {learned.length} of {total}
            </span>
          </div>
          <Progress
            value={(learned.length / total) * 100}
            aria-label="Buttons learned"
          />
          <div className="flex flex-wrap gap-1.5 pt-1">
            {learned.map((name) => (
              <Badge key={name} variant="secondary">
                {NAMES[name] ?? name}
              </Badge>
            ))}
            {missing.map((name) => (
              <Badge
                key={name}
                variant="outline"
                className="border-dashed text-muted-foreground"
              >
                {NAMES[name] ?? name}
              </Badge>
            ))}
          </div>
        </div>
      </CardContent>
    </Card>
  )
}

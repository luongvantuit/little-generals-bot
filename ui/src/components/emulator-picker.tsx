import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import { useText } from "@/i18n/use-text"
import type { Emulator, Mode, State } from "@/lib/bridge"

const AUTOMATIC = "automatic"

type Props = {
  state: State
  mode: Mode
  emulators: Emulator[]
  onChoose: (serial: string) => void
}

export function EmulatorPicker({ state, mode, emulators, onChoose }: Props) {
  const { t } = useText()
  const { serial } = state.settings
  const { learned, missing } = state.profiles[mode]
  const listed = emulators.some((emulator) => emulator.serial === serial)

  return (
    <div className="grid gap-3">
      <Select
        value={serial || AUTOMATIC}
        onValueChange={(value) => onChoose(value === AUTOMATIC ? "" : value)}
      >
        <SelectTrigger
          className="w-full bg-background"
          aria-label={t("emulator")}
        >
          <SelectValue />
        </SelectTrigger>
        <SelectContent position="popper">
          <SelectItem value={AUTOMATIC}>{t("automatic")}</SelectItem>
          {serial && !listed && (
            <SelectItem value={serial}>{serial}</SelectItem>
          )}
          {emulators.map((emulator) => (
            <SelectItem
              key={emulator.serial}
              value={emulator.serial}
              disabled={!emulator.has_game}
            >
              {emulator.name}
              {!emulator.has_game && ` (${t("noGame")})`}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>
      <p className="flex justify-between text-sm">
        {t("buttonsLearned")}
        <span className="font-mono text-xs leading-5 text-muted-foreground">
          {learned.length}/{learned.length + missing.length}
        </span>
      </p>
    </div>
  )
}

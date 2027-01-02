import { useTranslations } from "use-intl"

import { PillButton } from "@/components/general/pill-button"
import { Progress } from "@/components/ui/progress"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import { Skeleton } from "@/components/ui/skeleton"
import type { Emulator, Mode, State } from "@/lib/bridge"

const AUTOMATIC = "automatic"

type Props = {
  state: State
  mode: Mode
  emulators: Emulator[]
  detecting: boolean
  switching: boolean
  onChoose: (serial: string) => void
  onWireless: () => void
}

function EmulatorPicker({
  state,
  mode,
  emulators,
  detecting,
  switching,
  onChoose,
  onWireless,
}: Props) {
  const t = useTranslations("emulator")
  const { serial } = state.settings
  const { learned, missing } = state.profiles[mode]
  const note = ({ allowed, has_game }: Emulator) => {
    if (!allowed) return ` (${t("notAllowed")})`
    return has_game ? "" : ` (${t("noGame")})`
  }
  const listed = emulators.some((emulator) => emulator.serial === serial)

  const cabled = serial && !/[:]|^emulator-/.test(serial)

  return (
    <div data-slot="emulator-picker" className="grid gap-3">
      {detecting ? (
        <Skeleton className="h-10 w-full rounded-lg" />
      ) : (
        <Select
          value={serial || AUTOMATIC}
          onValueChange={(value) => onChoose(value === AUTOMATIC ? "" : value)}
        >
          <SelectTrigger
            className="w-full bg-background data-[size=default]:h-10 dark:bg-background dark:hover:bg-accent"
            aria-label={t("title")}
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
                {note(emulator)}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      )}
      {cabled && !detecting && (
        <PillButton
          look="line"
          small
          disabled={state.running || switching}
          onClick={onWireless}
        >
          {t("goWireless")}
        </PillButton>
      )}
      {(mode === "sea" || mode === "hero") && missing.length > 0 && (
        <div className="grid gap-2">
          <p className="flex justify-between text-sm">
            {t("buttonsLearned")}
            <span className="text-xs leading-5 text-muted-foreground tabular-nums">
              {learned.length}/{learned.length + missing.length}
            </span>
          </p>
          <Progress
            value={(learned.length / (learned.length + missing.length)) * 100}
            aria-label={t("buttonsLearned")}
            className="h-1.5 bg-foreground/10 [&>*]:bg-brand"
          />
        </div>
      )}
    </div>
  )
}

export { EmulatorPicker }

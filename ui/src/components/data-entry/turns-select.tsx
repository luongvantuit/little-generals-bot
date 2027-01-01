import { useTranslations } from "use-intl"

import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import type { Turns } from "@/lib/bridge"
import { costOf } from "@/lib/turns"

type Props = {
  label: string
  turns: Turns
  count: number
  disabled: boolean
  onCount: (count: number) => void
}

function TurnsSelect({ label, turns, count, disabled, onCount }: Props) {
  const t = useTranslations("daily")
  const counts = turns.prices
    .map((_, index) => index + 1)
    .filter((option) => option >= turns.least)

  return (
    <Select
      value={String(count)}
      disabled={disabled}
      onValueChange={(value) => onCount(Number(value))}
    >
      <SelectTrigger
        data-slot="turns-select"
        size="sm"
        className="bg-background dark:bg-background dark:hover:bg-accent"
        aria-label={t("turnsOf", { name: label })}
      >
        <SelectValue>{t("turns", { count })}</SelectValue>
      </SelectTrigger>
      <SelectContent position="popper" align="end">
        {counts.map((option) => {
          const cost = costOf(turns, option)
          return (
            <SelectItem key={option} value={String(option)}>
              {cost
                ? t("paid", { count: option, cost })
                : t("free", { count: option })}
            </SelectItem>
          )
        })}
      </SelectContent>
    </Select>
  )
}

export { TurnsSelect }

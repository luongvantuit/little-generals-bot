import { useTranslations } from "use-intl"

import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import { cn } from "@/lib/utils"

type Props = {
  lowest: number
  disabled: boolean
  onLowest: (lowest: number) => void
}

function ColourSelect({ lowest, disabled, onLowest }: Props) {
  const t = useTranslations("daily")
  const colours = [
    { quality: 6, name: t("red"), dot: "bg-red-500" },
    { quality: 5, name: t("orange"), dot: "bg-orange-400" },
    { quality: 4, name: t("purple"), dot: "bg-purple-500" },
    { quality: 3, name: t("blue"), dot: "bg-sky-500" },
    { quality: 2, name: t("green"), dot: "bg-green-500" },
  ]

  return (
    <Select
      value={String(lowest)}
      disabled={disabled}
      onValueChange={(value) => onLowest(Number(value))}
    >
      <SelectTrigger
        data-slot="colour-select"
        size="sm"
        className="bg-background dark:bg-background dark:hover:bg-accent"
        aria-label={t("voyageFrom")}
      >
        <SelectValue />
      </SelectTrigger>
      <SelectContent position="popper" align="end">
        {colours.map(({ quality, name, dot }) => (
          <SelectItem key={quality} value={String(quality)}>
            <span aria-hidden className={cn("size-2 rounded-full", dot)} />
            {name}
          </SelectItem>
        ))}
      </SelectContent>
    </Select>
  )
}

export { ColourSelect }

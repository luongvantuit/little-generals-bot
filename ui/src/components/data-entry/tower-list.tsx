import { useTranslations } from "use-intl"

import { Label } from "@/components/ui/label"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import { Switch } from "@/components/ui/switch"
import { CLIMBS, type Settings } from "@/lib/bridge"

const UNLIMITED = 0
const LIMITS = [1, 2, 3, 5, 10, 20, 50, UNLIMITED]

type Props = {
  settings: Settings
  disabled: boolean
  onSave: (changes: Partial<Settings>) => void
}

function TowerList({ settings, disabled, onSave }: Props) {
  const { climbs: chosen, climb_losses: losses } = settings
  const t = useTranslations("towers")
  const texts = {
    main: { title: t("main"), needs: t("mainNeeds") },
    trial: { title: t("trial"), needs: t("trialNeeds") },
    nightmare: { title: t("nightmare"), needs: t("nightmareNeeds") },
    souls: { title: t("souls"), needs: t("soulsNeeds") },
  }
  const limitText = (limit: number) =>
    limit === UNLIMITED ? t("unlimited") : t("losses", { count: limit })

  return (
    <div data-slot="tower-list" className="shrink-0 border-b px-6 py-3">
      <p className="pb-2 text-sm text-muted-foreground">{t("rule")}</p>
      <ul>
        {CLIMBS.map((climb) => {
          const options = LIMITS.includes(losses[climb])
            ? LIMITS
            : [losses[climb], ...LIMITS]
          return (
            <li key={climb} className="flex items-center gap-4 border-t py-2">
              <Label
                htmlFor={`climb-${climb}`}
                className="grid flex-1 gap-0.5 leading-5"
              >
                {texts[climb].title}
                <span className="text-xs font-normal text-muted-foreground">
                  {texts[climb].needs}
                </span>
              </Label>
              <Select
                value={String(losses[climb])}
                disabled={disabled || !chosen.includes(climb)}
                onValueChange={(value) =>
                  onSave({
                    climb_losses: { ...losses, [climb]: Number(value) },
                  })
                }
              >
                <SelectTrigger
                  size="sm"
                  className="bg-background dark:bg-background dark:hover:bg-accent"
                  aria-label={t("lossesOf", { name: texts[climb].title })}
                >
                  <SelectValue>{limitText(losses[climb])}</SelectValue>
                </SelectTrigger>
                <SelectContent position="popper" align="end">
                  {options.map((limit) => (
                    <SelectItem key={limit} value={String(limit)}>
                      {limitText(limit)}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
              <Switch
                id={`climb-${climb}`}
                checked={chosen.includes(climb)}
                disabled={disabled}
                onCheckedChange={(on) =>
                  onSave({
                    climbs: CLIMBS.filter((other) =>
                      other === climb ? on : chosen.includes(other)
                    ),
                  })
                }
              />
            </li>
          )
        })}
      </ul>
      {chosen.some((climb) => losses[climb] === UNLIMITED) && (
        <p className="border-t pt-2 text-xs text-muted-foreground">
          {t("unlimitedNote")}
        </p>
      )}
    </div>
  )
}

export { TowerList }

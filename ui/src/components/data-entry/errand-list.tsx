import { useTranslations } from "use-intl"

import { Label } from "@/components/ui/label"
import { Switch } from "@/components/ui/switch"
import { TurnsSelect } from "@/components/data-entry/turns-select"
import { ERRANDS, type Counted, type Errand, type Turns } from "@/lib/bridge"
import { costOf, isCounted } from "@/lib/turns"

type Props = {
  chosen: Errand[]
  disabled: boolean
  turns: Record<Counted, Turns>
  counts: Record<Counted, number>
  onChoose: (errands: Errand[]) => void
  onCount: (counts: Record<Counted, number>) => void
}

function ErrandList({
  chosen,
  disabled,
  turns,
  counts,
  onChoose,
  onCount,
}: Props) {
  const t = useTranslations("daily")
  const texts = {
    mail: { title: t("mail"), needs: t("mailNeeds") },
    sign: { title: t("sign"), needs: t("signNeeds") },
    idle: { title: t("idle"), needs: t("idleNeeds") },
    voyage: { title: t("voyage"), needs: t("voyageNeeds") },
    quick: { title: t("quick"), needs: t("quickNeeds") },
    tower: { title: t("tower"), needs: t("towerNeeds") },
    likes: { title: t("likes"), needs: t("likesNeeds") },
    inn: { title: t("inn"), needs: t("innNeeds") },
    friends: { title: t("friends"), needs: t("friendsNeeds") },
    donate: { title: t("donate"), needs: t("donateNeeds") },
    recruit: { title: t("recruit"), needs: t("recruitNeeds") },
    dungeon: { title: t("dungeon"), needs: t("dungeonNeeds") },
    collect: { title: t("collect"), needs: t("collectNeeds") },
  }

  const costs = (errand: Errand) =>
    isCounted(errand, turns) ? costOf(turns[errand], counts[errand]) : 0

  return (
    <div
      data-slot="errand-list"
      className="max-h-[60vh] shrink-0 overflow-y-auto border-b px-6 py-3"
    >
      <div className="flex items-center gap-4 pb-1">
        <p className="flex-1 text-sm text-muted-foreground">{t("rule")}</p>
        <Label htmlFor="errand-all">{t("everything")}</Label>
        <Switch
          id="errand-all"
          checked={chosen.length === ERRANDS.length}
          disabled={disabled}
          onCheckedChange={(on) => onChoose(on ? [...ERRANDS] : [])}
        />
      </div>
      <ul className="grid grid-cols-2 gap-x-8">
        {ERRANDS.map((errand) => (
          <li key={errand} className="flex items-center gap-4 py-2">
            <Label
              htmlFor={`errand-${errand}`}
              className="grid flex-1 gap-0.5 leading-5"
            >
              {texts[errand].title}
              <span className="text-xs font-normal text-muted-foreground">
                {costs(errand)
                  ? t("costs", { cost: costs(errand) })
                  : texts[errand].needs}
              </span>
            </Label>
            {isCounted(errand, turns) && (
              <TurnsSelect
                label={texts[errand].title}
                turns={turns[errand]}
                count={counts[errand]}
                disabled={disabled || !chosen.includes(errand)}
                onCount={(count) => onCount({ ...counts, [errand]: count })}
              />
            )}
            <Switch
              id={`errand-${errand}`}
              checked={chosen.includes(errand)}
              disabled={disabled}
              onCheckedChange={(on) =>
                onChoose(
                  ERRANDS.filter((other) =>
                    other === errand ? on : chosen.includes(other)
                  )
                )
              }
            />
          </li>
        ))}
      </ul>
    </div>
  )
}

export { ErrandList }

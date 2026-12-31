import { useTranslations } from "use-intl"

import { Label } from "@/components/ui/label"
import { Switch } from "@/components/ui/switch"
import { ERRANDS, type Errand } from "@/lib/bridge"

type Props = {
  chosen: Errand[]
  disabled: boolean
  onChoose: (errands: Errand[]) => void
}

function ErrandList({ chosen, disabled, onChoose }: Props) {
  const t = useTranslations("daily")
  const texts = {
    mail: { title: t("mail"), needs: t("mailNeeds") },
    sign: { title: t("sign"), needs: t("signNeeds") },
    idle: { title: t("idle"), needs: t("idleNeeds") },
    voyage: { title: t("voyage"), needs: t("voyageNeeds") },
    tower: { title: t("tower"), needs: t("towerNeeds") },
    likes: { title: t("likes"), needs: t("likesNeeds") },
    inn: { title: t("inn"), needs: t("innNeeds") },
    friends: { title: t("friends"), needs: t("friendsNeeds") },
    donate: { title: t("donate"), needs: t("donateNeeds") },
    recruit: { title: t("recruit"), needs: t("recruitNeeds") },
    dungeon: { title: t("dungeon"), needs: t("dungeonNeeds") },
    collect: { title: t("collect"), needs: t("collectNeeds") },
  }

  return (
    <div data-slot="errand-list" className="border-b px-6 py-3">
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
                {texts[errand].needs}
              </span>
            </Label>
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

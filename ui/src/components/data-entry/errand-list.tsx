import { useTranslations } from "use-intl"

import { Checkbox } from "@/components/ui/checkbox"
import { Label } from "@/components/ui/label"
import { ScrollArea } from "@/components/ui/scroll-area"
import { Switch } from "@/components/ui/switch"
import { PillButton } from "@/components/general/pill-button"
import { ColourSelect } from "@/components/data-entry/colour-select"
import { TurnsSelect } from "@/components/data-entry/turns-select"
import {
  ERRANDS,
  GIFTS,
  TASKS,
  type Counted,
  type Errand,
  type Settings,
  type Turns,
} from "@/lib/bridge"
import { costOf, isCounted } from "@/lib/turns"

type Props = {
  settings: Settings
  turns: Record<Counted, Turns>
  disabled: boolean
  onSave: (changes: Partial<Settings>) => void
  onStart: (only: Errand[]) => void
}

function ErrandList({ settings, turns, disabled, onSave, onStart }: Props) {
  const { errands: chosen, turns: counts } = settings
  const onChoose = (errands: Errand[]) => onSave({ errands })
  const t = useTranslations("daily")
  const texts = {
    mail: { title: t("mail"), needs: t("mailNeeds") },
    sign: { title: t("sign"), needs: t("signNeeds") },
    idle: { title: t("idle"), needs: t("idleNeeds") },
    voyage: {
      title: t("voyage"),
      needs: settings.use_up_energy ? t("voyageCosts") : t("voyageNeeds"),
    },
    quick: { title: t("quick"), needs: t("quickNeeds") },
    tower: { title: t("tower"), needs: t("towerNeeds") },
    nightmare: { title: t("nightmare"), needs: t("nightmareNeeds") },
    training: { title: t("training"), needs: t("trainingNeeds") },
    battlefield: { title: t("battlefield"), needs: t("battlefieldNeeds") },
    river: { title: t("river"), needs: t("riverNeeds") },
    generals: { title: t("generals"), needs: t("generalsNeeds") },
    horse: { title: t("horse"), needs: t("horseNeeds") },
    arena: { title: t("arena"), needs: t("arenaNeeds") },
    card: { title: t("card"), needs: t("cardNeeds") },
    likes: { title: t("likes"), needs: t("likesNeeds") },
    inn: { title: t("inn"), needs: t("innNeeds") },
    friends: { title: t("friends"), needs: t("friendsNeeds") },
    donate: { title: t("donate"), needs: t("donateNeeds") },
    recruit: { title: t("recruit"), needs: t("recruitNeeds") },
    dungeon: {
      title: t("dungeon"),
      needs: settings.buy_dungeons ? t("dungeonCosts") : t("dungeonNeeds"),
    },
    collect: { title: t("collect"), needs: t("collectNeeds") },
  }

  const costs = (errand: Errand) =>
    isCounted(errand, turns) ? costOf(turns[errand], counts[errand]) : 0

  const groups: { name: string; title: string; names: readonly Errand[] }[] = [
    { name: "gifts", title: t("gifts"), names: GIFTS },
    { name: "tasks", title: t("tasks"), names: TASKS },
  ]

  return (
    <ScrollArea
      data-slot="errand-list"
      className="flex max-h-[60vh] shrink-0 flex-col border-b"
    >
      <div className="px-6 py-3">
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
        {groups.map(({ name, title, names }) => {
          const wanted = names.filter((errand) => chosen.includes(errand))
          return (
            <section key={name} aria-labelledby={`errands-${name}`}>
              <div className="flex items-center justify-between gap-4 border-t pt-3">
                <h3 id={`errands-${name}`} className="text-sm font-semibold">
                  {title}
                </h3>
                <PillButton
                  look="line"
                  small
                  disabled={disabled || wanted.length === 0}
                  onClick={() => onStart(wanted)}
                >
                  {t("startGroup")}
                </PillButton>
              </div>
              <ul className="grid grid-cols-2 gap-x-8">
                {names.map((errand) => (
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
                    {errand === "voyage" && (
                      <div className="grid justify-items-end gap-1.5">
                        <ColourSelect
                          lowest={settings.voyage_from}
                          disabled={disabled || !chosen.includes(errand)}
                          onLowest={(voyage_from) => onSave({ voyage_from })}
                        />
                        <Label className="text-sm font-normal">
                          <Checkbox
                            checked={settings.use_up_energy}
                            disabled={disabled || !chosen.includes(errand)}
                            onCheckedChange={(on) =>
                              onSave({ use_up_energy: on === true })
                            }
                          />
                          {t("useUpEnergy")}
                        </Label>
                      </div>
                    )}
                    {errand === "dungeon" && (
                      <Label className="text-sm font-normal">
                        <Checkbox
                          checked={settings.buy_dungeons}
                          disabled={disabled || !chosen.includes(errand)}
                          onCheckedChange={(on) =>
                            onSave({ buy_dungeons: on === true })
                          }
                        />
                        {t("buyMore")}
                      </Label>
                    )}
                    {isCounted(errand, turns) && (
                      <TurnsSelect
                        label={texts[errand].title}
                        turns={turns[errand]}
                        count={counts[errand]}
                        disabled={disabled || !chosen.includes(errand)}
                        onCount={(count) =>
                          onSave({ turns: { ...counts, [errand]: count } })
                        }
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
            </section>
          )
        })}
      </div>
    </ScrollArea>
  )
}

export { ErrandList }

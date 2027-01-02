import { useState } from "react"
import { useTranslations } from "use-intl"

import { PillButton } from "@/components/general/pill-button"
import { Label } from "@/components/ui/label"
import { useSay } from "@/hooks/use-say"
import { ask, Refusal, type Message } from "@/lib/bridge"

type Outcome = { version?: string; problem?: Message }

function UpdateForm() {
  const t = useTranslations("update")
  const say = useSay()
  const [checking, setChecking] = useState(false)
  const [outcome, setOutcome] = useState<Outcome>()

  const check = async () => {
    setChecking(true)
    try {
      setOutcome({ version: await ask((bridge) => bridge.check_update()) })
    } catch (error) {
      if (!(error instanceof Refusal)) throw error
      setOutcome({ problem: error.reason })
    } finally {
      setChecking(false)
    }
  }
  const found = outcome?.version
    ? t("found", { version: outcome.version })
    : t("latest")

  return (
    <div data-slot="update-form" className="grid gap-2">
      <Label>{t("title")}</Label>
      <p className="text-xs text-muted-foreground">{t("hint")}</p>
      <div className="flex items-center gap-3">
        <PillButton look="line" small disabled={checking} onClick={check}>
          {checking ? t("checking") : t("check")}
        </PillButton>
        {outcome && !checking && (
          <p role="status" className="text-xs text-muted-foreground">
            {outcome.problem ? say(outcome.problem) : found}
          </p>
        )}
      </div>
    </div>
  )
}

export { UpdateForm }

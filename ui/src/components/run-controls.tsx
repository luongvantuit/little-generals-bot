import { AnimatePresence, motion } from "motion/react"

import { PillButton } from "@/components/pill-button"
import { Label } from "@/components/ui/label"
import { Switch } from "@/components/ui/switch"
import { useText } from "@/i18n/use-text"

type Props = {
  running: boolean
  busy: string
  step?: { fights: string; losses: string }
  automatic: boolean
  time: string
  onStart: () => void
  onStop: () => void
  onAutomatic: (enabled: boolean) => void
}

export function RunControls({
  running,
  busy,
  step,
  automatic,
  time,
  onStart,
  onStop,
  onAutomatic,
}: Props) {
  const { t } = useText()
  const testing = busy === "automatic"

  return (
    <div className="flex h-10 items-center gap-2">
      <AnimatePresence mode="wait" initial={false}>
        <motion.div
          key={running ? "running" : "idle"}
          className="flex items-center gap-2"
          initial={{ opacity: 0, y: 6 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0, y: -6 }}
          transition={{ duration: 0.18 }}
        >
          {running ? (
            <>
              <PillButton
                look="stop"
                disabled={busy === "stop"}
                onClick={onStop}
              >
                {t("stop")}
              </PillButton>
              <p className="ml-2 text-sm text-ok">
                {step ? t("progress", step) : t("running")}
              </p>
            </>
          ) : (
            <PillButton disabled={busy === "start"} onClick={onStart}>
              {t("fight")}
            </PillButton>
          )}
        </motion.div>
      </AnimatePresence>
      <div className="ml-auto flex items-center gap-2.5">
        <Label htmlFor="automatic" className="font-normal">
          {testing ? t("testing") : t("autoStart", { time })}
        </Label>
        <Switch
          id="automatic"
          checked={automatic || testing}
          disabled={testing}
          onCheckedChange={onAutomatic}
        />
      </div>
    </div>
  )
}

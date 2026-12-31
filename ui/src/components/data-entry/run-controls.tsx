import { AnimatePresence, motion } from "motion/react"
import { useTranslations } from "use-intl"

import { ActionButton } from "@/components/general/action-button"
import { StateBadge } from "@/components/feedback/state-badge"
import { Label } from "@/components/ui/label"
import { Switch } from "@/components/ui/switch"

type Props = {
  running: boolean
  busy: string
  step?: { fights: number; losses: number }
  action: string
  startable?: boolean
  automatic?: { on: boolean; time: string }
  onStart: () => void
  onStop: () => void
  onAutomatic: (enabled: boolean) => void
}

function RunControls({
  running,
  busy,
  step,
  action,
  startable = true,
  automatic,
  onStart,
  onStop,
  onAutomatic,
}: Props) {
  const t = useTranslations("run")
  const testing = busy === "automatic"

  return (
    <div data-slot="run-controls" className="flex h-11 items-center gap-3">
      <AnimatePresence mode="wait" initial={false}>
        <motion.div
          key={running ? "running" : "idle"}
          className="flex items-center gap-3"
          initial={{ opacity: 0, y: 6 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0, y: -6 }}
          transition={{ duration: 0.18 }}
        >
          {running ? (
            <>
              <ActionButton
                look="line"
                disabled={busy === "stop"}
                onClick={onStop}
              >
                {t("stop")}
              </ActionButton>
              <StateBadge>
                {step ? t("progress", step) : t("running")}
              </StateBadge>
            </>
          ) : (
            <ActionButton
              disabled={busy === "start" || !startable}
              onClick={onStart}
            >
              {action}
            </ActionButton>
          )}
        </motion.div>
      </AnimatePresence>
      {automatic && (
        <div className="ml-auto flex items-center gap-2.5">
          <Label htmlFor="automatic" className="font-normal">
            {testing ? t("testing") : t("autoStart", { time: automatic.time })}
          </Label>
          <Switch
            id="automatic"
            checked={automatic.on || testing}
            disabled={testing}
            onCheckedChange={onAutomatic}
          />
        </div>
      )}
    </div>
  )
}

export { RunControls }

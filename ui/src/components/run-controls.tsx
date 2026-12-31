import { AnimatePresence, motion } from "motion/react"

import { Button } from "@/components/ui/button"
import { Label } from "@/components/ui/label"
import { PlayIcon } from "@/components/ui/play"
import { Switch } from "@/components/ui/switch"
import { useIconMotion } from "@/hooks/use-icon-motion"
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
  const [playIcon, playControl] = useIconMotion()
  const testing = busy === "automatic"

  return (
    <div className="flex h-8 items-center gap-2">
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
              <Button
                variant="destructive"
                disabled={busy === "stop"}
                onClick={onStop}
              >
                {t("stop")}
              </Button>
              <p className="ml-2 text-sm text-ok">
                {step ? t("progress", step) : t("running")}
              </p>
            </>
          ) : (
            <Button
              disabled={busy === "start"}
              onClick={onStart}
              {...playControl}
            >
              <PlayIcon ref={playIcon} size={16} />
              {t("fight")}
            </Button>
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

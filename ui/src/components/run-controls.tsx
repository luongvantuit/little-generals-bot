import { AnimatePresence, motion } from "motion/react"

import { Button } from "@/components/ui/button"
import { GraduationCapIcon } from "@/components/ui/graduation-cap"
import { Label } from "@/components/ui/label"
import { PlayIcon } from "@/components/ui/play"
import { Spinner } from "@/components/ui/spinner"
import { Switch } from "@/components/ui/switch"
import { useIconMotion } from "@/hooks/use-icon-motion"
import { useText } from "@/i18n/use-text"

type Props = {
  running: boolean
  busy: string
  step?: { fights: string; losses: string }
  automatic: boolean
  time: string
  onStart: (task: "learn" | "run") => void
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
  const [learnIcon, learnControl] = useIconMotion()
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
              <p className="ml-2 flex items-center gap-2 text-sm text-ok">
                <Spinner />
                {step ? t("progress", step) : t("running")}
              </p>
            </>
          ) : (
            <>
              <Button
                disabled={busy === "start"}
                onClick={() => onStart("run")}
                {...playControl}
              >
                <PlayIcon ref={playIcon} size={16} />
                {t("fight")}
              </Button>
              <Button
                variant="outline"
                className="bg-background"
                disabled={busy === "start"}
                onClick={() => onStart("learn")}
                {...learnControl}
              >
                <GraduationCapIcon ref={learnIcon} size={16} />
                {t("learn")}
              </Button>
            </>
          )}
        </motion.div>
      </AnimatePresence>
      <div className="ml-auto flex items-center gap-2.5">
        <Label htmlFor="automatic" className="font-normal">
          {testing ? t("testing") : t("autoStart", { time })}
        </Label>
        {testing ? (
          <Spinner />
        ) : (
          <Switch
            id="automatic"
            checked={automatic}
            onCheckedChange={onAutomatic}
          />
        )}
      </div>
    </div>
  )
}

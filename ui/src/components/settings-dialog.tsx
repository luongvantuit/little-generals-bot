import { useState } from "react"

import { Button } from "@/components/ui/button"
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import { SlidersHorizontalIcon } from "@/components/ui/sliders-horizontal"
import { Switch } from "@/components/ui/switch"
import { useIconMotion } from "@/hooks/use-icon-motion"
import { useText } from "@/i18n/use-text"
import { ask, type Settings, type State } from "@/lib/bridge"

type Props = {
  state: State
  problem: string
  onSave: (changes: Partial<Settings>) => void
  onMove: (folder: string) => void
}

export function SettingsDialog({ state, problem, onSave, onMove }: Props) {
  const { settings } = state
  const { t, language } = useText()
  const [icon, control] = useIconMotion()
  const [adb, setAdb] = useState(settings.adb)
  const [instance, setInstance] = useState(settings.instance)

  const chooseFolder = async () => {
    const folder = await ask((bridge) => bridge.choose_folder())
    if (folder) onMove(folder)
  }
  const chooseAdb = async () => {
    const file = await ask((bridge) => bridge.choose_file())
    if (!file) return
    setAdb(file)
    onSave({ adb: file })
  }

  return (
    <Dialog
      onOpenChange={() => {
        setAdb(settings.adb)
        setInstance(settings.instance)
      }}
    >
      <DialogTrigger asChild>
        <Button variant="ghost" className="w-full justify-start" {...control}>
          <SlidersHorizontalIcon ref={icon} size={16} />
          {t("settings")}
        </Button>
      </DialogTrigger>
      <DialogContent className="sm:max-w-lg">
        <DialogHeader>
          <DialogTitle>{t("settings")}</DialogTitle>
          <DialogDescription>
            {t("version", { version: state.version })}
          </DialogDescription>
        </DialogHeader>
        <div className="grid gap-5">
          <div className="grid gap-2">
            <Label>{t("dataFolder")}</Label>
            <p className="rounded-md bg-muted px-3 py-2 text-xs break-all tabular-nums select-text">
              {state.data_folder}
            </p>
            <div className="flex gap-2">
              <Button
                variant="outline"
                size="sm"
                disabled={state.running}
                onClick={chooseFolder}
              >
                {t("move")}
              </Button>
              <Button
                variant="ghost"
                size="sm"
                disabled={state.running}
                onClick={() => onMove("")}
              >
                {t("useDefault")}
              </Button>
            </div>
          </div>
          <div className="grid gap-2">
            <Label htmlFor="adb">{t("adb")}</Label>
            <div className="flex gap-2">
              <Input
                id="adb"
                value={adb}
                placeholder={t("foundByItself")}
                onChange={(event) => setAdb(event.target.value)}
                onBlur={() => onSave({ adb: adb.trim() })}
              />
              <Button variant="outline" onClick={chooseAdb}>
                {t("browse")}
              </Button>
            </div>
          </div>
          <div className="grid gap-2">
            <Label htmlFor="instance">{t("instance")}</Label>
            <Input
              id="instance"
              value={instance}
              placeholder={t("instanceHint")}
              onChange={(event) => setInstance(event.target.value)}
              onBlur={() => onSave({ instance: instance.trim() })}
            />
          </div>
          <div className="flex items-center justify-between gap-4">
            <Label htmlFor="close">{t("closeAfter")}</Label>
            <Switch
              id="close"
              checked={settings.close_emulator}
              onCheckedChange={(close_emulator) => onSave({ close_emulator })}
            />
          </div>
          <div className="flex items-center justify-between gap-4">
            <Label htmlFor="language">{t("language")}</Label>
            <Select
              value={language}
              onValueChange={(value) => onSave({ language: value })}
            >
              <SelectTrigger id="language" className="w-36">
                <SelectValue />
              </SelectTrigger>
              <SelectContent position="popper">
                <SelectItem value="vi">Tiếng Việt</SelectItem>
                <SelectItem value="en">English</SelectItem>
              </SelectContent>
            </Select>
          </div>
          {problem && (
            <p role="alert" className="text-sm text-destructive">
              {problem}
            </p>
          )}
        </div>
      </DialogContent>
    </Dialog>
  )
}

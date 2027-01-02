import { useState } from "react"
import { useLocale, useTranslations } from "use-intl"

import { PillButton } from "@/components/general/pill-button"
import { UpdateForm } from "@/components/data-entry/update-form"
import { UninstallForm } from "@/components/data-entry/uninstall-form"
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
import { ScrollArea } from "@/components/ui/scroll-area"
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
import { useSay } from "@/hooks/use-say"
import { ask, type Message, type Settings, type State } from "@/lib/bridge"

type Props = {
  state: State
  problem?: Message
  onSave: (changes: Partial<Settings>) => void
  onMove: (folder: string) => void
  onUninstall: (data: boolean) => void
}

function SettingsDialog({
  state,
  problem,
  onSave,
  onMove,
  onUninstall,
}: Props) {
  const { settings } = state
  const t = useTranslations("settings")
  const say = useSay()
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
        <Button
          variant="ghost"
          className="h-10 w-full justify-start gap-2.5 rounded-none px-4 font-normal hover:bg-accent"
          {...control}
        >
          <SlidersHorizontalIcon ref={icon} size={16} />
          {t("title")}
        </Button>
      </DialogTrigger>
      <DialogContent className="sm:max-w-lg">
        <DialogHeader>
          <DialogTitle>{t("title")}</DialogTitle>
          <DialogDescription>
            {t("version", { version: state.version })}
            {state.engine && `, ${t("engine", { engine: state.engine })}`}
          </DialogDescription>
        </DialogHeader>
        <ScrollArea className="-mx-4 flex max-h-[calc(100svh-7rem)] flex-col">
          <div className="grid gap-5 px-4 pb-1">
            <div className="grid gap-2">
              <Label>{t("dataFolder")}</Label>
              <p className="rounded-md bg-muted px-3 py-2 text-xs break-all tabular-nums select-text">
                {state.data_folder}
              </p>
              <div className="flex gap-2">
                <PillButton
                  look="line"
                  small
                  disabled={state.running}
                  onClick={chooseFolder}
                >
                  {t("move")}
                </PillButton>
                <PillButton
                  look="line"
                  small
                  className="border-transparent"
                  disabled={state.running}
                  onClick={() => onMove("")}
                >
                  {t("useDefault")}
                </PillButton>
              </div>
            </div>
            <div className="grid gap-2">
              <Label htmlFor="adb">{t("adb")}</Label>
              <div className="flex gap-2">
                <Input
                  id="adb"
                  className="h-10 bg-background dark:bg-transparent"
                  value={adb}
                  placeholder={t("foundByItself")}
                  onChange={(event) => setAdb(event.target.value)}
                  onBlur={() => onSave({ adb: adb.trim() })}
                />
                <PillButton
                  look="line"
                  className="h-10 px-4"
                  onClick={chooseAdb}
                >
                  {t("browse")}
                </PillButton>
              </div>
            </div>
            <div className="grid gap-2">
              <Label htmlFor="instance">{t("instance")}</Label>
              <Input
                id="instance"
                className="h-10 bg-background dark:bg-transparent"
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
                value={useLocale()}
                onValueChange={(value) => onSave({ language: value })}
              >
                <SelectTrigger
                  id="language"
                  className="w-36 bg-background data-[size=default]:h-10 dark:bg-transparent"
                >
                  <SelectValue />
                </SelectTrigger>
                <SelectContent position="popper">
                  <SelectItem value="vi">Tiếng Việt</SelectItem>
                  <SelectItem value="en">English</SelectItem>
                </SelectContent>
              </Select>
            </div>
            {state.installed && <UpdateForm />}
            {state.installed && (
              <UninstallForm disabled={state.running} onConfirm={onUninstall} />
            )}
            {problem && (
              <p role="alert" className="text-sm text-destructive">
                {say(problem)}
              </p>
            )}
          </div>
        </ScrollArea>
      </DialogContent>
    </Dialog>
  )
}

export { SettingsDialog }

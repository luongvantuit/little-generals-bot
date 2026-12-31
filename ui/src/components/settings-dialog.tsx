import { FolderOpen, Settings2 } from "lucide-react"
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
import { Switch } from "@/components/ui/switch"
import { ask, type Settings, type State } from "@/lib/bridge"

type Props = {
  state: State
  problem: string
  onSave: (changes: Partial<Settings>) => void
  onMove: (folder: string) => void
}

export function SettingsDialog({ state, problem, onSave, onMove }: Props) {
  const { settings } = state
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
        <Button variant="ghost" size="icon" aria-label="Settings">
          <Settings2 />
        </Button>
      </DialogTrigger>
      <DialogContent className="sm:max-w-lg">
        <DialogHeader>
          <DialogTitle>Settings</DialogTitle>
          <DialogDescription>Version {state.version}</DialogDescription>
        </DialogHeader>
        <div className="grid gap-5">
          <div className="grid gap-2">
            <Label>Data folder</Label>
            <p className="rounded-md bg-muted px-3 py-2 font-mono text-xs break-all select-text">
              {state.data_folder}
            </p>
            <div className="flex gap-2">
              <Button
                variant="outline"
                size="sm"
                disabled={state.running}
                onClick={chooseFolder}
              >
                <FolderOpen />
                Move to another folder
              </Button>
              <Button
                variant="ghost"
                size="sm"
                disabled={state.running}
                onClick={() => onMove("")}
              >
                Use the default
              </Button>
            </div>
            <p className="text-xs text-muted-foreground">
              Holds the learned buttons, photos, log and settings. It can be on
              another drive.
            </p>
          </div>
          <div className="grid gap-2">
            <Label htmlFor="adb">adb program</Label>
            <div className="flex gap-2">
              <Input
                id="adb"
                value={adb}
                placeholder="Found by itself"
                onChange={(event) => setAdb(event.target.value)}
                onBlur={() => onSave({ adb: adb.trim() })}
              />
              <Button variant="outline" onClick={chooseAdb}>
                Browse
              </Button>
            </div>
          </div>
          <div className="grid gap-2">
            <Label htmlFor="instance">BlueStacks instance</Label>
            <Input
              id="instance"
              value={instance}
              placeholder="Only needed when there are several"
              onChange={(event) => setInstance(event.target.value)}
              onBlur={() => onSave({ instance: instance.trim() })}
            />
          </div>
          <div className="flex items-center justify-between gap-4">
            <Label htmlFor="close">
              Close BlueStacks after a scheduled run
            </Label>
            <Switch
              id="close"
              checked={settings.close_emulator}
              onCheckedChange={(close_emulator) => onSave({ close_emulator })}
            />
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

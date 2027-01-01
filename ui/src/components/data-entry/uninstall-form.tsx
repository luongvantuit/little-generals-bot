import { useState } from "react"
import { useTranslations } from "use-intl"

import { PillButton } from "@/components/general/pill-button"
import { Checkbox } from "@/components/ui/checkbox"
import { Label } from "@/components/ui/label"

type Props = {
  disabled: boolean
  onConfirm: (data: boolean) => void
}

function UninstallForm({ disabled, onConfirm }: Props) {
  const t = useTranslations("uninstall")
  const [open, setOpen] = useState(false)
  const [data, setData] = useState(false)

  if (!open)
    return (
      <div
        data-slot="uninstall-form"
        className="flex items-center justify-between gap-4 border-t pt-5"
      >
        <p className="text-sm text-muted-foreground">{t("hint")}</p>
        <PillButton
          look="line"
          small
          disabled={disabled}
          onClick={() => setOpen(true)}
        >
          {t("title")}
        </PillButton>
      </div>
    )

  return (
    <div data-slot="uninstall-form" className="grid gap-4 border-t pt-5">
      <div className="flex items-center gap-2.5">
        <Checkbox
          id="delete-data"
          autoFocus
          checked={data}
          onCheckedChange={(checked) => setData(checked === true)}
        />
        <Label htmlFor="delete-data">{t("deleteData")}</Label>
      </div>
      <div className="flex justify-end gap-2">
        <PillButton look="line" small onClick={() => setOpen(false)}>
          {t("cancel")}
        </PillButton>
        <PillButton small disabled={disabled} onClick={() => onConfirm(data)}>
          {t("title")}
        </PillButton>
      </div>
    </div>
  )
}

export { UninstallForm }

import { useTranslations } from "use-intl"

import { PillButton } from "@/components/general/pill-button"
import type { Update } from "@/lib/bridge"

type Props = {
  update: Update
  running: boolean
  updating: boolean
  onUpdate: () => void
}

function UpdateAlert({ update, running, updating, onUpdate }: Props) {
  const t = useTranslations("update")
  const { version, page, phase, share } = update
  const downloading = phase === "downloading"
  return (
    <div
      data-slot="update-alert"
      role="status"
      className="flex items-center justify-between gap-4 border-b bg-wash px-6 py-3 text-sm"
    >
      <div>
        <p className="font-semibold">{t("found", { version })}</p>
        <p className="text-muted-foreground">
          {t("byHand")}{" "}
          <a
            href={page}
            target="_blank"
            rel="noreferrer"
            className="underline underline-offset-2"
          >
            {t("changes")}
          </a>
        </p>
      </div>
      <PillButton
        small
        className="shrink-0 tabular-nums"
        disabled={running || updating || downloading}
        onClick={onUpdate}
      >
        {downloading ? t("downloading", { share }) : t("install")}
      </PillButton>
    </div>
  )
}

export { UpdateAlert }
